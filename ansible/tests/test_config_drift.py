"""Prevent configuration drift between ansible/example.config.yml and Ansible playbooks/tasks."""
import re
import unittest
from pathlib import Path

import yaml

CORE = Path(__file__).resolve().parents[2]
ANSIBLE = CORE / "ansible"
EXAMPLE_CONFIG = ANSIBLE / "example.config.yml"


def _ansible_sources_text() -> str:
    paths = [ANSIBLE / "main.yml", ANSIBLE / "cleanup.yml"]
    paths.extend(sorted((ANSIBLE / "tasks").glob("*.yml")))
    return "\n".join(p.read_text() for p in paths if p.exists())


class TestConfigDrift(unittest.TestCase):
    def setUp(self):
        self.raw_text = EXAMPLE_CONFIG.read_text()
        self.config = yaml.safe_load(self.raw_text)
        self.ansible_text = _ansible_sources_text()

    def test_every_enable_key_in_example_config_is_consumed_by_ansible(self):
        enable_keys = sorted(k for k in self.config if k.startswith("enable_"))
        self.assertTrue(enable_keys, "Expected enable_* keys in ansible/example.config.yml")
        for key in enable_keys:
            with self.subTest(key=key):
                self.assertRegex(
                    self.ansible_text,
                    rf"\b{re.escape(key)}\b",
                    f"{key} in ansible/example.config.yml is never referenced by main.yml, cleanup.yml, or tasks/",
                )

    def test_every_manual_install_toggle_is_used_in_derived_enable_or_ansible(self):
        manual_keys = sorted(k for k in self.config if k.startswith("manual_install_"))
        self.assertTrue(manual_keys, "Expected manual_install_* keys in ansible/example.config.yml")
        derived_text = "\n".join(
            str(v) for k, v in self.config.items() if k.startswith("enable_")
        )
        combined = derived_text + "\n" + self.ansible_text
        for key in manual_keys:
            with self.subTest(key=key):
                self.assertRegex(
                    combined,
                    rf"\b{re.escape(key)}\b",
                    f"{key} in ansible/example.config.yml is orphaned (unused in enable_* or playbooks)",
                )

    def test_every_enable_when_guard_in_main_playbook_is_defined_in_example_config(self):
        main_text = (ANSIBLE / "main.yml").read_text()
        referenced = sorted(set(re.findall(r"\benable_[a-z0-9_]+\b", main_text)))
        self.assertTrue(referenced)
        for key in referenced:
            with self.subTest(key=key):
                self.assertIn(
                    key,
                    self.config,
                    f"{key} is checked in ansible/main.yml but missing from ansible/example.config.yml",
                )


if __name__ == "__main__":
    unittest.main()
