# platform-iac

OpenTofu modules for Proxmox, Ansible roles and local validation fixtures for a Kubernetes lab. The [role reference](config/roles/QUICK_REFERENCE.md) links to the tasks behind each example.

## Follow a metric from the cluster to Prometheus

1. [OpenTofu provisions a monitoring VM](infra/dev/monitoring/main.tf). Keeping Prometheus and its storage outside Kubernetes lets you inspect previously collected metrics during a cluster outage.
2. The [Ansible monitoring role](config/roles/monitoring_stack/defaults/main.yml) reads node addresses from OpenTofu outputs for the environments you select. Its remote write receiver is disabled by default. Configure the receiver PKI and Vault AppRole policy before enabling it.
3. The [in-cluster Prometheus agent](https://github.com/abevz/platform-iac-gitops/blob/main/lab-cluster/prometheus-agent/config.yaml) sends samples via `remote_write` over mutual TLS. The agent checks the server against its CA bundle. [NGINX on the VM](config/roles/monitoring_stack/templates/receiver-nginx.conf.j2) verifies the client certificate and forwards writes to Prometheus.

## Follow an image from build to admission

The [democicd GitLab pipeline](https://github.com/abevz/democicd/blob/main/.gitlab-ci.yml) records the image digest at build time. Trivy blocks signing if it finds a fixable CRITICAL vulnerability. Cosign signs the same digest, then the pipeline updates the [GitOps Deployment](https://github.com/abevz/platform-iac-gitops/blob/main/lab-cluster/democicd/deployment.yaml).

At Pod admission in `demo-app`, [Kyverno](https://github.com/abevz/platform-iac-gitops/blob/main/lab-cluster/kyverno-policies/require-signed-images.yaml) checks signatures on images from the configured Harbor registry. The signature does not attest to the scan result. Replace the all-zero digest, supply your verification key and review the [runner and network requirements](https://github.com/abevz/platform-iac-gitops#democicd-and-gitlab-runner) before running the example.

## Public example scope

The examples use placeholder domains and RFC 5737 addresses and include no secrets or infrastructure state.

Host and cluster names are generic. CIDR prefixes broader than /24 are reduced to documentation ranges. Supply your own reviewed inventory, credentials, keys, backend and networking before deployment. Secret references name required runtime inputs.

Dependency versions retain the reviewed source baseline and selected patch/minor updates. Major migrations are excluded. No deployment or cloud mutation was performed when validating this snapshot.

**Package installation limits.** The [lab playbook](config/playbooks/setup_lab-cluster.yml) installs Falco and the Trivy CLI on the control plane. Review the Debian-family tasks before use. Do not run these examples on Red Hat or Rocky Linux. The [Falco Red Hat tasks](config/roles/falco_install_package/tasks/setup-RedHat.yml) use APT, and the RPM repository URL in the [Trivy tasks](config/roles/trivy_package_install/tasks/main.yml) returned HTTP 404 during validation.

## Local validation

1. Install [Python dependencies](tools/ci/requirements.txt) in a virtual environment. Install the [Ansible collections](config/requirements.yml) in an isolated collection directory. The list pins `ansible.posix` to `2.2.2`.
2. In each OpenTofu module, run `tofu init -backend=false -input=false`, then `tofu validate`. The backend and encryption configuration are deliberately omitted.
3. From the repository root, run `pre-commit run --all-files` and `python tests/test_argocd_upgrade.py`.

The [Trivy report metrics contract test](tools/images/trivy-report-metrics/test_contract.py) uses a synthetic Kubernetes API. Pass a local `kube-state-metrics` executable (see the [exporter build](tools/images/trivy-report-metrics/Dockerfile)) and a writable output directory. Replace the binary path below and run the test from the repository root. Inspect `result.json` in the output directory.

```bash
output_dir=$(mktemp -d)
python tools/images/trivy-report-metrics/test_contract.py /path/to/kube-state-metrics \
  --output "$output_dir"
```
