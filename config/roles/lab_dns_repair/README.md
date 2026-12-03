# Repair DNS on an existing lab VM

Use an owner-approved maintenance window. Keep a Proxmox guest console available
and target the VM's IP in the SSH inventory. Add the private values to a
mode-0600 vars file outside Git.

```yaml
lab_dns_resolver: <Pi-hole IPv4 address>
lab_dns_internal_answer: <expected private A record for s3.rustfs.example.com>
```

Run once per approved VM from the repo root and wait for it to pass before
starting the next VM.

```shell
ANSIBLE_CONFIG=config/ansible.cfg ansible-playbook \
  -i /secure/path/lab-inventory.ini --limit lab-cluster-wn-1 \
  -e @/secure/path/lab-dns.yml config/playbooks/repair_lab_dns.yml
```

For Kubernetes, start with a worker and repair the control plane last. The
workstation's `lab-cluster` context must reach the API independently of DNS
changes on the VM. A netplan change on a Kubernetes node uses `kubectl drain`
to cordon the node and evict workloads subject to disruption budgets. It
stops if an unmanaged Pod or local ephemeral volume prevents draining. The
playbook uncordons only after DNS and Ready checks succeed.

The repair edits the DNS fields on the existing `eth0` netplan, retains
the search domains and existing network addresses, disables DHCP-provided
DNS where DHCP is configured, and updates the systemd-resolved drop-in.
It restarts systemd-resolved after a configuration change and checks an
expected internal IPv4 answer and an external name through the guest resolver.
It backs up existing files before replacing them. It requires the single-file
netplan layout observed on the lab VMs.

If a task fails, stop the rollout. Inspect the VM from its console, restore the
timestamped netplan and resolved backups as needed, apply the restored netplan,
and restart systemd-resolved. Remove the new drop-in during rollback if there
was no previous one. Check DNS and node readiness before manually uncordoning.
A failed drain may already have cordoned the node. Inspect with
`kubectl --context lab-cluster get node "$node"` and resolve the reported eviction issue.
Once the guest passes its DNS and Ready checks, use
`kubectl --context lab-cluster uncordon "$node"` if the rollout is paused.

Stopped before drain, already cordoned, and connection-loss cases require
inspection before retrying. Keep Proxmox cloud-init DNS in sync before any
future cloud-init regeneration.
