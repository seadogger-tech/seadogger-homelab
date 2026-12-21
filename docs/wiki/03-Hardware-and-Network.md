![wiki-banner.svg](images/wiki-banner.svg)
![accent-divider.svg](images/accent-divider.svg)
# Hardware & Network

This page captures the current single-node hardware and network plan that the Ansible playbooks assume.

> **Topology update (December 2026):** The cluster was consolidated from 4 Raspberry Pi 5 nodes (`yoda`, `anakin`, `obiwan`, `rey`) down to a **single Raspberry Pi 5 (`yoda`)** after retiring Rook-Ceph, Nextcloud, and Paperclip. All surviving workloads fit comfortably on `yoda` with ~2.8 GiB available RAM and ~400 GiB free NVMe.

![accent-divider.svg](images/accent-divider.svg)
## Network Plan (what Ansible expects)
- Single cluster node uses a `.local` hostname and static DHCP reservation:
  - Control plane & workload host: `yoda.local` (`192.168.1.95`)
- Application hosts use `*.seadogger-homelab` and resolve to the Traefik VIP (`192.168.1.241`) via Pi-hole DNS overrides.
- Configure your subnet once in `ansible/config.yml`:
  - `ipv4_subnet_prefix`, `ipv4_gateway`, `dns4_servers`
- MetalLB pool and VIPs: see [[07-Networking-and-Ingress]] (`192.168.1.241` Traefik, `192.168.1.250` Pi-hole).
- Pi-hole host overrides: defined declaratively in `core/deployments/pihole/pihole-values.yaml` (`dnsmasq.customDnsEntries`).

![accent-divider.svg](images/accent-divider.svg)
## Hardware Summary
- **1× Raspberry Pi 5 (8 GB RAM)** — host `yoda`
- **PoE+ switch + Pi 5 PoE/NVMe HAT** — single-cable power and Gigabit Ethernet
- **500 GB NVMe SSD** — OS, K3s, `local-path-retain` PVCs (~10 GiB used), and 100 GiB `rclone` VFS cache
- **Hard-wired Gigabit Ethernet** (Wi-Fi disabled for K3s stability)

![accent-divider.svg](images/accent-divider.svg)
## Node Configuration
- **K3s:** `v1.33.4+k3s1`
- **OS:** Debian GNU/Linux 12 (bookworm, ARM64)
- **Kernel:** `6.12.x+rpt-rpi-2712`

![accent-divider.svg](images/accent-divider.svg)
## Bill of Materials (BoM) — Single-Node `yoda`

| Item | Quantity | Est. Cost |
|------|----------|-----------|
| [Raspberry Pi 5 8GB](https://www.digikey.com/en/products/detail/raspberry-pi/SC1112/21658257) | 1 | $80 |
| Raspberry Pi 5 PoE+ HAT with PCIe M.2 NVMe | 1 | $37 |
| Crucial P3 500GB M.2 NVMe SSD | 1 | $38 |
| Active Cooler / Case | 1 | $10 |
| **Total (excludes PoE switch)** | **—** | **~$165** |

> Physical reference
> ![Single-Node-Mounted-2.jpeg](images/Single-Node-Mounted-2.jpeg)
> ![SSD-Compatibility.png](images/SSD-Compatibility.png)

![accent-divider.svg](images/accent-divider.svg)
## Next
- Bootstrap and cold-start flow: [[04-Bootstrap-and-Cold-Start]]
- Storage architecture: [[06-Storage-Rook-Ceph]]
- VIPs and ingress hostnames: [[07-Networking-and-Ingress]]
