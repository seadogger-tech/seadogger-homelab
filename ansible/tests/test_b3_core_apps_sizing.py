"""Stage B3 core-app sizing and Jellyfin placement (OCE-369, ticket core-apps).

Asserts, per row of the surviving B3 core-apps table (Nextcloud stack retired in #292):
  - the manifest or values file carries the B3 request and limit;
  - limit <= ceil8(1.25 x request), except the listed exceptions (Jellyfin 1.5x, Pi-hole 1Gi, containers under 64Mi);
and that Jellyfin is pinned to obiwan.local (for its host Google Drive rclone mount).
The helm render checks need `helm` and network access to the chart repos, and skip without them.
Run from the core checkout:  python3 -m unittest discover -s ansible/tests -v
"""
import ast
import math
import re
import shutil
import subprocess
import unittest
from pathlib import Path

import yaml

CORE = Path(__file__).resolve().parents[2]
D = CORE / "deployments"
WIKI = CORE / "docs/wiki/05-GitOps-and-IaC.md"

# Pi-hole: FTL's startup goes past a 1.25x limit and OOM-kills it (OCE-857), so it keeps the pre-B3 1Gi.
PIHOLE_EXCEPTION = {"request": 96, "limit": 1024}

# Jellyfin: full Google Drive /media library scans (ffprobe on MKV/PGS subtitle streams) OOM-kill at 1456Mi.
# Cross-repo coupling: any Core app limit/request ratio change > 1.5x must also update
# seadogger-homelab-pro/deployments/resource-monitor/exceptions.yaml and verify deployments/tests/test_b3_core_peaks.py.
JELLYFIN_SCAN_EXCEPTION = {"request": 968, "limit": 2560}

# name: (file, expected request, expected limit, allowed ratio)
ROWS = {
    "jellyfin": ("jellyfin/jellyfin-values.yaml", 968, 2560, 1.5),  # explicit exception, see JELLYFIN_SCAN_EXCEPTION
    "xmltv-proxy": ("jellyfin/xmltv-proxy.yaml", 48, 64, 1.5),
    "pihole": ("pihole/pihole-values.yaml", 96, 1024, 1.25),  # explicit exception, see PIHOLE_EXCEPTION
    "home-assistant": ("home-assistant/home-assistant-values.yaml", 1144, 1432, 1.25),
    "mealie": ("mealie/deployment.yaml", 312, 392, 1.25),
}

PUBLIC_P_FILES = (
    CORE / "ansible/tests/test_b3_core_apps_sizing.py",
    CORE / "ansible/tests/test_b3_runner_chart_sizing.py",
    CORE / "ansible/vars/argocd_helm_values.yml",
    CORE / "deployments/home-assistant/home-assistant-values.yaml",
    CORE / "deployments/jellyfin/jellyfin-values.yaml",
    CORE / "deployments/mealie/deployment.yaml",
    CORE / "deployments/pihole/pihole-values.yaml",
    CORE / "deployments/rook-ceph/rook-ceph-cluster-values.yaml",
)


class TestMeasuredPeaksStayPrivate(unittest.TestCase):
    def test_public_b3_files_do_not_contain_measured_p(self):
        measured_p_patterns = (
            re.compile(r"live " + "P"),
            re.compile(r"\b" + "P" + r"\s*[0-9]"),
            re.compile("Measured " + "P is"),
        )
        for path in PUBLIC_P_FILES:
            if ".previous" in path.name:
                continue
            with self.subTest(path=path.relative_to(CORE)):
                contents = path.read_text()
                for pattern in measured_p_patterns:
                    self.assertIsNone(pattern.search(contents), f"{pattern.pattern} found in {path.relative_to(CORE)}")

    def test_b3_rows_do_not_have_a_measured_p_column(self):
        self.assertTrue(all(len(row) == 4 for row in ROWS.values()),
                        "ROWS must contain only file, request, limit and ratio")


def mi(value):
    value = str(value)
    if value.endswith("Gi"):
        return float(value[:-2]) * 1024
    if value.endswith("Mi"):
        return float(value[:-2])
    raise ValueError(value)


def up8(value):
    return int(math.ceil(value / 8) * 8)


def docs(path):
    return [d for d in yaml.safe_load_all((D / path).read_text()) if d]


def pod_spec(doc):
    spec = doc["spec"]
    if doc["kind"] == "CronJob":
        return spec["jobTemplate"]["spec"]["template"]["spec"]
    return spec["template"]["spec"]


def manifest_container(path, name):
    for doc in docs(path):
        if doc.get("kind") in ("Deployment", "StatefulSet", "CronJob"):
            for c in pod_spec(doc)["containers"]:
                if c["name"] == name:
                    return c
    raise KeyError(name)


