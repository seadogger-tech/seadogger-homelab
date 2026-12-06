"""Offline contract and safety checks for local-path-retain storage, worker pinning, and Rook-Ceph teardown."""
from pathlib import Path
import re
import shutil
import subprocess
import unittest
import yaml


CORE = Path(__file__).resolve().parents[3]
SC_PATH = CORE / "deployments" / "local-storage" / "local-path-retain-storageclass.yaml"
NVME_TASK = CORE / "ansible" / "tasks" / "local_path_nvme_mount.yml"
SC_TASK = CORE / "ansible" / "tasks" / "local_path_storageclass_deploy.yml"
TEARDOWN_PLAYBOOK = CORE / "ansible" / "rook_ceph_teardown.yml"
TEARDOWN_CLUSTER_TASK = CORE / "ansible" / "tasks" / "rook_ceph_teardown_cluster.yml"
TEARDOWN_NODES_TASK = CORE / "ansible" / "tasks" / "rook_ceph_teardown_nodes.yml"
EXAMPLE_CONFIG = CORE / "ansible" / "example.config.yml"
MAIN_PLAYBOOK = CORE / "ansible" / "main.yml"

WHOLE_DISK_DANGER = re.compile(
    r"\b(?:wipefs|mkfs\.[a-z0-9]+|sgdisk|dd\b[^\n]*of=|blkdiscard)\b[^\n]*/dev/nvme0n1(?!p[0-9])"
)


def non_comment_text(path: Path) -> str:
    return "\n".join(
        line for line in path.read_text().splitlines() if not line.lstrip().startswith("#")
    )


