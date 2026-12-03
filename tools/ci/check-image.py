#!/usr/bin/env python3
"""Check that the validation image matches the checked-out CI inputs."""

import importlib.metadata
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys


def main():
    """Report version mismatches before starting validation."""
    ci_dir = Path(__file__).resolve().parent
    repo = ci_dir.parent.parent
    image_inputs = Path("/opt/ci/inputs")
    errors = []

    for file in ("age", "age-keygen", "jq"):
        if shutil.which(file) is None:
            errors.append(f"{file} is missing from PATH")

    for tool in json.loads((ci_dir / "toolchain.json").read_text()):
        binary = tool["binary"]
        expected = tool["version"].removeprefix("v")
        try:
            result = subprocess.run(
                [binary, "--version"], capture_output=True, text=True, timeout=5
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            errors.append(f"{binary} expected {expected}: {error}")
            continue
        output = result.stdout + result.stderr
        match = re.search(
            r"(?<![\w.])v?(\d+\.\d+\.\d+(?:-[\w.-]+)?)(?![\w.])", output
        )
        if result.returncode or match is None or match[1] != expected:
            errors.append(f"{binary} expected {expected}, got {output.strip()!r}")

    for requirement in (ci_dir / "requirements.txt").read_text().splitlines():
        requirement = requirement.partition("#")[0].strip()
        if not requirement:
            continue
        name, expected = requirement.split("==", 1)
        try:
            actual = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            actual = "missing"
        if actual != expected:
            errors.append(f"{name} expected {expected}, got {actual}")

    for source, baked in (
        (repo / ".pre-commit-config.yaml", image_inputs / ".pre-commit-config.yaml"),
        (repo / "config/requirements.yml", image_inputs / "collections.yml"),
    ):
        if not baked.is_file() or source.read_bytes() != baked.read_bytes():
            errors.append(f"{source.relative_to(repo)} differs from the image build input")

    if errors:
        sys.exit(
            "CI image does not match the repository. Rebuild and pin a new image.\n"
            + "\n".join(f"  {error}" for error in errors)
        )
    print("CI image tool versions and build inputs match the repository.")


if __name__ == "__main__":
    main()
