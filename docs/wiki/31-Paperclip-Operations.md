![wiki-banner.svg](images/wiki-banner.svg)
![accent-divider](images/accent-divider.svg)
# Paperclip Operations & Disaster Recovery

Operational runbook for running, upgrading, backing up, and restoring the self-hosted **Paperclip** agent control plane (`deployments/paperclip` in the Pro repository) on k3s.

![accent-divider](images/accent-divider.svg)
## Access (LAN & WireGuard)

Paperclip runs strictly inside the private cluster network — never enrolled in Paperclip Cloud and never exposed publicly:

- **Internal URL:** `https://<PAPERCLIP_HOST>` (terminated by Traefik with a `cert-manager` leaf certificate signed by `internal-local-issuer`).
- **LAN access:** Resolve `<PAPERCLIP_HOST>` through Pi-hole DNS pointing to the Traefik VIP.
- **Remote access:** Connect via WireGuard VPN using the homelab DNS resolver so `<PAPERCLIP_HOST>` resolves identically to LAN.
- **Health endpoint (in-cluster):** `GET http://127.0.0.1:3100/api/health`.

![accent-divider](images/accent-divider.svg)
## First-Boot Checklist

Follow these steps after a fresh install (or full cold start without restoring a backup):

1. **Claim the first admin account:**
   - Open `https://<PAPERCLIP_HOST>` and register the owner's administrator account while sign-up is temporarily enabled.
2. **Disable public sign-up:**
   - Confirm sign-up is locked in `deployments/paperclip/deployment.yaml` and synced via ArgoCD so no additional users can self-register.
3. **Authenticate agent CLIs inside the pod:**
   - Agent CLIs (Claude Code, Codex) install onto the persistent `/paperclip` volume using a writable npm prefix so upgrades and logins persist across pod restarts.
   - Exec into the pod and sign in each CLI interactively:
     ```bash
     kubectl -n paperclip exec -it deploy/paperclip -c paperclip -- sh
     ```
4. **Authenticate GitHub CLI (`gh`):**
   - Log in with scoped fine-grained GitHub tokens matching your repository write/propose boundaries (`gh auth login` / credential store on the persistent volume).
5. **Wire company configuration sync:**
   - Confirm the `oce-git-sync` sidecar is pulling the private company-configuration repository using the `paperclip-oce-git` Secret, and the nightly `oce-export` CronJob is enabled with `paperclip-oce-export`.
6. **Register agents and verify health:**
   - Register each agent in the Paperclip UI, assign models/instructions, and confirm `GET /api/health` returns `200 OK`.

![accent-divider](images/accent-divider.svg)
## Secret Categories

Keep all credentials strictly separated into three categories:

| Category | Where it lives | Examples | Rotation / Backup |
| --- | --- | --- | --- |
| **Personal credentials** | Persistent `/paperclip` PVC (entered interactively in pod) | Claude Code / Codex OAuth sessions, `gh` fine-grained PATs | Re-authenticate in pod if expired; backed up via Velero Kopia |
| **Infrastructure secrets** | Kubernetes Secrets in `paperclip` namespace (provisioned via Ansible, never in git) | `paperclip` (Postgres & Better Auth secret), `paperclip-oce-git`, `paperclip-oce-export`, `paperclip-local-tls` | Re-apply via Ansible (`ansible/tasks/paperclip_deploy.yml`) |
| **Paperclip secrets store** | Encrypted inside Paperclip's PostgreSQL database | Per-company / per-agent API keys and integration tokens | Rotated in Paperclip UI; backed up with `paperclip-db` |

![accent-divider](images/accent-divider.svg)
## Upgrades

All Paperclip container images are pinned by digest so cluster state only changes on explicit Git commits:

1. **Paperclip server image:** Update the `@sha256:` digest in `deployments/paperclip/deployment.yaml`, open a PR, merge, and let ArgoCD roll out the Deployment.
2. **PostgreSQL image (`paperclip-db`):** Take an on-demand Velero backup before bumping the Postgres digest in `deployments/paperclip/postgres.yaml`. Major Postgres version upgrades require a `pg_dump`/`pg_restore` migration.
3. **Agent CLIs (Claude Code / Codex):** Because the npm global prefix lives on the persistent `/paperclip` PVC, CLIs can be updated in-place without rebuilding the container image.

![accent-divider](images/accent-divider.svg)
## Backups & Restore Procedure

### Verifying Daily Backups

The cluster's Velero `daily-backup` schedule backs up both `paperclip` PVCs (`data-paperclip-db-0` and `paperclip-data`) via Kopia to off-cluster GCS Standard storage:

```bash
# Confirm latest scheduled backup completed with 0 errors
kubectl -n velero get backups --sort-by=.metadata.creationTimestamp | tail -n 5

# Confirm both paperclip PodVolumeBackups completed
kubectl -n velero get podvolumebackups \
  -o custom-columns=NAME:.metadata.name,NS:.spec.pod.namespace,VOL:.spec.volume,PHASE:.status.phase,BYTES:.status.progress.bytesDone \
  | grep <BACKUP_NAME> | grep paperclip
```

