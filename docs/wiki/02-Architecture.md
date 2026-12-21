![wiki-banner.svg](images/wiki-banner.svg)
![accent-divider.svg](images/accent-divider.svg)
# Architecture

This document describes the single-node system architecture, key technical decisions, and design patterns used in `seadogger-homelab`.

![accent-divider.svg](images/accent-divider.svg)
## Interactive Architecture Diagrams

Visual representations at different levels of abstraction, following C4 model principles.

---
> **🌙 Diagram Viewing Recommendation**
>
> The Mermaid diagrams below are **optimized for GitHub Dark Mode** for maximum readability.
---

### Level 1: System Context

Shows the homelab system, users, and external integrations.

```mermaid
graph TB
    LAN_User([👤 LAN User<br/>Local Network])
    VPN_User([👤 External User<br/>WireGuard VPN])
    Admin([👤 Administrator])

    subgraph UDM["🛡️ Ubiquiti Dream Machine SE"]
        Firewall[Firewall<br/>+ WireGuard Server]
    end

    subgraph Homelab["🏠 Seadogger Homelab"]
        K3s["K3s Single-Node Cluster<br/>Raspberry Pi 5 (yoda)"]
    end

    subgraph GCP["☁️ Google Cloud"]
        GCS[GCS Standard<br/>Velero Backups]
        GDrive[Google Drive<br/>Read-Only HomeMedia]
    end

    GitHub[🔧 GitHub<br/>GitOps Repositories]
    HDHomeRun[📺 HDHomeRun<br/>Live TV Tuner]
    Devices[📱 Home Devices<br/>Apple TVs, Phones, IoT]

    LAN_User -->|HTTPS / HTTP| K3s
    VPN_User -->|Encrypted Tunnel| Firewall
    Firewall -->|HTTPS| K3s
    Admin -->|kubectl / Ansible| K3s

    K3s -->|GitOps Sync| GitHub
    K3s -->|Daily Kopia Backup| GCS
    K3s -->|rclone VFS Read-Only| GDrive
    K3s -->|Stream Live TV| HDHomeRun
    Devices -->|DNS:53| K3s

    style UDM fill:#1e3a5f,stroke:#4a90e2,stroke-width:3px
    style Homelab fill:#2d5016,stroke:#5a9216,stroke-width:3px
    style K3s fill:#1e3a5f,stroke:#4a90e2,stroke-width:2px,color:#fff
    style GCP fill:#7b1fa2,stroke:#ce93d8,stroke-width:3px
    style GCS fill:#1e3a5f,stroke:#4a90e2,stroke-width:2px,color:#fff
    style GDrive fill:#1e3a5f,stroke:#4a90e2,stroke-width:2px,color:#fff
    style GitHub fill:#8b4513,stroke:#d4a373,stroke-width:2px,color:#fff
```

**Key Access Patterns:**
- **LAN Users:** Direct access to `*.seadogger-homelab` services via Pi-hole DNS → Traefik VIP (`192.168.1.241`)
- **External Users:** WireGuard VPN through Ubiquiti Dream Machine → Homelab
- **Administrators:** Direct `kubectl` and Ansible access to `yoda`
- **Cloud Storage:** Daily Velero Kopia backups to GCS Standard; Jellyfin streams bulk media read-only from Google Drive via host `rclone`

![accent-divider.svg](images/accent-divider.svg)
### Level 2: Container Diagram — Single-Node K3s (`yoda`)

Shows infrastructure and application workloads running on `yoda`.

