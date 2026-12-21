![wiki-banner.svg](images/wiki-banner.svg)
![accent-divider.svg](images/accent-divider.svg)
# Storage Architecture (`local-path-retain` & Google Drive `rclone`)

> **Rook-Ceph Retired (December 2026):** Rook-Ceph and the former 3 worker nodes (`anakin`, `obiwan`, `rey`) were retired to reclaim ~10.7 GiB of RAM and simplify operations down to a single Raspberry Pi 5 (`yoda`). This page keeps its original slug (`06-Storage-Rook-Ceph`) so existing wiki links stay intact.

The cluster now separates storage cleanly into two tiers:
1. **Stateful application data (`local-path-retain`)** — fast local NVMe storage on `yoda` at `/var/lib/rancher/k3s/storage` with `Retain` reclaim policy, backed up off-cluster daily by Velero + Kopia to Google Cloud Storage.
2. **Bulk media library (`HomeMedia` on Google Drive)** — mounted read-only on `yoda` at `/mnt/gdrive-homemedia` via host systemd `rclone` with a 100 GiB VFS cache on `yoda`'s NVMe, exposed to Jellyfin as `/media`.

![accent-divider.svg](images/accent-divider.svg)
## Current Storage Architecture

```mermaid
graph TB
    subgraph Yoda["🖥️ yoda — Raspberry Pi 5 (500 GB NVMe)"]
        subgraph LocalStorage["💾 local-path-retain (DEFAULT · Retain · WaitForFirstConsumer)"]
            Dir["/var/lib/rancher/k3s/storage/"]
            PiholePVC["pihole/pihole (10 Gi)"]
            JellyfinPVC["jellyfin/jellyfin (15 Gi)"]
            HAPVC["home-assistant/home-assistant-0 (10 Gi)"]
            MealiePVC["mealie/mealie-data (10 Gi)"]
            ResMonPVC["resource-monitor/resource-monitor-history (1 Gi)"]
        end

        subgraph RcloneHost["📁 Host systemd rclone-gdrive-homemedia.service"]
            Mount["/mnt/gdrive-homemedia (read-only)"]
            Cache["VFS Disk Cache (max 100 GiB)<br/>/var/lib/rancher/k3s/storage/rclone-cache"]
        end
    end

    subgraph GCP["☁️ Google Cloud"]
        GDrive["Google Drive (HomeMedia)<br/>Movies, TV, Music, Photos"]
        GCS["GCS Standard Bucket<br/>Daily Velero + Kopia Backups"]
    end

    Dir --> PiholePVC
    Dir --> JellyfinPVC
    Dir --> HAPVC
    Dir --> MealiePVC
    Dir --> ResMonPVC

    GDrive -->|Read-Only VFS| Mount
    Mount --> Cache
    Mount -->|hostPath /media RO| JellyfinPVC

    PiholePVC -->|Daily Kopia| GCS
    JellyfinPVC -->|Daily Kopia| GCS
    HAPVC -->|Daily Kopia| GCS
    MealiePVC -->|Daily Kopia| GCS
    ResMonPVC -->|Daily Kopia| GCS

    style Yoda fill:#1e3a5f,stroke:#4a90e2,stroke-width:3px
    style LocalStorage fill:#2d5016,stroke:#5a9216,stroke-width:2px
    style RcloneHost fill:#7b1fa2,stroke:#ce93d8,stroke-width:2px
    style GCP fill:#8b4513,stroke:#d4a373,stroke-width:3px
```

![accent-divider.svg](images/accent-divider.svg)
## Storage Classes

| StorageClass | Provisioner | ReclaimPolicy | BindingMode | Default | Usage |
|--------------|-------------|---------------|-------------|---------|-------|
| **`local-path-retain`** | `rancher.io/local-path` | **Retain** | `WaitForFirstConsumer` | **Yes** | All stateful applications (`pihole`, `jellyfin`, `home-assistant`, `mealie`, `resource-monitor`). Defined in `core/deployments/local-storage/storageclass-local-path-retain.yaml`. |
| `local-path` | `rancher.io/local-path` | Delete | `WaitForFirstConsumer` | No | Built-in K3s class kept as non-default; avoid for persistent data. |