### Side-by-Side Scratch Restore Drill (Without Stopping Production)

Because live Paperclip requests substantial memory on a 4-node Pi 5 cluster, a side-by-side scratch restore drill uses a Velero `ResourceModifier` ConfigMap to cap the scratch pods' memory requests.

> **Important:** Apply `ResourceModifier` rules to `groupResource: pods` (not `deployments.apps`). Modifying the `Deployment` template changes the ReplicaSet pod-template hash, which causes the Deployment controller to replace Velero's `restore-wait` pod before Kopia completes the `paperclip-data` volume restore.

1. **Create the `ResourceModifier` ConfigMap and `Restore` CR** (excluding `IngressRoute`, `Certificate`, `CronJob`, and `Job` so the drill never collides with live routing or exports):

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: paperclip-drill-modifier
  namespace: velero
data:
  rules.yaml: |
    version: v1
    resourceModifierRules:
      - conditions:
          groupResource: pods
          namespaces:
            - paperclip
          labelSelector:
            matchLabels:
              app: paperclip
        patches:
          - operation: replace
            path: /spec/containers/0/resources/requests/memory
            value: "256Mi"
          - operation: replace
            path: /spec/containers/0/resources/limits/memory
            value: "1024Mi"
          - operation: replace
            path: /spec/containers/0/resources/requests/cpu
            value: "100m"
      - conditions:
          groupResource: pods
          namespaces:
            - paperclip
          labelSelector:
            matchLabels:
              app: paperclip-db
        patches:
          - operation: replace
            path: /spec/containers/0/resources/requests/memory
            value: "128Mi"
          - operation: replace
            path: /spec/containers/0/resources/limits/memory
            value: "512Mi"
          - operation: replace
            path: /spec/containers/0/resources/requests/cpu
            value: "50m"
---
apiVersion: velero.io/v1
kind: Restore
metadata:
  name: paperclip-drill-<DATE>
  namespace: velero
spec:
  backupName: <BACKUP_NAME>
  includedNamespaces:
    - paperclip
  namespaceMapping:
    paperclip: paperclip-restore-drill
  excludedResources:
    - ingressroutes.traefik.io
    - certificates.cert-manager.io
    - cronjobs.batch
    - jobs.batch
  restorePVs: true
  resourceModifier:
    kind: ConfigMap
    name: paperclip-drill-modifier
```

2. **Watch `PodVolumeRestore` progress and wait for `paperclip-db-0` and `paperclip` to become Ready:**

```bash
kubectl -n velero get podvolumerestores
kubectl -n paperclip-restore-drill get pods -o wide
```

3. **Verify restored database contents and Paperclip `/api/health`:**

```bash
kubectl -n paperclip-restore-drill exec paperclip-db-0 -- sh -c \
  'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT (SELECT count(*) FROM companies) AS companies, (SELECT count(*) FROM agents) AS agents, (SELECT count(*) FROM issues) AS issues;"'

kubectl -n paperclip-restore-drill exec deploy/paperclip -c paperclip -- \
  wget -qO- http://127.0.0.1:3100/api/health
```

4. **Fallback if raw Postgres files are inconsistent:**
   If PostgreSQL fails WAL recovery from a live filesystem snapshot, inspect Paperclip's own hourly SQL dumps on the restored `paperclip-data` volume and replay the newest dump into a freshly initialized `paperclip-db-0` database via `psql`.

5. **Clean up the scratch namespace and drill ConfigMap:**

```bash
kubectl delete ns paperclip-restore-drill --wait=true
kubectl -n velero delete restore paperclip-drill-<DATE> --ignore-not-found
kubectl -n velero delete configmap paperclip-drill-modifier --ignore-not-found
```

### In-Place Disaster Recovery

To recover production `paperclip` after data loss:
1. Pause ArgoCD auto-sync on the `paperclip` Application (`argocd app set paperclip --sync-policy none`).
2. Delete the failed `paperclip` namespace (`kubectl delete ns paperclip --wait=true`).
3. Create a Velero `Restore` CR targeting `includedNamespaces: [paperclip]` from the latest clean `daily-backup-*` (no `namespaceMapping` or `resourceModifier` needed).
4. Verify `paperclip-db-0` and `paperclip` reach `Ready`, confirm `/api/health` and UI data, then re-enable ArgoCD auto-sync (`argocd app set paperclip --sync-policy automated --auto-prune --self-heal`).

![accent-divider](images/accent-divider.svg)
## See Also

- **[[23-Disaster-Recovery-Restore]]** - Cluster-wide Velero disaster recovery procedures
- **[[17-Runbooks]]** - General operational runbooks
- **[[08-Security-and-Certificates]]** - Internal PKI and TLS certificates
