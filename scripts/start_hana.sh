#!/bin/bash
# Failover start (module 3): assigns the floating IP to this node and starts SAP HANA.
# Called by heartbeat.sh on failure, or from the web panel.
#
# Install to: /usr/local/bin/start_hana.sh   (chmod +x)
# INTERFACE: eth0 on Server 1, eth1 on Server 2 (second NIC on the lab network).

FLOATING_IP="172.16.24.210"
INTERFACE="eth0"            # eth1 on Server 2
LOG="/var/log/hana_control.log"

log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" >> $LOG
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1"
}

log "Iniciando arranque de SAP HANA..."

# Asignar IP flotante
log "Asignando IP flotante $FLOATING_IP a $INTERFACE..."
ip addr add $FLOATING_IP/22 dev $INTERFACE
if [ $? -eq 0 ]; then
    log "IP flotante asignada correctamente"
else
    log "ADVERTENCIA: No se pudo asignar IP flotante (puede ya estar asignada)"
fi

# Arrancar HANA
log "Arrancando SAP HANA..."
su - hxeadm -c "HDB start"
if [ $? -eq 0 ]; then
    log "SAP HANA arrancado correctamente"
else
    log "ERROR: Fallo al arrancar SAP HANA"
    exit 1
fi

log "Arranque completado exitosamente"
