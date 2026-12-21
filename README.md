<p align="center">
  <img src="assets/branding/wiki-banner-with-logo.svg"
       alt="Seadogger Homelab — Keep Your Data to Yourself"
       width="100%" />
</p>

<div align="center">

**Production-Ready Kubernetes Homelab on Raspberry Pi 5**

[![Wiki](https://img.shields.io/badge/📖-Wiki-blue)](https://github.com/seadogger-tech/seadogger-homelab/wiki) [![Issues](https://img.shields.io/github/issues/seadogger-tech/seadogger-homelab)](https://github.com/seadogger-tech/seadogger-homelab/issues) [![License](https://img.shields.io/github/license/seadogger-tech/seadogger-homelab)](LICENSE)

*Declarative infrastructure • GitOps automation • Self-hosted simplicity*

[Features](#-features) • [Quick Start](#-quick-start) • [Documentation](#-documentation) • [Tech Stack](#-tech-stack)

</div>

---

## 🚀 Overview

**Seadogger Homelab** is a fully automated, production-ready single-node Kubernetes (K3s) homelab running on Raspberry Pi 5 hardware. Deploy a complete self-hosted stack using Ansible and ArgoCD GitOps: network-wide DNS ad-blocking, media streaming with live TV, smart-home automation, and recipe/meal planning.

**Perfect for:**
- 🏠 **Homelab enthusiasts** seeking production-quality, low-power infrastructure
- 💻 **Developers** needing a clean local ARM64 Kubernetes environment
- 🎓 **Students** learning Kubernetes, Ansible, and GitOps
- 🔒 **Privacy advocates** wanting self-hosted home services

![Tech Stack](docs/wiki/images/tech-stack.png)

---

## ✨ Features

### 🏗️ **Core Infrastructure**
- **K3s Kubernetes** — Lightweight, single-node Raspberry Pi 5 (`yoda`) cluster
- **ArgoCD GitOps** — Declarative, self-healing application deployments
- **`local-path-retain` NVMe Storage** — Simple, fast local NVMe storage with `Retain` reclaim policy (Rook-Ceph retired)
- **Google Drive `rclone` Mount** — Read-only host systemd mount (`/mnt/gdrive-homemedia`) feeding Jellyfin `/media`
- **MetalLB** — Bare-metal L2 LoadBalancer VIPs (`192.168.1.241` Traefik, `192.168.1.250` Pi-hole)
- **Traefik Ingress** — HTTPS with internal PKI via cert-manager
- **Ansible Automation** — Declarative host, k3s, and bootstrap playbooks

### 📦 **Applications**
- **🛡️ Pi-hole** — Network-wide DNS and ad-blocking with multi-provider DoH (`cloudflared`)
- **🎬 Jellyfin** — Media server backed by Google Drive `rclone` + live TV via HDHomeRun (`xmltv-proxy`)
- **🏠 Home Assistant** — Smart-home automation hub with ONVIF cameras and Mealie integration
- **🍳 Mealie** — Self-hosted recipe manager and meal planner

### 🔐 **Security & Reliability**
- Internal PKI (`internal-local-issuer`) with cert-manager
- WireGuard VPN for remote access via gateway
- Off-cluster daily Velero + Kopia backups to Google Cloud Storage (Pro)
- 24/7 single-node operation at low power draw

---

## 🎯 Quick Start

### Prerequisites
- **Hardware:** 1× Raspberry Pi 5 (8GB RAM) with PoE/NVMe HAT and 500GB NVMe SSD (`yoda`)
- **Network:** Static IP (`192.168.1.95`), MetalLB range (`192.168.1.241–254`)
- **Software:** Ansible, `kubectl`

### Deploy in 3 Steps

```bash
# 1. Clone repository
git clone https://github.com/seadogger-tech/seadogger-homelab.git
cd seadogger-homelab

# 2. Configure your node
cp ansible/example.config.yml ansible/config.yml
# Edit ansible/config.yml with your settings
# Edit ansible/hosts.ini with your Pi IP address

# 3. Deploy everything
ansible-playbook ansible/main.yml
```

---

## 📖 Documentation

Comprehensive guides live in the **[GitHub Wiki](https://github.com/seadogger-tech/seadogger-homelab/wiki)**:

| Documentation | Description |
|---------------|-------------|
| **[Architecture](https://github.com/seadogger-tech/seadogger-homelab/wiki/02-Architecture)** | System design and C4 diagrams |
| **[Bootstrap Guide](https://github.com/seadogger-tech/seadogger-homelab/wiki/04-Bootstrap-and-Cold-Start)** | Complete deployment walkthrough |
| **[Hardware Setup](https://github.com/seadogger-tech/seadogger-homelab/wiki/03-Hardware-and-Network)** | Single-node BoM and network topology |
| **[Storage Architecture](https://github.com/seadogger-tech/seadogger-homelab/wiki/06-Storage-Rook-Ceph)** | `local-path-retain` NVMe storage & Google Drive `rclone` (Rook-Ceph retired) |
| **[Disaster Recovery](https://github.com/seadogger-tech/seadogger-homelab/wiki/23-Disaster-Recovery-Restore)** | Velero + Kopia GCS backup and restore procedures |
| **[Troubleshooting](https://github.com/seadogger-tech/seadogger-homelab/wiki/12-Troubleshooting)** | Common issues and solutions |
| **[Runbooks](https://github.com/seadogger-tech/seadogger-homelab/wiki/17-Runbooks)** | Operational procedures |

---

## 🏗️ Tech Stack

<table>
<tr>
<td width="50%">

**Platform & Infrastructure**
- Raspberry Pi OS (Bookworm, ARM64)
- K3s Kubernetes (single-node `yoda`)
- Ansible automation & ArgoCD GitOps
- `local-path-retain` NVMe storage
- Host systemd `rclone` Google Drive mount
- MetalLB + Traefik + cert-manager PKI

</td>
<td width="50%">

**Applications**
- **Core:** Pi-hole · Jellyfin (+ HDHomeRun) · Home Assistant · Mealie
- **Pro:** Portal · Velero GCS Backups · Resource Monitor · Node Sensors · FPA Relay Egress

</td>
</tr>
</table>

---

## 📊 Project Status

**Architecture:** Single-Node Raspberry Pi 5 (`yoda`, 8 GB RAM, 500 GB NVMe)
**Cluster Uptime:** Running 24/7
**Retired Components:** Former 3 worker nodes (`anakin`, `obiwan`, `rey`), Rook-Ceph, Nextcloud, N8N, Paperclip, and Google Workspace MCP were retired to simplify operations and reduce power/RAM overhead.

---

## 📜 License

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">

**Built with ❤️ using Raspberry Pi, Kubernetes, and Open Source**

[📖 Wiki](https://github.com/seadogger-tech/seadogger-homelab/wiki) • [🐛 Issues](https://github.com/seadogger-tech/seadogger-homelab/issues) • [💬 Discussions](https://github.com/seadogger-tech/seadogger-homelab/discussions)

</div>
