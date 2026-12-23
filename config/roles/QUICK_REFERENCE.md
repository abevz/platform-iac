# Ansible Roles - Quick Reference

Selected roles from the public lab examples. Each **Tasks** link opens the role entry point. Run the Ansible examples from `config/` with the [required collections](../requirements.yml) installed. The [example inventory](../inventory/example.yml) has a single placeholder host and no Kubernetes groups.

## Infrastructure Roles

### k8s_bootstrap_node

**Purpose:** Bootstrap Kubernetes nodes with containerd and required packages — [Tasks](./k8s_bootstrap_node/tasks/main.yml)

**Tags:** `bootstrap`, `bootstrap_prereqs`, `containerd`, `k8s_packages`

```bash
ansible-playbook -i inventory/example.yml playbooks/setup_lab-cluster.yml --tags bootstrap --list-tasks
```

### k8s_cluster_manager

**Purpose:** Initialize control plane and join worker nodes — [Tasks](./k8s_cluster_manager/tasks/main.yml)

**Tags:** `cluster_manage`, `kubeadm_init`, `kubeadm_join`

```bash
ansible-playbook -i inventory/example.yml playbooks/setup_lab-cluster.yml --tags cluster_manage --list-tasks
```

### set_timezone

**Purpose:** Configure system timezone — [Tasks](./set_timezone/tasks/main.yml)

```yaml
vars:
  system_timezone: "Europe/Warsaw"
```

## Networking Roles

### calico_install_manifest

**Purpose:** Install Calico CNI via Kubernetes manifests — [Tasks](./calico_install_manifest/tasks/main.yml)

### calico_install_helm

**Purpose:** Install Calico CNI via Helm — [Tasks](./calico_install_helm/tasks/main.yml)

**Limitation:** TLS verification failed for the legacy Helm package source during review. The [lab playbook](../playbooks/setup_lab-cluster.yml) selects Cilium instead.

### cilium_install_helm

**Purpose:** Install Cilium CNI with eBPF-based networking — [Tasks](./cilium_install_helm/tasks/main.yml)

**Features:** kube-proxy replacement, Hubble observability

### metallb_install

**Purpose:** Provide LoadBalancer type services on bare-metal — [Tasks](./metallb_install/tasks/main.yml)

**Requires:** IP address pool configuration

```yaml
metallb_ip_range: "198.51.100.200-198.51.100.250"
```

### ingress_nginx_install

**Purpose:** Install NGINX Ingress Controller — [Tasks](./ingress_nginx_install/tasks/main.yml)

```bash
# Check the service type and external address
kubectl get svc -n ingress-nginx
```

### traefik_install

**Purpose:** Alternative Ingress Controller with built-in dashboard — [Tasks](./traefik_install/tasks/main.yml)

### istio_install

**Purpose:** Install Istio Service Mesh — [Tasks](./istio_install/tasks/main.yml)

**Use cases:** mTLS, traffic management, observability

## Security Roles

### falco_install_helm

**Purpose:** Runtime security monitoring with system call analysis — [Tasks](./falco_install_helm/tasks/main.yml)

```bash
# View alerts
kubectl logs -n falco -l app.kubernetes.io/name=falco -f
```

### falco_install_package

**Purpose:** Install Falco as system package (alternative to Helm) — [Tasks](./falco_install_package/tasks/main.yml)

**Lab use:** The security phase installs the host package on the control plane. The Red Hat task file uses APT and cannot install an RPM.

### trivy_operator_deploy

**Purpose:** Continuous vulnerability and configuration scanning — [Tasks](./trivy_operator_deploy/tasks/main.yml)

```bash
# View vulnerability reports
kubectl get vulnerabilityreports -A
kubectl get configauditreports -A
```

### trivy_package_install

**Purpose:** Install Trivy CLI for manual scanning — [Tasks](./trivy_package_install/tasks/main.yml)

**Limitation:** The Red Hat branch points to an unavailable RPM repository file.

```bash
trivy image nginx:latest
# Use the current Kubernetes context
trivy k8s --report summary
```

### kube_bench_run

**Purpose:** Run CIS Kubernetes Benchmark security audit — [Tasks](./kube_bench_run/tasks/main.yml)

```bash
# Inspect the local play. An actual run creates a Job per node and saves JSON reports locally.
ansible-playbook -i inventory/example.yml playbooks/run_kube_bench.yml --list-tasks
```

### apparmor_configure

**Purpose:** Deploy and configure AppArmor security profiles — [Tasks](./apparmor_configure/tasks/main.yml)

**Profiles:** `k8s-strict`, `k8s-permissive`, `k8s-nginx-default`

```bash
# Verify AppArmor status
sudo aa-status
```

### cert_manager_install

**Purpose:** Automated TLS certificate management — [Tasks](./cert_manager_install/tasks/main.yml)

**Issuer:** With a Cloudflare API token, the role configures DNS-01. The separate example below illustrates HTTP-01 with NGINX.

```yaml
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-prod
spec:
  acme:
    server: https://acme-v02.api.letsencrypt.org/directory
    email: admin@example.com
    privateKeySecretRef:
      name: letsencrypt-prod
    solvers:
    - http01:
        ingress:
          class: nginx
```

## Application Delivery

