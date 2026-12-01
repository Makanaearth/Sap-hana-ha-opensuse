#!/bin/bash
# Failover stop (module 3): stops SAP HANA and releases the floating IP on this node,
# so the other node can take it. Called from the web panel and at shutdown
# (see systemd/hana-shutdown.service).
#
# Install to: /usr/local/bin/stop_hana.sh   (chmod +x)
# INTERFACE: eth0 on Server 1, eth1 on Server 2.

FLOATING_IP="172.16.24.210"
INTERFACE="eth0"            # eth1 on Server 2
LOG="/var/log/hana_control.log"

log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" >> $LOG
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1"
}

log "Iniciando paro de SAP HANA..."

# Detener HANA
log "Deteniendo SAP HANA..."
su - hxeadm -c "HDB stop"
if [ $? -eq 0 ]; then
    log "SAP HANA detenido correctamente"
else
    log "ERROR: Fallo al detener SAP HANA"
fi

# Liberar IP flotante
log "Liberando IP flotante $FLOATING_IP de $INTERFACE..."
ip addr del $FLOATING_IP/22 dev $INTERFACE
if [ $? -eq 0 ]; then
    log "IP flotante liberada correctamente"
else
    log "ADVERTENCIA: No se pudo liberar IP flotante (puede no estar asignada)"
fi

log "Paro completado"
