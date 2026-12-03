# Minimal variables needed for provider (to allow tofu init)
variable "proxmox_api_url" {
  type      = string
  sensitive = true
}
variable "proxmox_api_username" {
  type      = string
  sensitive = true
}
variable "proxmox_api_password" {
  type      = string
  sensitive = true
}
variable "proxmox_ssh_user" {
  type      = string
  sensitive = true
}
variable "proxmox_ssh_private_key" {
  type      = string
  sensitive = true
}
variable "proxmox_node_name" {
  type    = string
  default = "lab-host"
}
variable "proxmox_ssh_address" {
  type    = string
  default = "lab-host.example.com"
}
variable "proxmox_ssh_port" {
  type      = number
  sensitive = true
}

# Existing Raspberry Pi settings
variable "pi_ip" {
  type     = string
  nullable = false
  validation {
    condition = anytrue([
      for subnet in ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"] :
      try(cidrcontains(subnet, var.pi_ip), false)
    ])
    error_message = "pi_ip must be a private IPv4 resolver address. Set it in an untracked tfvars file."
  }
}
variable "pi_user" {
  type    = string
  default = ""
}
