![wiki-banner.svg](images/wiki-banner.svg)
![accent-divider.svg](images/accent-divider.svg)
# Networking & Ingress

---
> **🌙 Diagram Viewing Recommendation**
>
> The interactive Mermaid diagrams below are **optimized for GitHub Dark Mode**.
---

![accent-divider.svg](images/accent-divider.svg)
## MetalLB Address Pool
> Update to match your subnet in `ansible/config.yml` and `core/deployments/metallb/`.
- `192.168.1.241 - 192.168.1.254`

![accent-divider.svg](images/accent-divider.svg)
## Networking
The single-node cluster (`yoda` at `192.168.1.95`) uses a static DHCP reservation and a dedicated MetalLB L2 address pool. Application UIs are exposed via Traefik IngressRoutes with internal PKI TLS certificates from `cert-manager` (`internal-local-issuer`).

`home-assistant` (`8123`) and `jellyfin` (`8096`) also run with `hostNetwork: true` on `yoda` (`192.168.1.95`) for LAN mDNS/DLNA/device discovery without any port conflict with Traefik or Pi-hole.

![accent-divider.svg](images/accent-divider.svg)
### VIP L2 Advertisements (MetalLB)
| VIP | Purpose |
|-----|---------|
| `192.168.1.241` | Traefik (HTTPS/HTTP ingress) |
| `192.168.1.250` | Pi-hole DNS (TCP + UDP port 53, shared IP) |

![accent-divider.svg](images/accent-divider.svg)
### Active Ingress Hosts (Traefik `192.168.1.241`) via Pi-hole DNS
Defined in `core/deployments/pihole/pihole-values.yaml` (`dnsmasq.customDnsEntries`):
- `portal.seadogger-homelab` (Pro)
- `jellyfin.seadogger-homelab` (HTTPS for browsers; direct HTTP `jellyfin-http` enabled for Apple TV Swiftfin)
- `pihole.seadogger-homelab`
- `home-assistant.seadogger-homelab`
- `mealie.seadogger-homelab`
- `argocd.seadogger-homelab`
- `traefik.seadogger-homelab`
- `velero.seadogger-homelab` (Pro)

Direct LAN device aliases in Pi-hole:
- `octoprint.seadogger-homelab` (`192.168.1.77`)
- `hdhomerun.seadogger-homelab` (`192.168.1.70`)
- `stellarmate.seadogger-homelab` (`192.168.1.206`)
- `gateway.seadogger-homelab` (`192.168.1.1`)

![accent-divider.svg](images/accent-divider.svg)
### Level 3: Network & Security

Shows traffic flow and TLS encryption paths.

```mermaid
graph TB
    LAN([👤 LAN User])
    VPN([👤 VPN User])

    subgraph UDM["🛡️ Ubiquiti Dream Machine SE"]
        WG[WireGuard<br/>VPN Server]
    end

    subgraph MetalLB["⚖️ MetalLB (yoda)"]
        Speaker[Speaker<br/>DaemonSet]
        Controller[Controller<br/>IP Assignment]
        IPPool[IP Pool<br/>192.168.1.241-254]
    end

    subgraph Traefik["🔀 Traefik Ingress"]
        EntryPoint[EntryPoints<br/>:80 :443]
        Router[IngressRoutes<br/>Routing Rules]
        TLSStore[TLS Store<br/>Certificates]
        Redirect[HTTP :80<br/>HTTPS Redirect<br/>or Direct HTTP for Jellyfin]
    end

    subgraph CertManager["🔐 cert-manager"]
        CMController[Controller<br/>Issue Certs]
        Issuer[ClusterIssuer<br/>internal-local-issuer]
        RootCA[Root CA<br/>Self-Signed]
        IntermediateCA[Intermediate CA<br/>Signs App Certs]
    end

    subgraph Apps["📦 Applications (yoda)"]
        Services[Portal · Jellyfin · Pi-hole<br/>Home Assistant · Mealie · ArgoCD · Velero]
    end

    LAN -->|HTTPS:443| EntryPoint
    LAN -->|HTTP:80| Redirect
    Redirect -->|308 HTTPS:443| LAN
    VPN -->|WireGuard Tunnel| WG
    WG -->|HTTPS:443| EntryPoint

    Controller --> IPPool
    Speaker --> EntryPoint

    EntryPoint --> Router
    Router --> TLSStore
    Router --> Services

    CMController --> Issuer
    Issuer --> IntermediateCA
    IntermediateCA --> RootCA
    CMController --> TLSStore

    style UDM fill:#1e3a5f,stroke:#4a90e2,stroke-width:3px
    style MetalLB fill:#1e3a5f,stroke:#4a90e2,stroke-width:3px
    style Traefik fill:#1e3a5f,stroke:#4a90e2,stroke-width:3px
    style CertManager fill:#2d5016,stroke:#5a9216,stroke-width:3px
    style Apps fill:#2d5016,stroke:#5a9216,stroke-width:3px
    style Redirect fill:#7b1fa2,stroke:#ce93d8,stroke-width:2px
```

**Security & TLS Notes:**
- **External Access:** WireGuard VPN terminates on the gateway; homelab web UIs are never exposed directly to the public internet.
- **Internal PKI (`server auth` EKU + `commonName`):** Every application `Certificate` requests `usages: [digital signature, key encipherment, server auth]` signed by `internal-local-issuer`.
- **HTTP to HTTPS:** Applications provide a `web` IngressRoute redirecting HTTP → HTTPS (`308`) alongside their `websecure` TLS IngressRoute. Jellyfin intentionally serves direct HTTP on `jellyfin-http` for Apple TV Swiftfin while keeping `jellyfin-https` active for browsers.

![accent-divider.svg](images/accent-divider.svg)
## See Also

- **[[03-Hardware-and-Network]]** — Hardware and IP addressing
- **[[08-Security-and-Certificates]]** — Internal PKI and TLS certificates
- **[[02-Architecture]]** — System architecture overview
