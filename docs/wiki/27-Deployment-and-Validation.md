![wiki-banner.svg](images/wiki-banner.svg)
![accent-divider.svg](images/accent-divider.svg)
# Deployment and Validation

## Find the Owning Deployment

Core is the public repository (`seadogger-tech/seadogger-homelab`). In the private Pro checkout (`seadogger-tech/seadogger-homelab-pro`) it is mounted as the `core/` Git submodule; Pro-only applications live outside `core/`. Always inspect the owning Ansible task and ArgoCD source before modifying deployment manifests.

| Concern | Core location | Pro location |
| --- | --- | --- |
| Entry point and ordering | `ansible/main.yml` | Pro `ansible/main.yml` |
| Public switch/credential template | `ansible/example.config.yml` | Pro `ansible/example.config.yml` |
| Private configuration/inventory | `ansible/config.yml`, `ansible/hosts.ini` | Pro `ansible/config.yml`, `ansible/hosts.ini` (backed up in `*.vault.*`) |
| Shared application tasks | `ansible/tasks/` | Pro `ansible/tasks/` |
| GitOps source | `deployments/<app>/` | Pro `deployments/<app>/` |

Read the actual `enable_*` expressions and `when` conditions for an application before running Ansible. Publishing a commit to `master` (Core) or `main` (Pro) triggers live reconciliation for ArgoCD Applications tracking that repository (`selfHeal: true`).

Ansible is the operator entry point for host provisioning (`yoda`), K3s bootstrap, `rclone` Google Drive mount, protected Secrets, internal PKI, and ArgoCD Application registration. ArgoCD reconciles Helm charts and Kustomize overlays continuously from Git.

## Active Workloads & Ownership

- **Core (ArgoCD + Ansible):** `pihole`, `jellyfin` (+ `xmltv-proxy` & host `rclone-gdrive-homemedia.service`), `home-assistant`, `mealie`, `local-storage` (`local-path-retain`), `cert-manager`, `argocd`, `metallb`, `traefik`.
- **Pro (ArgoCD + Ansible):** `portal` (with `node-sensors-reader` & memory panel), `velero` + `velero-ui` (GCS Kopia backups), `resource-monitor`, `node-sensors`, `cluster-defaults`, `fpa-relay-egress`.

All workloads run on single-node **`yoda`** (Raspberry Pi 5, 8 GB RAM, 500 GB NVMe).

## Local & CI Validation

### Core Repository Workflows (`.github/workflows/`)
- **`apply-flag-checks.yml`**: Validates Ansible stage switches, playbook syntax, and B3 Core memory sizing contracts (`ansible/tests/test_b3_core_apps_sizing.py`).
- **`jellyfin-checks.yml`**: Validates Jellyfin Helm values, Google Drive read-only `rclone` mount contract, and `yoda` node pinning (`deployments/jellyfin/tests/test_jellyfin_gdrive_contract.py`).
- **`local-storage-checks.yml`**: Validates `local-path-retain` StorageClass contract, `yoda` pinning across stateful Core apps, and zero Rook-Ceph remnants (`deployments/local-storage/tests/test_local_path_storage_contract.py`).
- **`publish-wiki.yml`**: Runs `useful_scripts/wiki/preflight.py` on PRs and syncs reviewed `docs/wiki/` changes to the GitHub Wiki on merge to `master`.

### Pro Repository Workflows (`.github/workflows/deployment-checks.yml`)
- Renders every Kustomize app (`node-sensors`, `portal`, `resource-monitor`, `fpa-relay-egress`) and compares `portal` and `node-sensors` against committed golden manifests (`deployments/tests/test_enabled_renders.py`).
- Runs unit tests for `node-sensors`, `node-sensors-reader`, Portal wiring & memory panel, `resource-monitor`, `fpa-relay-egress`, Velero GCS contract, `local-path-retain` pinning, B3 sizing, config drift (`test_config_drift.py`), shellcheck, and `ansible-playbook --syntax-check`.

### Running Local Checks

```bash
# Core playbook syntax & local storage / Jellyfin / sizing tests
ansible-playbook --syntax-check -i localhost, core/ansible/main.yml
python3 -m unittest discover -s core/deployments/local-storage/tests -v
python3 -m unittest discover -s core/deployments/jellyfin/tests -v
python3 -m unittest discover -s core/ansible/tests -v

# Core wiki preflight (compares docs/wiki against live GitHub Wiki)
python3 -B core/useful_scripts/wiki/preflight.py
```

## Cross-Repo Sizing Coupling

Any Core app memory `limit/request` ratio change above `1.5x` also requires updating Pro's `deployments/resource-monitor/exceptions.yaml` and verifying `deployments/tests/test_b3_core_peaks.py`.
