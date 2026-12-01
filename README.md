# SAP HANA High Availability on Linux (Active-Passive Failover Lab)

A two-node, active-passive failover setup for **SAP HANA Express Edition 2.0** running on **openSUSE Leap 15.6**. A heartbeat script detects when the primary node stops responding, the standby node starts SAP HANA and takes over a floating IP, and a small web panel shows the state of both nodes.

Built solo as an integration project for my Computer Engineering degree at UAM Azcapotzalco (2026), in an isolated lab with no internet access.

Note: log messages and the web panel UI are in Spanish, as in the original lab code. The English header comments, this README and the docs were added when preparing the repository.

> **Lab project, not production-ready.** See [Limitations](#limitations-and-future-work) and [Security notes](#security-notes).

## Architecture

```
        Direct Ethernet link - lab network 172.16.24.0/22

 +-------------------------------+            +--------------------------------+
 | Server 2 (primary)            |            | Server 1 (standby)             |
 | Laptop + VMware Workstation   | <--------> | HP ProLiant DL180 G9 + Proxmox |
 | VM: openSUSE Leap 15.6        |   ping     | VM: openSUSE Leap 15.6         |
 | 172.16.24.202 (eth1)          |  every 5 s | 172.16.24.201 (eth0)           |
 | SAP HANA Express (HXE, 90)    |            | SAP HANA Express (HXE, 90)     |
 +-------------------------------+            +--------------------------------+

 Floating IP 172.16.24.210 = secondary address on whichever node is active
```

| | Server 1 (standby) | Server 2 (primary) |
|---|---|---|
| Hardware | HP ProLiant DL180 G9 | Personal laptop |
| Hypervisor | Proxmox VE 9.2 | VMware Workstation Pro |
| VM | 4 vCPU, 16 GB RAM, 100 GB disk | 4 vCPU, 18 GB RAM, 100 GB disk |
| OS | openSUSE Leap 15.6 | openSUSE Leap 15.6 |
| Lab IP | 172.16.24.201 (eth0) | 172.16.24.202 (eth1) |
| SAP HANA | Express 2.0 SPS08, SID `HXE`, instance `90` | same |

Each node runs its **own independent HANA installation**. There is no shared storage and no data replication: "failover" here means *start HANA on the standby node and move the floating IP to it*.

## How it works

1. `heartbeat.sh` pings the peer every 5 seconds. After 3 consecutive failures (~15 s) the peer is considered down.
2. Only the node configured as `secondary` acts: if HANA is not already running locally, it runs `start_hana.sh`.
3. `start_hana.sh` adds the floating IP to the node's interface and starts HANA. `stop_hana.sh` stops HANA and releases the IP.
4. `admin-panel/server.py` serves a status page on port 8080 on each node. It shows ping and HANA state for both nodes (each node queries the other's `/status` endpoint) and can start or stop HANA on either one.
5. systemd units start the heartbeat and the panel at boot and restart them if they crash. A third unit stops HANA cleanly on shutdown.

## Repository layout

```
scripts/        heartbeat.sh, start_hana.sh, stop_hana.sh
systemd/        heartbeat.service, webadmin.service, hana-shutdown.service
admin-panel/    server.py (Python 3 standard library only)
docs/setup.md   step-by-step build notes (network, prerequisites, install, services)
```

Per-node settings (edit the variables at the top of each file):

| File | Variable | Server 1 | Server 2 |
|---|---|---|---|
| `heartbeat.sh` | `PEER_IP` | 172.16.24.202 | 172.16.24.201 |
| `heartbeat.sh` | `LOCAL_ROLE` | `secondary` | `primary` |
| `start_hana.sh`, `stop_hana.sh` | `INTERFACE` | `eth0` | `eth1` |
| `server.py` | `PEER_IP`, `LOCAL_IP`, `LOCAL_NAME`, `PEER_NAME` | as in file | swapped |

See [docs/setup.md](docs/setup.md) for the full procedure.

## Testing the failover

1. With HANA running on both nodes, stop it on Server 1: `su - hxeadm -c "HDB stop"`.
2. On Server 2, simulate a failure by bringing the lab interface down: `ip link set eth1 down`.
3. On Server 1, watch the log: `tail -f /var/log/heartbeat.log`.

Result: three failed pings (5 s apart) trigger the alert, then Server 1 starts HANA and takes the floating IP. Detection takes about **15 seconds**, and HANA needs roughly **60 more seconds** to come up. Recover Server 2 with `ip link set eth1 up`.

## Challenge: finding an OS that SAP HANA Express actually runs on

Choosing the operating system took most of the troubleshooting time. The lab server had no internet access, so missing packages had to be downloaded elsewhere and copied over with SCP.

| Attempt | What happened |
|---|---|
| Rocky Linux 8 | The installer needs glibc 2.32 or newer; Enterprise Linux 8 ships 2.28. |
| AlmaLinux 9 on Proxmox/KVM | Missing packages were copied in offline, but `hdbnsutil` then needed `GLIBCXX_3.4.32` (the system had up to 3.4.29). Forcing the compat library led to a segmentation fault in `hdbnsutil -initTopology`. |
| AlmaLinux 9 on VMware | `hdbnsutil -createSecureStore` aborted with SIGABRT (`Could not find symbol '__cxa_guard_acquire'`) after mixing `compat-sap-c++-13` with the system libraries. `LD_PRELOAD` and `ld.so.conf` workarounds did not help. |
| **openSUSE Leap 15.6** | Required packages (`numactl`, `libatomic1`, `libtool`) were available, and HANA installed on both nodes without errors. |

Lesson learned: check platform compatibility first, and stop stacking workarounds once they start contradicting each other.

## Limitations and future work

- The heartbeat only checks that the peer answers ping. It does not check whether HANA itself is healthy. Next step: probe HANA's SQL port (39013) as well.
- Failover time is detection (~15 s) plus HANA startup (~60 s), too slow for many production cases.
- Only the standby node acts: there is no automatic failback and no protection against split-brain.
- The floating IP is added only by `start_hana.sh`. If HANA is already running on the standby when the primary fails, the heartbeat takes no action and the IP is not moved.
- No data replication or shared storage. A real deployment would use HANA System Replication and a cluster manager such as Pacemaker/Corosync.
- The heartbeat shares the same single network path as the data traffic.
- The web panel has no authentication or TLS.

## Security notes

This is a lab setup on an isolated network: root SSH login is enabled, the firewall is disabled, and the panel is unauthenticated. All credentials in this repository are placeholders. Do not expose any of this to a real network or reuse these settings in production.

## Not included

The SAP HANA Express installer (download it from SAP; it is covered by SAP's license), VM images, and any credentials.
