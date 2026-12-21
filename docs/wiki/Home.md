![wiki-banner.svg](images/wiki-banner.svg)

# Welcome to Seadogger Homelab

> **Production-Ready Single-Node Kubernetes Homelab on Raspberry Pi 5**
>
> A declarative, low-power homelab running K3s, ArgoCD GitOps, `local-path-retain` NVMe storage, Google Drive `rclone` media streaming, and off-cluster Velero GCS backups on ARM64 hardware.

![accent-divider.svg](images/accent-divider.svg)

## 🚀 Quick Start

**New to this project?** Start here:

1. **[[01-Overview]]** — Understanding the Seadogger Homelab architecture
2. **[[03-Hardware-and-Network]]** — Single-node Pi 5 hardware and network setup
3. **[[04-Bootstrap-and-Cold-Start]]** — Deploy from scratch with Ansible & ArgoCD
4. **[[09-Apps]]** — Explore active applications

**Operating or troubleshooting?**
- **[[12-Troubleshooting]]** — Common issues and solutions
- **[[17-Runbooks]]** — Operational procedures
- **[[23-Disaster-Recovery-Restore]]** — Velero GCS backup and restore procedures

![accent-divider.svg](images/accent-divider.svg)

## 📚 Documentation Structure

### 🧭 Essentials
Get started and understand the fundamentals.

| Document | Description |
|----------|-------------|
| **[[01-Overview]]** | Project vision, features, and single-node architecture overview |
| **[[02-Architecture]]** | System architecture, C4 diagrams, and design decisions |

### ⚙️ Platform
Core infrastructure components and deployment.

| Document | Description |
|----------|-------------|
| **[[03-Hardware-and-Network]]** | Raspberry Pi 5 (`yoda`) hardware BoM and network topology |
| **[[04-Bootstrap-and-Cold-Start]]** | Complete deployment guide with Ansible automation |
| **[[05-GitOps-and-IaC]]** | GitOps workflow with ArgoCD and Infrastructure as Code |

### 📦 Services
Infrastructure and applications powering the homelab.

| Document | Description |
|----------|-------------|
| **[[06-Storage-Rook-Ceph]]** | Local NVMe storage (`local-path-retain`) and Google Drive `rclone` mount (Rook-Ceph retired) |
| **[[07-Networking-and-Ingress]]** | MetalLB, Traefik ingress, Pi-hole DNS, and internal routing |
| **[[08-Security-and-Certificates]]** | Internal PKI, cert-manager, and TLS certificates |
| **[[09-Apps]]** | Active applications: Pi-hole, Jellyfin, Home Assistant, Mealie |
| **[[20-HDHomeRun-Guide]]** | HDHomeRun live TV + XMLTV guide setup for Jellyfin |
| **[[16-Pro-Overlays-and-SSO]]** | Pro add-ons: Portal, Velero GCS backups, resource monitor, node sensors |

### 📊 Operations
Monitor, maintain, and recover the homelab.

| Document | Description |
|----------|-------------|
| **[[10-Benchmarking]]** | Storage performance benchmarks and testing |
| **[[12-Troubleshooting]]** | Common problems and debugging procedures |
| **[[15-CI-CD-and-GitHub-Actions]]** | Continuous integration and automated wiki publishing |
| **[[17-Runbooks]]** | Operational runbooks and procedures |
| **[[23-Disaster-Recovery-Restore]]** | Velero + Kopia GCS backup and recovery runbook |
| **[[27-Deployment-and-Validation]]** | Deployment ownership, Ansible flags, and CI validation |
| **[[30-Cluster-Resource-Monitor]]** | Host housekeeping, container metrics, and resource-monitor history |

### 🧠 Knowledge
Deep dives, design decisions, and historical context.

| Document | Description |
|----------|-------------|
| **[[13-ADR-Index]]** | Architecture Decision Records (ADRs) |
| **[[14-Design-Deep-Dives]]** | Technical deep dives into complex topics |
| **[[19-Refactoring-Roadmap]]** | Historical roadmap and improvement tracking |
| **[[21-Deployment-Dependencies]]** | Dependency analysis and GitOps architecture |

![accent-divider.svg](images/accent-divider.svg)

## 🏗️ Tech Stack

**Platform:**
- **Compute:** 1× Raspberry Pi 5 (8 GB RAM, 500 GB NVMe, PoE/NVMe HAT) — control plane & single-node host `yoda`
- **OS:** Debian GNU/Linux 12 (Bookworm, ARM64)
- **Kubernetes:** K3s (lightweight Kubernetes)

**Infrastructure:**
- **GitOps:** ArgoCD for declarative, self-healing deployments
- **Storage:** `local-path-retain` (default StorageClass on `yoda`'s NVMe at `/var/lib/rancher/k3s/storage`, `Retain` reclaim policy) + read-only host systemd `rclone` mount of Google Drive (`HomeMedia`) at `/mnt/gdrive-homemedia`; see [[06-Storage-Rook-Ceph]]
- **Backups:** Velero + Kopia daily backups to Google Cloud Storage (`seadogger-homelab-velero-backups`, Pro)
- **Load Balancer:** MetalLB L2 (`192.168.1.241` Traefik, `192.168.1.250` Pi-hole)
- **Ingress & PKI:** Traefik + cert-manager with internal CA (`internal-local-issuer`)

**Active Applications:**
- **DNS / Ad Blocking:** Pi-hole (+ `cloudflared` multi-provider DoH)
- **Media Server:** Jellyfin (Google Drive `rclone` media + HDHomeRun live TV via `xmltv-proxy`)
- **Smart Home:** Home Assistant (ONVIF cameras, Lovelace dashboards, Mealie integration)
- **Recipes & Meal Planning:** Mealie
- **Pro Add-Ons:** Portal dashboard (with live `yoda` node-sensors and memory/OOM panels), Velero + Velero UI, Resource Monitor, Node Sensors, FPA Relay Egress

**Retired Components:**
- Worker nodes (`anakin`, `obiwan`, `rey`), Rook-Ceph, Nextcloud, N8N, Ember Trail, Paperclip, and Google Workspace MCP were retired during the December 2026 simplification to a single-node Raspberry Pi 5.

![accent-divider.svg](images/accent-divider.svg)

## 📖 Learning Resources

- [K3s Documentation](https://docs.k3s.io/)
- [Kubernetes Basics](https://kubernetes.io/docs/tutorials/kubernetes-basics/)
- [ArgoCD Getting Started](https://argo-cd.readthedocs.io/en/stable/getting_started/)
- [Kustomize Tutorial](https://kubectl.docs.kubernetes.io/guides/introduction/kustomize/)
- [Ansible Documentation](https://docs.ansible.com/)

![accent-divider.svg](images/accent-divider.svg)

## 📊 Project Status

**Topology:** Single-Node Raspberry Pi 5 (`yoda`)
**Cluster Uptime:** Running 24/7
**Backups:** Daily Velero + Kopia backups to Google Cloud Storage

---

<div align="center">

**Built with ❤️ using Raspberry Pi, Kubernetes, and Open Source**

[GitHub Repository](https://github.com/seadogger-tech/seadogger-homelab) • [Issue Tracker](https://github.com/seadogger-tech/seadogger-homelab/issues) • [Wiki Home](Home)

</div>
