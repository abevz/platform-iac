#!/usr/bin/env python3
"""Exercise the actual package guard with isolated facts; no SSH or live inventory."""

import os
from pathlib import Path
import subprocess
import tempfile

import yaml


ROOT = Path(__file__).resolve().parents[1]
ROLE = ROOT / "config/roles/gitlab_config"


def main():
    defaults = yaml.safe_load((ROLE / "defaults/main.yml").read_text())
    pinned = defaults["gitlab_package_version"]
    cases = [
        ("matching-ce", {"gitlab-ce": [{"version": pinned}]}, {}, True),
        ("missing-package", {}, {}, False),
        ("wrong-edition", {"gitlab-ee": [{"version": "18.5.0-ee.0"}]}, {}, False),
        ("newer-installed", {"gitlab-ce": [{"version": "20.0.0-ce.0"}]}, {}, False),
        ("future-pin-drift", {"gitlab-ce": [{"version": pinned}]},
         {"gitlab_package_version": "20.0.0-ce.0"}, False),
        ("unversioned-pin", {"gitlab-ce": [{"version": pinned}]},
         {"gitlab_package_version": "latest"}, False),
        ("mixed-editions", {"gitlab-ce": [{"version": pinned}],
                            "gitlab-ee": [{"version": "18.5.0-ee.0"}]}, {}, False),
        ("matching-ee", {"gitlab-ee": [{"version": "18.11.13-ee.0"}]},
         {"gitlab_package_name": "gitlab-ee", "gitlab_package_version": "18.11.13-ee.0"}, True),
    ]
    requested = {"gitlab_package_upgrade_enabled": True,
                 "gitlab_package_upgrade_preflight_confirmed": True,
                 "gitlab_package_version": "18.5.7-ce.0"}
    cases.extend([
        ("approved-next-stop", {"gitlab-ce": [{"version": "18.5.0-ce.0"}]}, requested, True),
        ("preflight-required", {"gitlab-ce": [{"version": "18.5.0-ce.0"}]},
         {**requested, "gitlab_package_upgrade_preflight_confirmed": False}, False),
        ("skip-required-stop", {"gitlab-ce": [{"version": "18.5.0-ce.0"}]},
         {**requested, "gitlab_package_version": "18.8.11-ce.0"}, False),
        ("unapproved-major", {"gitlab-ce": [{"version": pinned}]},
         {**requested, "gitlab_package_version": "20.0.0-ce.0"}, False),
        ("downgrade", {"gitlab-ce": [{"version": pinned}]}, requested, False),
        ("unapproved-source", {"gitlab-ce": [{"version": "18.5.1-ce.0"}]}, requested, False),
        ("tampered-approved-path", {"gitlab-ce": [{"version": pinned}]},
         {**requested, "gitlab_package_version": "20.0.0-ce.0",
          "gitlab_package_approved_upgrade_path": [pinned, "20.0.0-ce.0"]}, False),
    ])
    for source, target in [("18.11.13", "19.0.10"), ("19.0.10", "19.2.9"),
                           ("19.2.9", "19.5.1"), ("19.5.1", "19.5.8")]:
        cases.append(("approved-" + target, {"gitlab-ce": [{"version": source + "-ce.0"}]},
                      {**requested, "gitlab_package_version": target + "-ce.0"}, True))
    for source, target in [("18.11.13", "19.2.9"), ("19.0.10", "19.5.1"),
                           ("18.11.13", "19.0.1"), ("19.0.10", "19.2.0"),
                           ("19.2.9", "19.5.8"), ("19.5.1", "19.5.3")]:
        cases.append(("reject-" + source + "-to-" + target,
                      {"gitlab-ce": [{"version": source + "-ce.0"}]},
                      {**requested, "gitlab_package_version": target + "-ce.0"}, False))
    with tempfile.TemporaryDirectory(prefix="gitlab-pin-test-") as directory:
        path = Path(directory) / "play.yml"
        for name, packages, overrides, success in cases:
            play = [{"name": name, "hosts": "localhost", "connection": "local",
                     "gather_facts": False,
                     "vars": {**defaults, **overrides, "ansible_facts": {"packages": packages}},
                     "tasks": [{"name": "Run the production package guard",
                                "ansible.builtin.import_tasks": str(ROLE / "tasks/package_version.yml")}]}]
            path.write_text(yaml.safe_dump(play))
            result = subprocess.run(
                ["ansible-playbook", "-i", "localhost,", str(path)],
                env={**os.environ, "ANSIBLE_NOCOLOR": "1"},
                capture_output=True, text=True, check=False,
            )
            output = result.stdout + result.stderr
            print(output)
            assert (result.returncode == 0) == success, (name, output)
            assert "changed=0" in output, (name, output)
            if not success:
                assert '"evaluated_to": false' in output, (name, output)
            print(f"PASS {name}")
        inventory = Path(directory) / "inventory.ini"
        inventory.write_text("[gitlab_servers]\nlocalhost ansible_connection=local\n")
        command = ["ansible-playbook", "-i", str(inventory),
                   str(ROOT / "config/playbooks/upgrade_gitlab_package.yml"),
                   "--list-tasks", "--tags", "gitlab_package"]
        env = {**os.environ, "ANSIBLE_NOCOLOR": "1",
               "ANSIBLE_ROLES_PATH": str(ROOT / "config/roles")}
        for skip in [False, True]:
            result = subprocess.run(command + (["--skip-tags", "always"] if skip else []),
                                    env=env, capture_output=True, text=True, check=False)
            output = result.stdout + result.stderr
            print(output)
            assert result.returncode == 0, output
            assert ("Install one approved GitLab package" in output) == (not skip), output
            print("PASS", "skip-always-also-skips-install" if skip else "package-tag-selects-install")


if __name__ == "__main__":
    main()