### argocd_install

**Purpose:** GitOps continuous delivery platform — [Tasks](./argocd_install/tasks/main.yml)

```bash
# Get initial password
kubectl -n argocd get secret argocd-initial-admin-secret \
  -o jsonpath='{.data.password}' | base64 -d

# Port forward to UI
kubectl port-forward svc/argocd-server -n argocd 8080:443
```

### argocd_bootstrap_apps

**Purpose:** Bootstrap the root app-of-apps and initial GitOps project — [Tasks](./argocd_bootstrap_apps/tasks/main.yml)

```bash
ansible-playbook -i inventory/example.yml playbooks/bootstrap_argocd_apps.yml --list-tasks
# Inspect applications in an already configured cluster
kubectl get applications -n argocd
```

### bom_install

**Purpose:** Install Bill of Materials (BOM) tooling — [Tasks](./bom_install/tasks/main.yml)

**Use cases:** Supply chain security, SBOM generation

### nginx_proxy_setup

**Purpose:** Configure Nginx reverse proxy with Docker Compose — [Tasks](./nginx_proxy_setup/tasks/main.yml)

**Use cases:** Reverse proxy for services, SSL termination

```yaml
vars:
  nginx_proxy_authelia_enabled: false
```

### certbot_setup

**Purpose:** Set up Certbot for Let's Encrypt SSL certificates — [Tasks](./certbot_setup/tasks/main.yml)

**Features:** Automatic certificate renewal, DNS-01 challenge support

```yaml
vars:
  certbot_domains_to_create:
    - name: example-wildcard
      domains:
        - "example.com"
        - "*.example.com"
```

## Role Usage Patterns

### Inspect the lab playbook

List the available tags before selecting a phase. These commands inspect the playbook without executing it. Ansible warns about missing cluster groups with the example inventory.

```bash
ansible-playbook -i inventory/example.yml playbooks/setup_lab-cluster.yml --list-tags
ansible-playbook -i inventory/example.yml playbooks/setup_lab-cluster.yml --syntax-check
```

The [lab playbook](../playbooks/setup_lab-cluster.yml) bootstraps nodes, prepares optional GPU workers, initializes the control plane and joins workers. It then installs Cilium, verifies nodes and runs the security phase with Falco packages, the Trivy CLI and Trivy Operator.

### Review role inputs

- [Node defaults](./k8s_bootstrap_node/defaults/main.yml) define `k8s_short_version` and the package versions. The lab playbook also sets the Debian version and expects Harbor credentials as runtime inputs.
- [Cluster defaults](./k8s_cluster_manager/defaults/main.yml) define `pod_cidr`. Review the network ranges for your environment before use.
- [Argo CD defaults](./argocd_install/defaults/main.yml) list reviewed releases and Kubernetes compatibility ranges. The [install playbook](../playbooks/install_argocd.yml) targets all inventory hosts, so limit it to the intended control plane. Choose `requested_version` from `argocd_releases`.

```bash
ansible-playbook -i inventory/example.yml playbooks/install_argocd.yml --list-tasks
```

Check each role before using `addon_state`. For Argo CD, `present` installs or upgrades and [`absent`](./argocd_install/tasks/absent.yml) removes resources including CRDs and cluster-wide RBAC. Do not use uninstall as an upgrade rollback.

## Troubleshooting Quick Reference

### APT Lock Errors

Check which package manager is running and wait for it to finish. Leave the lock files in place.

### Helm Installation Fails

```bash
helm version
helm repo list
```

### CNI Pods Not Running

```bash
# Check the namespace and status of the selected CNI
kubectl get daemonsets -A
kubectl get pods -n calico-system -l k8s-app=calico-node
kubectl get pods -n kube-system -l k8s-app=cilium
```

## Testing Roles

### Molecule (Advanced)

For a new role, replace `my_role` with its directory name and install Molecule separately.

```bash
cd roles/my_role
molecule init scenario
molecule test
```

### Manual Testing

Use your own `test_inventory` and `playbook.yml` for a disposable VM. Review check-mode support first.

```bash
# Create test VM
# Run role against test VM
ansible-playbook -i test_inventory playbook.yml --check

# Apply changes
ansible-playbook -i test_inventory playbook.yml

# Verify results
ansible-playbook -i test_inventory playbook.yml --check
```

## Best Practices

### ✅ Do

- Use tags for selective execution
- Define variables in `defaults/main.yml`
- Use handlers for service restarts
- Implement idempotency in tasks
- Document role variables
- Check whether the role supports `addon_state`

### ❌ Don't

- Hardcode sensitive values
- Skip error handling
- Use `command` without `changed_when`
- Deploy without testing
- Ignore role dependencies

## Related Documentation

- [Repository overview and local validation](../../README.md)
- `k8s_bootstrap_node` [Tasks](./k8s_bootstrap_node/tasks/main.yml)
- `argocd_install` [Tasks](./argocd_install/tasks/main.yml)
- `falco_install_helm` [Tasks](./falco_install_helm/tasks/main.yml)
- `kube_bench_run` [Tasks](./kube_bench_run/tasks/main.yml)

For role-specific inputs, check `defaults/main.yml` where available and the variables passed by the calling playbook.

---

Last updated December 23, 2026.
