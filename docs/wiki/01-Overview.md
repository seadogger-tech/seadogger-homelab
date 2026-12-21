![wiki-banner.svg](images/wiki-banner.svg)
![accent-divider.svg](images/accent-divider.svg)
# Overview

The primary goal of this project is to provide a clean, reproducible, and well-documented guide for running a Kubernetes (K3s) homelab on Raspberry Pi 5 hardware. Host provisioning and cluster bootstrap are automated with Ansible, and applications are managed declaratively via ArgoCD GitOps.

![accent-divider.svg](images/tech-stack.png)

![accent-divider.svg](images/accent-divider.svg)
# Problem Statement

Setting up a personal homelab on Raspberry Pi hardware can quickly become fragile or over-engineered when distributed storage, manual config drift, and multi-node complexity pile up. This project focuses on a lean, automated single-node K3s deployment backed by local NVMe storage, read-only cloud media streaming, and off-cluster Velero GCS backups.

![accent-divider.svg](images/accent-divider.svg)
# Key Goals

* **Reproducibility:** The setup and deployment process is documented and scripted so the homelab can be rebuilt cleanly from Git and off-cluster backups.
* **Automation:** Ansible handles OS tuning, K3s bootstrap, `rclone` mount configuration, PKI, and ArgoCD Application registration.
* **GitOps:** ArgoCD continuously reconciles all workloads declaratively from Git with `selfHeal: true`.
* **Low Footprint:** Runs all active home services comfortably on a single 8 GB Raspberry Pi 5 (`yoda`) with generous memory and NVMe headroom.
* **Extensibility:** Modular Kustomize and Helm manifests make it straightforward to add or retire services cleanly.

![accent-divider.svg](images/accent-divider.svg)
# Target Audience

* **Homelab Enthusiasts:** Running reliable, low-power home infrastructure (DNS, media, smart home, recipes).
* **Developers:** Wanting a real ARM64 Kubernetes + GitOps environment at home.
* **Learners:** Exploring K3s, ArgoCD, Ansible, MetalLB, Traefik, cert-manager, and Velero.

![accent-divider.svg](images/accent-divider.svg)
# How It Works

Ansible playbooks configure the Raspberry Pi 5 (`yoda`), install K3s, MetalLB, `local-path-retain`, ArgoCD, internal PKI (`cert-manager`), and register ArgoCD Applications. From there, ArgoCD reconciles all Core and Pro workloads automatically from Git.

![accent-divider.svg](images/accent-divider.svg)
# Core Technologies

* **Hardware:** Single Raspberry Pi 5 (8 GB RAM, 500 GB NVMe, PoE/NVMe HAT) — host `yoda`
* **Operating System:** Debian GNU/Linux 12 (Bookworm, ARM64)
* **Container Orchestration:** Kubernetes (K3s)
* **Infrastructure Automation:** Ansible
* **GitOps:** ArgoCD
* **Persistent Storage:** `local-path-retain` on `yoda`'s NVMe (`/var/lib/rancher/k3s/storage`, `Retain` reclaim policy)
* **Bulk Media:** Google Drive `HomeMedia` mounted read-only via host systemd `rclone` (`/mnt/gdrive-homemedia` → Jellyfin `/media`)
* **Backups:** Velero + Kopia daily backups to Google Cloud Storage (Pro)
* **Load Balancer:** MetalLB L2 (`192.168.1.241` Traefik, `192.168.1.250` Pi-hole)
* **Ingress & PKI:** Traefik + cert-manager (`internal-local-issuer`)
* **Core Apps:** Pi-hole, Jellyfin (+ HDHomeRun `xmltv-proxy`), Home Assistant, Mealie
* **Pro Add-Ons:** Portal (with live node-sensors & memory/OOM views), Velero + Velero UI, Resource Monitor, Node Sensors, FPA Relay Egress

![accent-divider.svg](images/accent-divider.svg)
# Project Status

**Status:** Production (Single-Node Consolidation completed December 2026)
**Cluster State:** Running 24/7 on `yoda` with all workloads `Synced Healthy`

## What Works

* **Single-Node K3s Control Plane (`yoda`):** Runs all infrastructure and application workloads with ~2.8 GiB available RAM and ~400 GiB free NVMe.
* **Local NVMe Storage (`local-path-retain`):** Replaced Rook-Ceph in December 2026, reclaiming ~10.7 GiB of RAM across the cluster and removing distributed storage complexity.
* **Google Drive Media Streaming:** Replaced Nextcloud local storage; Jellyfin streams directly from read-only `/mnt/gdrive-homemedia` with a 100 GiB VFS cache on `yoda`'s NVMe.
* **Networking & PKI:** MetalLB, Traefik, Pi-hole DNS, and cert-manager TLS certificates (plus direct HTTP route for Apple TV Swiftfin on Jellyfin).
* **GitOps & Off-Cluster DR:** ArgoCD manages all Core and Pro apps; Velero backs up all surviving PVCs daily to GCS Standard.
* **Portal (Pro):** Single dashboard with app shortcuts, live `yoda` hardware sensors (temperature & fan RPM), and cluster memory/OOM panels.

## Retired Services

To keep the homelab simple, fast, and low-power on a single Pi 5, the following previously documented components were retired:
* **Worker nodes (`anakin`, `obiwan`, `rey`)** — drained, wiped, and retired in December 2026.
* **Rook-Ceph** — replaced by `local-path-retain` + Velero GCS backups.
* **Nextcloud & N8N** — retired (media moved to Google Drive).
* **Paperclip & Google Workspace MCP** — archived to GCS and retired in December 2026.

![accent-divider.svg](images/accent-divider.svg)
# Prerequisites

## Hardware Requirements
- 1× Raspberry Pi 5 (8 GB RAM) with 500 GB NVMe SSD
- PoE+ switch + Pi 5 PoE/NVMe HAT (recommended for single-cable power & Gigabit Ethernet)
- Hardwired Ethernet (Wi-Fi disabled for K3s stability)

## Network Setup
- Static DHCP IP reservation for `yoda` (`192.168.1.95`)
- Dedicated MetalLB IP pool (`192.168.1.241–192.168.1.254`), kept outside the router DHCP pool
- WireGuard VPN on the gateway (optional, for remote access to internal services)

## Software Requirements
- Passwordless SSH enabled on `yoda`
- Ansible and `kubectl` installed on the operator workstation

![accent-divider.svg](images/accent-divider.svg)
# Author
Originally forked from [Jeff Geerling](https://www.jeffgeerling.com)'s Pi-Cluster project and evolved by [seadogger-tech](https://github.com/seadogger-tech).
