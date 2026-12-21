![wiki-banner.svg](images/wiki-banner.svg)
![accent-divider.svg](images/accent-divider.svg)
# Applications
User-facing applications deployed via ArgoCD on single-node K3s (`yoda`) backed by `local-path-retain`.

![accent-divider](images/accent-divider.svg)
## Pi-hole: **Website:** [https://pi-hole.net](https://pi-hole.net)
- Network-wide DNS sinkhole for ads and tracking (`192.168.1.250` MetalLB VIP) with multi-provider DoH via a `cloudflared` sidecar (`1.1.1.1`, `9.9.9.9`, `8.8.8.8`).
- Pinned to `yoda` with a `10Gi` `local-path-retain` PVC (`gravity.db`, `pihole.toml`).
- All `*.seadogger-homelab` hostnames are static `dnsmasq` records defined in `core/deployments/pihole/pihole-values.yaml` (`dnsmasq.customDnsEntries`) — add new hostnames there so they survive redeploys.
- **Allowlist and adlists in `pihole-values.yaml` are imported only on a fresh install** (empty `gravity.db` on the PVC). Apply live changes in both places: edit the values file, then run `kubectl -n pihole exec deploy/pihole -c pihole -- pihole allow <domain> --comment "<why>"`.
![PiHole](images/PiHole-Dashboard.png)

![accent-divider](images/accent-divider.svg)
## Home Assistant: **Website:** [https://www.home-assistant.io](https://www.home-assistant.io)
- Smart-home hub deployed via [pajikos/home-assistant-helm-chart](https://github.com/pajikos/home-assistant-helm-chart) (`deployments/home-assistant` + `ansible/tasks/ha_deploy.yml`) with an explicitly pinned chart version.
- **Container mode, no Supervisor:** Core + HACS only. Any add-on runs as its own Kubernetes pod.
- **Pinned to `yoda` with `hostNetwork: true` (`192.168.1.95:8123`):** Enables local mDNS / LAN device discovery alongside Traefik HTTPS at `https://home-assistant.seadogger-homelab`.
- **Reverse-proxy trust:** `ingress.external: true` + `configuration.enabled: true` generates `http.use_x_forwarded_for` / `trusted_proxies` for Traefik.
- **`configuration.yaml` is only generated if missing** — after changing `configuration.templateConfig`, remove `/config/configuration.yaml` and restart the pod to regenerate.
- **HACS install:** `wget -O - https://get.hacs.xyz | bash -` inside the pod, then restart.
- **Dashboard editing via code:** See **[[17-Runbooks]]** for `deployments/home-assistant/ha_dashboard_edit.py` (edits Lovelace dashboards through HA's WebSocket API).
- **RTSP cameras:** Two Amcrest IP2M-844E cameras (front door, pool) wired via the core **ONVIF** integration.
- **Storage:** `10Gi` `local-path-retain` StatefulSet PVC on `yoda` (single writer for HA's SQLite recorder DB).

![accent-divider](images/accent-divider.svg)
## Mealie: **Website:** [https://mealie.io](https://mealie.io)
- Self-hosted recipe manager and meal planner ([mealie-recipes/mealie](https://github.com/mealie-recipes/mealie)).
- Self-contained Kustomize manifests (`deployments/mealie` + `ansible/tasks/mealie_deploy.yml`).
- SQLite backend on a `10Gi` `local-path-retain` PVC pinned to `yoda`, `Recreate` deploy strategy (single writer).
- Stock upstream image `ghcr.io/mealie-recipes/mealie:v3.30.0`, pinned by multi-architecture digest in `deployments/mealie/deployment.yaml`.

### Home Assistant Integration
- HA's built-in `mealie` integration connects directly to Mealie's in-cluster Service DNS: `http://mealie.mealie.svc.cluster.local:9000` (pods resolve through CoreDNS, not Pi-hole).
- Exposes `calendar.mealie_<type>` entities (breakfast/lunch/dinner/side/snack/drink/dessert) and stat sensors (`sensor.mealie_recipes`) displayed on the family dashboard.

### AI Features (Recipe Import, Ingredient Parsing)
Mealie's AI provider is configured per group under **Group Settings → AI Providers** (`/api/groups/ai-providers/*`). Custom prompt overrides live in `deployments/mealie/prompts/recipes/` (mounted via Kustomize `configMapGenerator` at `/app/custom-prompts/recipes/` with `OPENAI_CUSTOM_PROMPT_DIR=/app/custom-prompts`). Core Mealie (recipes, meal plans, URL scraping, and Home Assistant integration) works with or without an AI provider.

![accent-divider](images/accent-divider.svg)
## Jellyfin & HDHomeRun Live TV: **Website:** [https://jellyfin.org](https://jellyfin.org)
- Self-hosted media server (`deployments/jellyfin`, pinned to `yoda` with `hostNetwork: true` on port `8096`).
- **Config storage:** `15Gi` `local-path-retain` PVC on `yoda` (`/config`, including `jellyfin.db`).
- **Media storage:** Read-only Google Drive `HomeMedia` mounted on `yoda` via `rclone-gdrive-homemedia.service` at `/mnt/gdrive-homemedia` and bound into Jellyfin at `/media` (`readOnly: true`, `HostToContainer`).
- **Access:** `https://jellyfin.seadogger-homelab` for web browsers, and `http://jellyfin.seadogger-homelab` (`jellyfin-http` IngressRoute) for Apple TV Swiftfin.
- **Live TV & Guide:** Integrates with HDHomeRun (`http://hdhomerun.seadogger-homelab`) and the in-cluster `xmltv-proxy` deployment. See **[[20-HDHomeRun-Guide]]** for full setup details.
![JellyFin](images/jellyfin-dashboard.png)

![accent-divider](images/accent-divider.svg)
## Retired Applications
The following apps previously ran on the multi-node cluster and have been retired:
- **Nextcloud** (bulk files moved to Google Drive; Jellyfin streams directly via read-only `rclone`)
- **N8N** & **Ember Trail** & **Company Memory** & **Operations MCP**
- **Paperclip** & **Google Workspace MCP** (final archive stored in GCS before single-node consolidation)

![accent-divider](images/accent-divider.svg)
## See Also

- **[[20-HDHomeRun-Guide]]** — Jellyfin live TV, XMLTV guide & Apple TV client setup
- **[[06-Storage-Rook-Ceph]]** — `local-path-retain` NVMe and Google Drive `rclone` storage
- **[[08-Security-and-Certificates]]** — Application TLS certificates
- **[[16-Pro-Overlays-and-SSO]]** — Pro add-on applications (Portal, Velero, Resource Monitor, Node Sensors)
- **[[17-Runbooks]]** — Operational runbooks
