![wiki-banner.svg](images/wiki-banner.svg)
![accent-divider.svg](images/accent-divider.svg)
# Pro Add-Ons & Private Layer

This page explains how the private **Seadogger Homelab Pro** repository (`seadogger-homelab-pro`, consuming this public Core repo as a `core/` Git submodule) layers operational dashboards, off-cluster backups, and private services on top of Core.

![accent-divider](images/accent-divider.svg)
## What Pro Adds (Active on Single-Node `yoda`)
- **Portal (`https://portal.seadogger-homelab`):** Static Caddy dashboard linking all homelab services, paired with:
  - **`node-sensors-reader` sidecar** (`/api/node-sensors`): Live `yoda` Raspberry Pi 5 SoC temperature, fan RPM, and firmware throttle flags.
  - **Memory & OOM panel** (`/api/memory`, `/api/oom`): Live `yoda` memory breakdown, per-container working set vs. limits, and 24 h / 7 d OOM incident counts proxied from `resource-monitor`.
- **Velero + Velero UI (`https://velero.seadogger-homelab`):** Daily Kopia filesystem backups of all surviving `local-path-retain` PVCs to Google Cloud Storage Standard (`seadogger-homelab-velero-backups`).
- **Cluster Resource Monitor (`resource-monitor`):** Watches Pods and Events, journals memory/OOM history on a `1Gi` `local-path-retain` PVC, runs daily sizing evaluations against `exceptions.yaml`, and serves Portal's `/api/memory` & `/api/oom` endpoints. See **[[30-Cluster-Resource-Monitor]]**.
- **Node Sensors (`node-sensors`):** DaemonSet on `yoda` exporting Pi 5 thermal, fan tachometer, hardware throttle, and host housekeeping metrics.
- **Cluster Defaults (`cluster-defaults`):** Namespace `LimitRange` defaults managed by ArgoCD.
- **FPA Relay Egress (`fpa-relay-egress`):** Stateless residential egress relay over Cloudflare Tunnel.
- **Encrypted Vaults:** Private `config.yml`, `core/ansible/config.yml`, and `hosts.ini` backed up encrypted in Git via `ansible-vault` (`ansible/vault-pass-keychain.sh`).

*(Note: Keycloak / oauth2-proxy SSO was never enabled in production, and earlier Pro experiments — Paperclip, Google Workspace MCP, Ember Trail, Company Memory, Operations MCP — have been retired.)*

![accent-divider](images/accent-divider.svg)
## Deployment Model (Ansible + ArgoCD)
- **Core** (`core/ansible/main.yml`) provisions `yoda`, K3s, MetalLB, `local-path-retain`, `rclone`, ArgoCD, internal PKI, and Core ArgoCD Applications.
- **Pro** (`ansible/main.yml`) provisions Pro Secrets, Portal PKI, host housekeeping timers, and Pro ArgoCD Applications (`portal`, `velero`, `velero-ui`, `node-sensors`, `resource-monitor`, `cluster-defaults`, `fpa-relay-egress`).
- ArgoCD reconciles all Core and Pro workloads automatically from Git (`selfHeal: true`).

![accent-divider](images/accent-divider.svg)
## See Also
- **[[02-Architecture]]** — Full single-node architecture diagram
- **[[23-Disaster-Recovery-Restore]]** — Velero GCS backup and restore procedures
- **[[30-Cluster-Resource-Monitor]]** — Resource monitor design and daily sizing evaluator