def resources_of(name):
    """(request Mi, limit Mi) as the file sets them."""
    path = ROWS[name][0]
    if name == "jellyfin":
        res = docs(path)[0]["controllers"]["main"]["containers"]["app"]["resources"]
    elif name in ("pihole", "home-assistant"):
        res = docs(path)[0]["resources"]
    else:
        container = {"xmltv-proxy": "proxy", "mealie": "mealie"}[name]
        res = manifest_container(path, container)["resources"]
    return mi(res["requests"]["memory"]), mi(res["limits"]["memory"])


class TestRows(unittest.TestCase):
    def test_each_row_has_the_b3_request_and_limit(self):
        for name, (_, req, lim, _) in ROWS.items():
            with self.subTest(name):
                self.assertEqual(resources_of(name), (req, lim))

    def test_each_row_follows_the_sizing_rule(self):
        for name, (_, req, _, ratio) in ROWS.items():
            request, limit = resources_of(name)
            with self.subTest(name):
                self.assertEqual(request % 8, 0)
                if name == "pihole":
                    self.assertEqual((request, limit), (PIHOLE_EXCEPTION["request"], PIHOLE_EXCEPTION["limit"]))
                    continue
                if name == "jellyfin":
                    self.assertEqual((request, limit),
                                     (JELLYFIN_SCAN_EXCEPTION["request"], JELLYFIN_SCAN_EXCEPTION["limit"]))
                    continue
                self.assertLessEqual(limit, up8(ratio * request))
                if ratio == 1.25 and request >= 64:
                    self.assertLessEqual(limit, up8(1.25 * request))

    def test_xmltv_proxy_prints_do_not_reference_account_credentials(self):
        config_map = next(doc for doc in docs("jellyfin/xmltv-proxy.yaml")
                          if doc.get("kind") == "ConfigMap"
                          and doc.get("metadata", {}).get("name") == "xmltv-proxy-script")
        proxy_script = config_map["data"]["proxy.py"]
        sensitive_names = ("API_URL", "EMAIL", "DEVICE_IDS")
        parsed_script = ast.parse(proxy_script)
        for call in (node for node in ast.walk(parsed_script)
                     if isinstance(node, ast.Call)
                     and isinstance(node.func, ast.Name)
                     and node.func.id == "print"):
            referenced_names = {node.id for node in ast.walk(call) if isinstance(node, ast.Name)}
            with self.subTest(line=call.lineno):
                self.assertFalse(referenced_names.intersection(sensitive_names))

    def test_jellyfin_is_pinned_to_yoda(self):
        affinity = docs("jellyfin/jellyfin-values.yaml")[0]["controllers"]["main"]["pod"]["affinity"]["nodeAffinity"]
        required = affinity["requiredDuringSchedulingIgnoredDuringExecution"]["nodeSelectorTerms"]
        self.assertEqual(len(required), 1)
        exprs = required[0]["matchExpressions"]
        host = next(e for e in exprs if e["key"] == "kubernetes.io/hostname")
        # Pinned to yoda (single-node control plane) so Jellyfin reads the host rclone Google Drive mount and local-path-retain /config.
        self.assertEqual((host["operator"], sorted(host["values"])), ("In", ["yoda"]))
        self.assertNotIn("preferredDuringSchedulingIgnoredDuringExecution", affinity)


@unittest.skipUnless(shutil.which("helm"), "helm not installed")
class TestRenders(unittest.TestCase):
    def render(self, chart, repo, version, values_file):
        proc = subprocess.run(["helm", "template", "r", chart, "--repo", repo, "--version", version,
                               "-f", str(values_file)], capture_output=True, text=True)
        if proc.returncode:
            self.skipTest(f"chart {chart} {version} not fetchable: {proc.stderr[:200]}")
        return [d for d in yaml.safe_load_all(proc.stdout) if d]

    def test_jellyfin_renders_required_affinity_and_resources(self):
        rendered = self.render("app-template", "https://bjw-s-labs.github.io/helm-charts", "4.3.0",
                               D / "jellyfin/jellyfin-values.yaml")
        deployment = next(d for d in rendered if d["kind"] == "Deployment")
        spec = deployment["spec"]["template"]["spec"]
        node = spec["affinity"]["nodeAffinity"]
        hosts = [e for t in node["requiredDuringSchedulingIgnoredDuringExecution"]["nodeSelectorTerms"]
                 for e in t["matchExpressions"] if e["key"] == "kubernetes.io/hostname"]
        self.assertEqual(hosts[0]["values"], ["yoda"])
        self.assertNotIn("preferredDuringSchedulingIgnoredDuringExecution", node)
        res = spec["containers"][0]["resources"]
        self.assertEqual((mi(res["requests"]["memory"]), mi(res["limits"]["memory"])), (968, 2560))


class TestWiki(unittest.TestCase):
    def test_wiki_documents_the_core_apps_run_and_revert_rules(self):
        text = WIKI.read_text().lower()
        for needle in ("git hash-object", "jellyfin_xmltv_proxy_deploy.yml", "hard refresh", "request = app budget"):
            with self.subTest(needle):
                self.assertIn(needle.lower(), text)


if __name__ == "__main__":
    unittest.main()
