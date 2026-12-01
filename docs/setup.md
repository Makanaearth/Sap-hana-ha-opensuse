# Setup notes

Build notes for the two-node lab. Replace `YOUR_PASSWORD` with your own values; do not reuse lab credentials anywhere real.

Layout: **Server 1** = standby (Proxmox VM, `172.16.24.201`, `eth0`). **Server 2** = primary (VMware VM, `172.16.24.202` on `eth1`, plus a NAT interface `192.168.224.150` on `eth0`). The two machines are linked by a direct Ethernet cable on the lab network `172.16.24.0/22`.

## 1. Virtual machines

- Server 1: Proxmox VE on the ProLiant, VM with 4 cores, 16 GB RAM, 100 GB disk, bridged to the lab network.
- Server 2: VMware Workstation Pro on the laptop, VM with 4 cores, 18 GB RAM, 100 GB disk. Adapter 1 = NAT, adapter 2 = bridged to the laptop's Ethernet port (this second adapter is required so both nodes share the lab network).
- Install openSUSE Leap 15.6 in server mode (no GUI) on both. Notable installer choices for this lab: NetworkManager, SSH enabled, firewall disabled (lab only).

## 2. Network (nmcli)

Server 1:

```bash
nmcli con mod "Wired connection 1" ipv4.addresses 172.16.24.201/22
nmcli con mod "Wired connection 1" ipv4.gateway 172.16.24.1
nmcli con mod "Wired connection 1" ipv4.dns 8.8.8.8,8.8.4.4
nmcli con mod "Wired connection 1" ipv4.method manual
nmcli con up "Wired connection 1"
```

Server 2 (NAT interface, then the lab interface):

```bash
nmcli con mod "Wired connection 1" ipv4.addresses 192.168.224.150/24
nmcli con mod "Wired connection 1" ipv4.gateway 192.168.224.2
nmcli con mod "Wired connection 1" ipv4.dns "8.8.8.8 8.8.4.4"
nmcli con mod "Wired connection 1" ipv4.method manual
nmcli con up "Wired connection 1"

nmcli con mod "Wired connection 2" ipv4.addresses 172.16.24.202/22
nmcli con mod "Wired connection 2" ipv4.gateway 172.16.24.1
nmcli con mod "Wired connection 2" ipv4.method manual
nmcli con up "Wired connection 2"
```

## 3. Hostnames

HANA's installer needs the hostname to resolve locally.

```bash
# Server 1
hostnamectl set-hostname sap-server1
echo "172.16.24.201 sap-server1" >> /etc/hosts

# Server 2
hostnamectl set-hostname sap-server2
echo "192.168.224.150 sap-server2" >> /etc/hosts
```

## 4. Prerequisites

With internet access (Server 2):

```bash
zypper install -y numactl libatomic1 libtool
```

Without internet (Server 1): mount the openSUSE ISO as a local repository.

```bash
mkdir -p /mnt/iso
mount /dev/cdrom /mnt/iso
zypper addrepo /mnt/iso openSUSE-ISO
zypper refresh
zypper install -y numactl libatomic1 libtool
```

The DVD does not contain every package. For the missing libraries (`libatomic`, `libtool`, `libltdl`) I copied them from Server 2 through SCP, as a workaround for the offline lab:

```bash
# from WSL on the laptop
scp root@192.168.224.150:/usr/lib64/libatomic* /tmp/
scp /tmp/libatomic* root@172.16.24.201:/usr/lib64/
scp root@192.168.224.150:/usr/lib64/libltdl* /tmp/
scp /tmp/libltdl* root@172.16.24.201:/usr/lib64/
ldconfig
```

## 5. Install SAP HANA Express

Download `hxe.tgz` from SAP (not included in this repo) and copy it to each server:

```bash
# from PowerShell on Windows
scp "C:\Users\YOUR_USER\Desktop\hxe.tgz" root@172.16.24.201:/root/
```

Then on each server:

```bash
cd /root
tar -xzf hxe.tgz
chmod 755 /root
chmod -R 755 /root/HANA_EXPRESS_20
./setup_hxe.sh
```

Installer answers: directory `/root/HANA_EXPRESS_20`, SID `HXE`, instance number `90`, hostname `sap-server1` / `sap-server2`, master password `YOUR_PASSWORD`, components HANA server, AFL and EPM-MDS.

Verify:

```bash
su - hxeadm -c "HDB info"
```

`hdbnameserver`, `hdbcompileserver`, `hdbindexserver`, `hdbwebdispatcher` and `hdbdiserver` should all be running.

## 6. Install the scripts and services (both servers)

```bash
cp scripts/*.sh /usr/local/bin/
chmod +x /usr/local/bin/heartbeat.sh /usr/local/bin/start_hana.sh /usr/local/bin/stop_hana.sh

mkdir -p /usr/local/bin/webadmin
cp admin-panel/server.py /usr/local/bin/webadmin/
chmod +x /usr/local/bin/webadmin/server.py

cp systemd/*.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now heartbeat webadmin hana-shutdown
systemctl status heartbeat
```

Remember to edit the per-node variables first (see the table in the main README): `PEER_IP` and `LOCAL_ROLE` in `heartbeat.sh`, `INTERFACE` in the start and stop scripts, and the four names/IPs at the top of `server.py`.

## 7. Floating IP

Normally `start_hana.sh` and `stop_hana.sh` handle it. To do it by hand:

```bash
ip addr add 172.16.24.210/22 dev eth0     # eth1 on Server 2
ip addr show eth0
ip addr del 172.16.24.210/22 dev eth0
```

## 8. Useful commands

```bash
su - hxeadm -c "HDB info"          # HANA status
tail -f /var/log/heartbeat.log     # heartbeat log
tail -f /var/log/hana_control.log  # start/stop log
ip link set eth1 down              # simulate a failure on Server 2
ip link set eth1 up                # recover
```

Admin panels: `http://172.16.24.201:8080` and `http://172.16.24.202:8080`.
