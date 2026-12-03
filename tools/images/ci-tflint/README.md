# GitLab validation image

The Linux amd64 image adds the following tools and dependencies to the pinned Go base.

- Debian packages for Python, CA certificates, age (including `age-keygen`),
  and jq.
- The binaries from [toolchain.json](../../ci/toolchain.json), installed with
  [install-tools.py](../../ci/install-tools.py) and verified against the
  listed SHA-256 checksums.
- A Python virtual environment with the packages pinned in
  [requirements.txt](../../ci/requirements.txt).
- Ansible collections from [config/requirements.yml](../../../config/requirements.yml)
  plus the `ansible.posix` pin in the Dockerfile.
- Hook environments from [.pre-commit-config.yaml](../../../.pre-commit-config.yaml).
- The AWS ruleset selected by [.tflint.hcl](../../../.tflint.hcl), with
  checksums for both the release ZIP and the extracted binary.

The build stage uses `python3-venv` and `unzip`. The runtime stage copies the
completed environments and binaries. CI skips the upstream
`terraform_tflint` hook because it runs `tflint --init`. The validation script
uses the baked ruleset directly. The `terraform_trivy` hook runs the pinned
Trivy scanner with bundled Terraform checks and fails on any finding.
OpenTofu still initializes providers for each tracked module.

## Rebuild and publish

Rebuild from the repository root when changing a toolchain pin, Python
requirement, collection requirement, or pre-commit hook. When changing the
AWS ruleset in `.tflint.hcl`, update both Dockerfile checksums against the
new release and test TFLint offline.

Set `TAG` to an unused tag in the public Harbor library project before running these commands.

```sh
image="harbor.example.com/library/platform-iac-ci-tflint:${TAG:?Set TAG to an unused tag}"
docker build --platform linux/amd64 -f tools/images/ci-tflint/Dockerfile -t "$image" .
docker run --rm --network none -v "$PWD:/src:ro" "$image" python3 /src/tools/ci/check-image.py
trivy image --image-src docker --scanners vuln "$image"
docker push "$image"
anonymous_config=$(mktemp -d)
printf '{}\n' > "$anonymous_config/config.json"
digest=$(DOCKER_CONFIG="$anonymous_config" crane digest "$image")
rm "$anonymous_config/config.json"
rmdir "$anonymous_config"
printf '%s@%s\n' "$image" "$digest"
```

Pin the verified tag and digest in your CI configuration. The validation job
checks the installed tool versions and baked inputs before running.