```mermaid
graph TB
    User([👤 User<br/>LAN or VPN])

    subgraph K3s["K3s Single-Node Cluster (yoda — Pi 5 8GB / 500GB NVMe)"]
        subgraph Infrastructure["🏗️ Infrastructure"]
            Traefik[Traefik<br/>Ingress Controller]
            MetalLB[MetalLB<br/>L2 Load Balancer]
            LocalPath[local-path-retain<br/>NVMe Storage]
            Rclone[Host rclone systemd<br/>/mnt/gdrive-homemedia]
            CertMgr[cert-manager<br/>Internal PKI]
            ArgoCD[ArgoCD<br/>GitOps Engine]
            PiHole[Pi-hole + DoH<br/>DNS & Ad-Blocking]
        end

        subgraph Apps["📦 Core Applications"]
            Jellyfin[Jellyfin + xmltv-proxy<br/>Media & Live TV]
            HA[Home Assistant<br/>Smart Home]
            Mealie[Mealie<br/>Recipes & Meal Plans]
        end

        subgraph Pro["💼 Pro Add-Ons"]
            Portal[Portal<br/>Dashboard + Sensors/Memory UI]
            Velero[Velero + Velero UI<br/>GCS Kopia Backups]
            ResMon[Resource Monitor<br/>Memory & OOM History]
            Sensors[Node Sensors<br/>Temp & Fan Exporter]
            FPA[FPA Relay Egress<br/>Cloudflare Tunnel]
        end
    end

    GitHub[🔧 GitHub]
    GCS[💾 GCS Standard]
    GDrive[☁️ Google Drive]

    User -->|HTTPS:443| Traefik
    User -->|DNS:53| PiHole

    Traefik --> Jellyfin
    Traefik --> HA
    Traefik --> Mealie
    Traefik --> Portal
    Traefik --> Velero

    ArgoCD -->|Deploys| Apps
    ArgoCD -->|Deploys| Pro
    ArgoCD -->|Syncs| GitHub

    MetalLB -->|192.168.1.241| Traefik
    MetalLB -->|192.168.1.250| PiHole

    CertMgr -->|TLS Certs| Traefik

    PiHole --> LocalPath
    Jellyfin --> LocalPath
    Jellyfin -->|RO hostPath /media| Rclone
    HA --> LocalPath
    Mealie --> LocalPath
    ResMon --> LocalPath

    Rclone -->|Read-Only VFS| GDrive
    Velero -->|Daily Backup| GCS

    style Infrastructure fill:#1e3a5f,stroke:#4a90e2,stroke-width:3px
    style Apps fill:#2d5016,stroke:#5a9216,stroke-width:3px
    style Pro fill:#7b1fa2,stroke:#9c27b0,stroke-width:3px,stroke-dasharray: 5 5
    style K3s fill:#1e3a5f,stroke:#4a90e2,stroke-width:3px
```

**Legend:**
- 🏗️ Infrastructure — Core cluster services on `yoda`
- 📦 Core Applications — Public `seadogger-homelab` workloads
- 💼 Pro Add-Ons — Private `seadogger-homelab-pro` workloads (dashed border)

![accent-divider.svg](images/accent-divider.svg)
### Level 3: GitOps Deployment Pipeline

Shows how ArgoCD deploys applications from Git to `yoda`.

```mermaid
graph LR
    subgraph Git["📁 Git Repositories"]
        Manifests[Kubernetes<br/>Manifests]
        Kustomize[Kustomize<br/>Overlays]
        Helm[Helm<br/>Values]
    end

    subgraph ArgoCD["🔄 ArgoCD"]
        RepoServer[Repo Server<br/>Fetch & Render]
        AppController[Application<br/>Controller]
    end

    subgraph K3s["☸️ K3s API (yoda)"]
        CRDs[Application CRDs]
        Controllers[K8s Controllers<br/>Reconcile]
    end

    subgraph Cluster["🚀 Running Workloads"]
        Infra[Infrastructure]
        Applications[Applications]
    end

    Manifests --> RepoServer
    Kustomize --> RepoServer
    Helm --> RepoServer

    RepoServer --> AppController
    AppController --> CRDs
    CRDs --> Controllers
    Controllers -->|Deploy| Infra
    Controllers -->|Deploy| Applications

    style Git fill:#8b4513,stroke:#d4a373,stroke-width:2px,color:#fff
    style ArgoCD fill:#7b1fa2,stroke:#ce93d8,stroke-width:2px,color:#fff
    style K3s fill:#1e3a5f,stroke:#4a90e2,stroke-width:2px,color:#fff
    style Cluster fill:#2d5016,stroke:#5a9216,stroke-width:2px,color:#fff
```

![accent-divider.svg](images/accent-divider.svg)
### Level 3: Storage Architecture

See **[[06-Storage-Rook-Ceph]]** for the current `local-path-retain` NVMe and Google Drive `rclone` storage architecture (plus the historical note on Rook-Ceph retirement).

