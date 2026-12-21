![wiki-banner.svg](images/wiki-banner.svg)
![accent-divider.svg](images/accent-divider.svg)
# Backup and Disaster Recovery

This guide describes the backup sources and recovery workflow for the current single-node (`yoda`) homelab stack. Use it alongside the [diagnose-before-recovery runbook](17-Runbooks#diagnose-before-recovery). Keep original data and backup artifacts until any restored application is verified live.

![accent-divider](images/accent-divider.svg)
## Backup Sources

| Source | Owner | Coverage and Schedule | Storage Destination |
| --- | --- | --- | --- |
| **Velero + Kopia (`daily-backup`)** | Pro `deployments/velero/schedule.yaml` | Daily backup of all surviving application namespaces and `local-path-retain` PVCs (`pihole`, `jellyfin`, `home-assistant`, `mealie`, `resource-monitor`) | Google Cloud Storage Standard (`seadogger-homelab-velero-backups`) |
| **Google Drive (`HomeMedia`)** | Authoritative cloud storage | Bulk Jellyfin media library mounted read-only on `yoda` at `/mnt/gdrive-homemedia` | Google Drive (excluded from Velero PVC backup because it is a read-only hostPath mount) |
| **Encrypted Ansible Vaults** | Pro `ansible/*.vault.*` | Private `config.yml`, `core/ansible/config.yml`, and `hosts.ini` | Committed encrypted in private Pro Git repo |

Velero excludes K3s system namespaces (`kube-system`, `kube-public`, `kube-node-lease`), `velero` itself, and cluster-level infrastructure (which is rebuilt declaratively via Ansible + GitOps).

![accent-divider](images/accent-divider.svg)
## Read-Only Inventory

Run these read-only checks before planning a restore or verifying backup health:

```bash
kubectl get schedules,backups,backupstoragelocations -n velero
kubectl get podvolumebackups -n velero
kubectl get applications -n argocd
kubectl get pvc -A
```

For a candidate backup, verify:
1. `BackupStorageLocation/default` reports `Phase: Available`.
2. Target `Backup` has `Phase: Completed` and `Errors: 0`.
3. Every required `PodVolumeBackup` for that backup name has `Phase: Completed` with expected byte counts.

![accent-divider](images/accent-divider.svg)
## Triggering an On-Demand Backup

Before any major upgrade or cluster maintenance:

```yaml
apiVersion: velero.io/v1
kind: Backup
metadata:
  name: manual-pre-change-backup
  namespace: velero
spec:
  includedNamespaces:
    - pihole
    - jellyfin
    - home-assistant
    - mealie
    - resource-monitor
  defaultVolumesToFsBackup: true
  storageLocation: default
  ttl: 720h
```

Apply with `kubectl apply -f -` and watch `kubectl -n velero get backup manual-pre-change-backup -w` until `Phase=Completed`.

![accent-divider](images/accent-divider.svg)
## Recovery Path (Single-Node `yoda`)

### 1. Isolated Scratch Restore (Recommended Verification)
To inspect or test a backup without touching the live namespace, map the namespace to a scratch target and exclude ingress/certificate objects:

```yaml
apiVersion: velero.io/v1
kind: Restore
metadata:
  name: reviewed-isolated-restore
  namespace: velero
spec:
  backupName: REVIEWED_BACKUP_NAME
  includedNamespaces:
    - SOURCE_NAMESPACE
  namespaceMapping:
    SOURCE_NAMESPACE: ISOLATED_NAMESPACE
  excludedResources:
    - ingressroutes.traefik.io
    - certificates.cert-manager.io
  restorePVs: true
```

Inspect `kubectl -n velero get restore,podvolumerestores` and verify restored files/SQLite integrity inside the scratch namespace before cleaning it up.

### 2. In-Place Application Recovery
1. **Pause ArgoCD auto-sync** on the affected Application so ArgoCD does not fight the restore:
   ```bash
   kubectl -n argocd patch app <APP> --type json -p '[{"op":"remove","path":"/spec/syncPolicy/automated"}]'
   ```
2. **Stop writes / clear failed namespace** after confirming a complete backup exists (or backing up any salvageable local directory under `/var/lib/rancher/k3s/storage/` on `yoda`).
3. **Create a `velero.io/v1` `Restore`** targeting `includedNamespaces: [<APP>]` with `restorePVs: true`. Velero's `change-storage-class-config` ConfigMap automatically maps any legacy `ceph-block-data` or `local-path` PVCs to `local-path-retain`.
4. **Verify application health & data** (DB row counts, HTTP 200, DNS resolution, UI checks).
5. **Re-enable ArgoCD auto-sync** (`prune: true`, `selfHeal: true`) and confirm `Synced Healthy`.

### 3. Full Bare-Metal Rebuild (`yoda`)
If `yoda`'s NVMe fails completely:
1. Image a fresh Raspberry Pi OS (Bookworm, ARM64) onto a new NVMe with `BOOT_ORDER=0xf416` + `PCIE_PROBE=1`.
2. Decrypt `ansible/hosts.vault.ini`, `ansible/core-config.vault.yml`, and `ansible/config.vault.yml` from Pro.
3. Run Core `ansible/main.yml` (installs K3s, MetalLB, `local-path-retain`, `rclone-gdrive-homemedia.service`, ArgoCD, internal PKI) and Pro `ansible/main.yml` (deploys Velero pointing at `seadogger-homelab-velero-backups`).
4. Wait for Velero to sync existing GCS backups into `kubectl -n velero get backups`, then restore each stateful namespace (`pihole`, `jellyfin`, `home-assistant`, `mealie`, `resource-monitor`).

![accent-divider](images/accent-divider.svg)
## Verification & Handoff

- Confirm `kubectl get pvc -A` shows all 5 surviving PVCs `Bound` on `local-path-retain` on `yoda`.
- Verify live endpoints (`pihole` DNS, `jellyfin` `/media` + DB, `mealie` recipes, `home-assistant` UI, `portal` `/api/node-sensors` + `/api/memory`).
- Run a post-recovery smoke backup and confirm `Phase=Completed`, `Errors=0`.

![accent-divider](images/accent-divider.svg)
## See Also

- **[[06-Storage-Rook-Ceph]]** — `local-path-retain` NVMe and Google Drive `rclone` storage
- **[[17-Runbooks]]** — Diagnose before recovery and operational runbooks
- **[[27-Deployment-and-Validation]]** — Deployment ownership and CI checks
