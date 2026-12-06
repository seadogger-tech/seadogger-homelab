"""Contract checks verifying Nextcloud, AWS S3 backup CronJobs, and CephFS mounts are retired (#292)."""
import unittest
from pathlib import Path

CORE = Path(__file__).resolve().parents[2]


class TestNextcloudRetired(unittest.TestCase):
    def test_nextcloud_manifests_tasks_and_workflows_are_removed(self):
        removed = (
            "deployments/nextcloud",
            "certificates/nextcloud-certificate.yml",
            "ingress/traefik-nextcloud-ingress.yml",
            "ansible/tasks/nextcloud_deploy.yml",
            "ansible/tasks/nextcloud_postgresql_deploy.yml",
            "ansible/tasks/nextcloud_redis_deploy.yml",
            "ansible/tasks/nextcloud_s3_backup_deploy.yml",
            "useful_scripts/nextcloud-migration",
            ".github/workflows/nextcloud-checks.yml",
        )
        for rel in removed:
            with self.subTest(path=rel):
                self.assertFalse((CORE / rel).exists(), f"{rel} should be removed in #292")

    def test_main_playbook_pki_pihole_and_portal_have_no_nextcloud_or_ember_trail_entries(self):
        self.assertNotIn("nextcloud", (CORE / "ansible/main.yml").read_text())
        self.assertNotIn("nextcloud-certificate.yml", (CORE / "ansible/tasks/internal_pki_deploy.yml").read_text())
        pihole = (CORE / "deployments/pihole/pihole-values.yaml").read_text()
        self.assertNotIn("nextcloud.seadogger-homelab", pihole)
        self.assertNotIn("ember-trail.seadogger-homelab", pihole)
        self.assertNotIn("nextcloud.seadogger-homelab", (CORE / "deployments/portal/portal-deployment.yaml").read_text())

    def test_no_core_app_deployments_reference_cephfs_or_aws_s3_backup(self):
        for yaml_path in (CORE / "deployments").rglob("*.yaml"):
            if "rook-ceph" in yaml_path.parts:
                continue
            text = yaml_path.read_text()
            with self.subTest(path=yaml_path.relative_to(CORE)):
                self.assertNotIn("ceph-fs-data-ec", text)
                self.assertNotIn("ceph-fs-data-replicated", text)
                self.assertNotIn("nextcloud-s3-backup", text)
                self.assertNotIn("seadogger-homelab-backup", text)


if __name__ == "__main__":
    unittest.main()
