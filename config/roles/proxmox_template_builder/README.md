# Proxmox Template Builder Role (`proxmox_template_builder`)

Builds a hardened, patched Debian 13 (`trixie`) Cloud-Init VM template on Proxmox VE.

## What Is Baked Into the Template

1. **Verified Official Image**:
   - Downloads the released Debian 13 generic cloud image (`debian-13-generic-amd64.qcow2`) and `SHA512SUMS` from `https://cloud.debian.org/images/cloud/trixie/latest/`.
   - Verifies the SHA-512 checksum prior to customization.
2. **Offline Patching & Kernel Verification (`virt-customize`)**:
   - Performs a non-interactive `apt-get update && apt-get full-upgrade`.
   - Verifies the highest installed `linux-image-*` package meets `>= {{ template_min_kernel_version }}` (`6.12.113`, addressing CVE-2026-98432 and CVE-2026-99999) and runs `update-grub`.
3. **Baseline Packages & Services**:
   - Installs and enables `qemu-guest-agent`, `unattended-upgrades`, and `ca-certificates`.
   - Configures `/etc/apt/apt.conf.d/20auto-upgrades` and `/etc/apt/apt.conf.d/52unattended-upgrades-security-only` so `unattended-upgrades` applies **Debian-Security** updates only (`origin=Debian,codename=${distro_codename}-security,label=Debian-Security`).
4. **SSH & Kernel Sysctl Hardening**:
   - Configures `/etc/ssh/sshd_config.d/00-hardened.conf` and `/etc/ssh/sshd_config.d/99-hardened.conf` (plus `/etc/cloud/cloud.cfg.d/99-hardened-ssh.cfg`) with:
     - `PasswordAuthentication no`
     - `PermitRootLogin no`
     - `KbdInteractiveAuthentication no`
   - Writes `/etc/sysctl.d/99-disable-mptcp.conf` setting `net.mptcp.enabled = 0`.
5. **Clone Hygiene**:
   - Truncates `/etc/machine-id` (and symlinks `/var/lib/dbus/machine-id`) so each clone generates a unique machine ID on first boot.
   - Removes `/etc/ssh/ssh_host_*` so fresh SSH host keys are generated on first boot.
6. **Proxmox VM Hardware Profile**:
   - `2048 MB` RAM, `2` cores (`--cpu host`), `--agent 1`, `--scsihw virtio-scsi-single`, `local-lvm` disk (`+20G`), `cloudinit` drive on `ide2`, and serial console (`serial0`).
7. **Linked-Clone Safety Guard**:
   - `force_recreate` defaults to `false`.
   - Even when `force_recreate: true` is passed, the role checks `qm config` across all VMs on the node and refuses to destroy the template if any VM references `base-<template_vmid>-disk-`.

## Monthly Rebuild Procedure

To publish a new monthly hardened template without disturbing existing templates or linked clones:

1. Allocate a new `template_vmid` (or keep `9014` only if no linked clones depend on it) and update `template_name` to `debian-13-hardened-YYYYMMDD` (plus `template_min_kernel_version` if raising the floor) in:
   - `config/roles/proxmox_template_builder/defaults/main.yml`
   - `config/playbooks/create_templates.yml`
2. Run the playbook against the Proxmox host:
   ```bash
   ANSIBLE_CONFIG=config/ansible.cfg ansible-playbook \
     -i '192.0.2.101,' -u terraform -b \
     config/playbooks/create_templates.yml
   ```
3. Verify the new template by cloning a temporary full-clone VM, checking `cloud-init status`, `qm agent <vmid> ping`, `uname -r`, `unattended-upgrades`, `sshd -T`, `sysctl net.mptcp.enabled`, and `/etc/machine-id`, then destroying the temporary clone.
4. Update non-Kubernetes IaC references (`infra/dev/*/variables.tf`, `vars.tf`) to point future deployments at the new template.