class LocalPathStorageContractTests(unittest.TestCase):
    def test_local_path_retain_storageclass_contract(self):
        self.assertTrue(SC_PATH.is_file(), f"Missing {SC_PATH}")
        sc = yaml.safe_load(SC_PATH.read_text())
        self.assertEqual(sc["apiVersion"], "storage.k8s.io/v1")
        self.assertEqual(sc["kind"], "StorageClass")
        self.assertEqual(sc["metadata"]["name"], "local-path-retain")
        ann = sc["metadata"]["annotations"]
        self.assertEqual(ann["defaultVolumeType"], "local")
        self.assertEqual(ann["storageclass.kubernetes.io/is-default-class"], "true")
        self.assertEqual(sc["provisioner"], "rancher.io/local-path")
        self.assertEqual(sc["volumeBindingMode"], "WaitForFirstConsumer")
        self.assertEqual(sc["reclaimPolicy"], "Retain")

    def test_nvme_mount_task_formats_only_partition_3_and_mounts_k3s_storage(self):
        self.assertTrue(NVME_TASK.is_file(), f"Missing {NVME_TASK}")
        self.assertTrue(SC_TASK.is_file(), f"Missing {SC_TASK}")
        nvme_text = NVME_TASK.read_text()
        sc_text = SC_TASK.read_text()
        self.assertIsInstance(yaml.safe_load(nvme_text), list)
        self.assertIsInstance(yaml.safe_load(sc_text), list)

        self.assertIn("/dev/nvme0n1p3", nvme_text)
        self.assertIn("ext4", nvme_text)
        self.assertIn("/var/lib/rancher/k3s/storage", nvme_text)
        self.assertIn("noatime", nvme_text)
        self.assertIn("nofail", nvme_text)
        self.assertIn("/var/lib/rancher/k3s/storage/rclone-cache", nvme_text)
        self.assertIsNone(
            WHOLE_DISK_DANGER.search(nvme_text),
            "NVMe mount task must never format or wipe whole disk /dev/nvme0n1",
        )

        self.assertIn("local-path-retain-storageclass.yaml", sc_text)
        sc_tasks = yaml.safe_load(sc_text)[0]["block"]
        patch_task = next(t for t in sc_tasks if "local-path" in t["name"] and "Unset" in t["name"])
        self.assertEqual(
            patch_task["kubernetes.core.k8s"]["definition"]["metadata"]["annotations"][
                "storageclass.kubernetes.io/is-default-class"
            ],
            "false",
        )

    def test_rook_ceph_is_gated_off_by_default_and_rclone_cache_uses_200g_nvme(self):
        cfg = yaml.safe_load(EXAMPLE_CONFIG.read_text())
        self.assertIs(cfg["enable_rook_ceph_part1"], False)
        self.assertIn("enable_local_path_storage", cfg)
        self.assertEqual(cfg["jellyfin_rclone_cache_dir"], "/var/lib/rancher/k3s/storage/rclone-cache")
        self.assertEqual(cfg["jellyfin_rclone_cache_max_size"], "200G")

        main_text = MAIN_PLAYBOOK.read_text()
        self.assertIn("tasks/local_path_nvme_mount.yml", main_text)
        self.assertIn("tasks/local_path_storageclass_deploy.yml", main_text)

    def test_rook_ceph_teardown_playbook_enforces_confirmation_helm_order_and_finalizers(self):
        for p in (TEARDOWN_PLAYBOOK, TEARDOWN_CLUSTER_TASK, TEARDOWN_NODES_TASK):
            self.assertTrue(p.is_file(), f"Missing {p}")
            self.assertIsInstance(yaml.safe_load(p.read_text()), list)

        cluster_code = non_comment_text(TEARDOWN_CLUSTER_TASK)
        self.assertIn("confirm_rook_ceph_teardown", cluster_code)
        self.assertIn("preservePoolsOnDelete", cluster_code)
        self.assertIn("yes-really-destroy-data", cluster_code)
        self.assertIn("allowUninstallWithVolumes", cluster_code)
        self.assertIn("/metadata/finalizers", cluster_code)

        # Helm release uninstall order MUST remove rook-ceph-cluster before rook-ceph
        cluster_tasks = yaml.safe_load(TEARDOWN_CLUSTER_TASK.read_text())[0]["block"]
        helm_task = next(t for t in cluster_tasks if "kubernetes.core.helm" in t)
        self.assertEqual(helm_task["kubernetes.core.helm"]["state"], "absent")
        self.assertEqual(helm_task["loop"], ["rook-ceph-cluster", "rook-ceph"])
        for crd_group in (r"ceph\.rook\.io", r"csi\.ceph\.io", r"objectbucket\.io"):
            self.assertIn(crd_group, cluster_code)

    def test_rook_ceph_teardown_never_enables_sanitize_disks_or_wipes_whole_disk(self):
        for p in (TEARDOWN_PLAYBOOK, TEARDOWN_CLUSTER_TASK, TEARDOWN_NODES_TASK, NVME_TASK):
            code = non_comment_text(p)
            self.assertNotIn(
                "sanitizeDisks",
                code,
                f"{p.name} must never enable Rook sanitizeDisks (risks OS boot partitions)",
            )
            self.assertIsNone(
                WHOLE_DISK_DANGER.search(code),
                f"{p.name} contains a whole-disk wipe/format targeting /dev/nvme0n1",
            )
            self.assertNotIn(
                "dmsetup remove_all",
                code,
                f"{p.name} must only remove /dev/mapper/ceph--*, never dmsetup remove_all",
            )

        nodes_code = non_comment_text(TEARDOWN_NODES_TASK)
        self.assertIn("/dev/nvme0n1p3", nodes_code)
        self.assertIn("wipefs -af", nodes_code)
        self.assertIn("/dev/mapper/ceph--*", nodes_code)
        self.assertIn("/var/lib/rook", nodes_code)

    def test_surviving_core_stateful_apps_use_local_path_retain_and_expected_worker_pins(self):
        # 1. Jellyfin -> obiwan.local + local-path-retain
        jf = yaml.safe_load((CORE / "deployments/jellyfin/jellyfin-values.yaml").read_text())
        self.assertEqual(jf["persistence"]["config"]["storageClass"], "local-path-retain")
        jf_exprs = jf["controllers"]["main"]["pod"]["affinity"]["nodeAffinity"][
            "requiredDuringSchedulingIgnoredDuringExecution"
        ]["nodeSelectorTerms"][0]["matchExpressions"]
        self.assertIn(
            {"key": "kubernetes.io/hostname", "operator": "In", "values": ["obiwan.local"]},
            jf_exprs,
        )

        # 2. Mealie -> obiwan.local + local-path-retain + Recreate
        mealie_pvc = yaml.safe_load((CORE / "deployments/mealie/pvc.yaml").read_text())
        self.assertEqual(mealie_pvc["spec"]["storageClassName"], "local-path-retain")
        mealie_dep = yaml.safe_load((CORE / "deployments/mealie/deployment.yaml").read_text())
        self.assertEqual(mealie_dep["spec"]["strategy"]["type"], "Recreate")
        mealie_exprs = mealie_dep["spec"]["template"]["spec"]["affinity"]["nodeAffinity"][
            "requiredDuringSchedulingIgnoredDuringExecution"
        ]["nodeSelectorTerms"][0]["matchExpressions"]
        self.assertIn(
            {"key": "kubernetes.io/hostname", "operator": "In", "values": ["obiwan.local"]},
            mealie_exprs,
        )

        # 3. Home Assistant -> rey.local + local-path-retain
        ha = yaml.safe_load((CORE / "deployments/home-assistant/home-assistant-values.yaml").read_text())
        self.assertEqual(ha["persistence"]["storageClass"], "local-path-retain")
        self.assertEqual(ha["nodeSelector"]["kubernetes.io/hostname"], "rey.local")

        # 4. Pi-hole -> rey.local + local-path-retain
        pihole = yaml.safe_load((CORE / "deployments/pihole/pihole-values.yaml").read_text())
        self.assertEqual(pihole["persistentVolumeClaim"]["storageClass"], "local-path-retain")
        pihole_exprs = pihole["affinity"]["nodeAffinity"][
            "requiredDuringSchedulingIgnoredDuringExecution"
        ]["nodeSelectorTerms"][0]["matchExpressions"]
        self.assertIn(
            {"key": "kubernetes.io/hostname", "operator": "In", "values": ["rey.local"]},
            pihole_exprs,
        )

        # Zero remaining ceph-* references across surviving Core stateful manifests
        for rel in (
            "deployments/jellyfin/jellyfin-values.yaml",
            "deployments/mealie/pvc.yaml",
            "deployments/mealie/deployment.yaml",
            "deployments/home-assistant/home-assistant-values.yaml",
            "deployments/pihole/pihole-values.yaml",
        ):
            self.assertNotIn("ceph-", (CORE / rel).read_text(), f"Found ceph- reference in {rel}")

    @unittest.skipUnless(shutil.which("helm"), "helm CLI not installed locally (enforced in CI)")
    def test_rendered_core_helm_charts_use_local_path_retain_and_zero_ceph(self):
        charts = (
            (
                "jellyfin",
                "app-template",
                "https://bjw-s-labs.github.io/helm-charts",
                "4.3.0",
                CORE / "deployments/jellyfin/jellyfin-values.yaml",
            ),
            (
                "home-assistant",
                "home-assistant",
                "https://pajikos.github.io/home-assistant-helm-chart/",
                "0.3.72",
                CORE / "deployments/home-assistant/home-assistant-values.yaml",
            ),
            (
                "pihole",
                "pihole",
                "https://mojo2600.github.io/pihole-kubernetes/",
                "2.35.0",
                CORE / "deployments/pihole/pihole-values.yaml",
            ),
        )
        for release, chart, repo, version, values_file in charts:
            with self.subTest(release=release):
                proc = subprocess.run(
                    [
                        "helm",
                        "template",
                        release,
                        chart,
                        "--repo",
                        repo,
                        "--version",
                        version,
                        "-f",
                        str(values_file),
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, f"helm template {release} failed: {proc.stderr}")
                self.assertNotIn("ceph-block-data", proc.stdout)
                self.assertNotIn("ceph-fs-data", proc.stdout)
                docs = [d for d in yaml.safe_load_all(proc.stdout) if d]
                pvcs = [d for d in docs if d.get("kind") == "PersistentVolumeClaim"]
                vcts = [
                    vct
                    for d in docs
                    if d.get("kind") == "StatefulSet"
                    for vct in d["spec"].get("volumeClaimTemplates", [])
                ]
                claims = pvcs + vcts
                self.assertTrue(claims, f"Expected at least one PVC/VCT rendered for {release}")
                for claim in claims:
                    self.assertEqual(claim["spec"]["storageClassName"], "local-path-retain")


if __name__ == "__main__":
    unittest.main()