**Why `Retain` + `WaitForFirstConsumer`?**
- `Retain` ensures deleting a PVC or re-syncing an ArgoCD Application never deletes the underlying directory on `/var/lib/rancher/k3s/storage`.
- `WaitForFirstConsumer` ensures the PV binds after the pod's node affinity (`kubernetes.io/hostname: yoda`) is evaluated.
- Every stateful Deployment uses `strategy.type: Recreate` (or a single-replica `StatefulSet` for Home Assistant) so SQLite databases and single-writer files never have two pods competing for the same RWO volume.

![accent-divider.svg](images/accent-divider.svg)
## Active Persistent Volumes (`yoda`)

| Namespace | PVC | Size | App Data |
|-----------|-----|------|----------|
| `pihole` | `pihole` | 10 Gi | `gravity.db`, `pihole.toml`, custom lists & query log |
| `jellyfin` | `jellyfin` | 15 Gi | `/config` (`jellyfin.db`, metadata, trickplay, transcode cache) |
| `home-assistant` | `home-assistant-home-assistant-0` | 10 Gi | `/config` (SQLite recorder, Lovelace dashboards, HACS, integrations) |
| `mealie` | `mealie-data` | 10 Gi | `/app/data` (`mealie.db`, recipe images, backups) |
| `resource-monitor` | `resource-monitor-history` | 1 Gi | Memory/OOM journal & daily evaluation history (Pro) |

Total stateful PVC usage on `yoda` is ~8–10 GiB out of 457 GiB usable NVMe (~400 GiB free).

![accent-divider.svg](images/accent-divider.svg)
## Google Drive Read-Only Media Mount (`rclone`)

Large media files (`Backups`, `Datasets`, `Music`, `Photos`, `Videos`) live in Google Drive rather than consuming local NVMe capacity:

- **Provisioning:** `core/ansible/tasks/jellyfin_rclone_mount.yml` (runs on `control_plane`, i.e., `yoda`).
- **Systemd unit:** `rclone-gdrive-homemedia.service` mounts `homemedia-ro:` read-only at `/mnt/gdrive-homemedia` (`--read-only --allow-other --vfs-cache-mode full --vfs-cache-max-size 100G --cache-dir /var/lib/rancher/k3s/storage/rclone-cache`).
- **Jellyfin mount:** `core/deployments/jellyfin/jellyfin-values.yaml` binds hostPath `/mnt/gdrive-homemedia` into Jellyfin at `/media` (`readOnly: true`, `mountPropagation: HostToContainer`).
- **Verification on `yoda`:**
  ```bash
  systemctl status rclone-gdrive-homemedia.service
  ls -la /mnt/gdrive-homemedia
  ```

![accent-divider.svg](images/accent-divider.svg)
## Backup & Disaster Recovery

Because `local-path-retain` resides on a single NVMe drive, off-cluster backups are essential:
- **Velero + Kopia (Pro)** runs daily backups of all 5 surviving PVCs directly to **Google Cloud Storage Standard** (`seadogger-homelab-velero-backups`), excluding hostPath `/media` (already authoritative in Google Drive).
- See **[[23-Disaster-Recovery-Restore]]** for backup verification and restore runbooks.

![accent-divider.svg](images/accent-divider.svg)
## See Also

- **[[02-Architecture]]** — Single-node system architecture
- **[[03-Hardware-and-Network]]** — `yoda` NVMe hardware specifications
- **[[04-Bootstrap-and-Cold-Start]]** — Ansible bootstrap and `local-path-retain` setup
- **[[23-Disaster-Recovery-Restore]]** — Velero GCS backup and restore procedures