![accent-divider.svg](images/accent-divider.svg)
### Level 3: Network & Security

See **[[07-Networking-and-Ingress]]** for MetalLB, Traefik, Pi-hole DNS, and cert-manager flows.

![accent-divider.svg](images/accent-divider.svg)
## Core Architecture

The cluster runs as a **single-node K3s instance on `yoda`** (Raspberry Pi 5, 8 GB RAM, 500 GB NVMe):

* **Control Plane & Workloads (`yoda`):** Runs Kubernetes control plane components, infrastructure (Traefik, MetalLB, cert-manager, ArgoCD, `local-path-provisioner`), and all Core & Pro applications. Former worker nodes (`anakin`, `obiwan`, `rey`) were retired in December 2026 to cut power, RAM overhead, and operational complexity.
* **Persistent Storage (`local-path-retain`):** Default StorageClass (`Retain` reclaim policy, `WaitForFirstConsumer`) backed by `yoda`'s NVMe at `/var/lib/rancher/k3s/storage`. Every stateful app (`pihole`, `jellyfin`, `mealie`, `home-assistant`, `resource-monitor`) pins to `yoda` with `Recreate` strategy (or single-replica StatefulSet).
* **Bulk Media (`rclone`):** `HomeMedia` lives in Google Drive and is mounted read-only on `yoda` at `/mnt/gdrive-homemedia` via `rclone-gdrive-homemedia.service` with a 100 GiB VFS disk cache, exposed to Jellyfin as `/media`.
* **Off-Cluster Backups:** Velero + Kopia runs daily backups of all surviving PVCs to GCS Standard (`seadogger-homelab-velero-backups`), replacing local distributed replication with true off-site disaster recovery.
* **Networking:** MetalLB L2 advertises `192.168.1.241` (Traefik) and `192.168.1.250` (Pi-hole). `home-assistant` (`8123`) and `jellyfin` (`8096`) run with `hostNetwork: true` on `yoda` (`192.168.1.95`) with zero port conflicts.

![accent-divider.svg](images/accent-divider.svg)
## Key Technical Decisions

* **Single-Node K3s:** Keeps full Kubernetes + GitOps ergonomics (ArgoCD, Kustomize, cert-manager, Velero, NetworkPolicies) while eliminating multi-node Ceph RAM overhead (~10.7 GiB saved) and hardware sprawl.
* **Infrastructure as Code + GitOps:** Ansible bootstraps the host, K3s, Secrets, `rclone`, and ArgoCD Applications; ArgoCD continuously reconciles every workload from Git.
* **Local NVMe + Off-Site GCS Backups:** Replaces Rook-Ceph's 3-node erasure coding with fast local NVMe (`local-path-retain`) paired with automated daily off-cluster GCS backups.
* **Internal PKI + WireGuard:** All internal web UIs use cert-manager TLS signed by `internal-local-issuer` (with an additional direct HTTP route on Jellyfin for Apple TV Swiftfin), and remote access terminates via WireGuard on the gateway.

![accent-divider.svg](images/accent-divider.svg)
## Repository Structure

* `.github/workflows/`: CI checks (Helm/Kustomize contracts, apply flags, local storage, automated wiki sync)
* `ansible/`: Host tuning, K3s bootstrap, `rclone` mount, PKI, and ArgoCD Application tasks
* `deployments/`: Helm values and Kustomize manifests reconciled by ArgoCD (`jellyfin`, `home-assistant`, `mealie`, `pihole`, `local-storage`, `argocd`, `cert-manager`, `metallb`, `traefik`)
* `docs/wiki/`: Source of truth for the GitHub Wiki
* `useful_scripts/`: NVMe boot prep, HDHomeRun XMLTV helper, and wiki preflight tools

![accent-divider.svg](images/accent-divider.svg)
## See Also

- **[[03-Hardware-and-Network]]** — Single-node Pi 5 BoM and IP plan
- **[[06-Storage-Rook-Ceph]]** — `local-path-retain` NVMe and Google Drive `rclone` storage
- **[[23-Disaster-Recovery-Restore]]** — Velero GCS backup and restore runbook
- **[[13-ADR-Index]]** — Architecture Decision Records
