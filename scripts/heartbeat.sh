#!/bin/bash
# Heartbeat monitor (module 2): pings the peer node and, on the secondary node,
# starts SAP HANA when the peer stops responding.
#
# Install to: /usr/local/bin/heartbeat.sh   (chmod +x)
# Values below are for Server 1 (standby). On Server 2 use:
#   PEER_IP="172.16.24.201"   LOCAL_ROLE="primary"

PEER_IP="172.16.24.202"     # IP of the other node (changes per server)
LOCAL_ROLE="secondary"      # "primary" on Server 2, "secondary" on Server 1
INTERVAL=5                  # seconds between pings
MAX_FAILURES=3              # consecutive failures before acting
FAILURES=0
LOG="/var/log/heartbeat.log"

log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" >> $LOG
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1"
}

hana_running() {
    su - hxeadm -c "HDB info" 2>/dev/null | grep -q hdbnameserver
}

log "Heartbeat iniciado. Rol: $LOCAL_ROLE. Monitoreando $PEER_IP"

while true; do
    if ping -c 1 -W 2 $PEER_IP > /dev/null 2>&1; then
        FAILURES=0
        log "Peer $PEER_IP OK"
    else
        FAILURES=$((FAILURES + 1))
        log "Peer $PEER_IP no responde. Fallo $FAILURES/$MAX_FAILURES"
        if [ $FAILURES -ge $MAX_FAILURES ]; then
            log "ALERTA: Peer caido. Verificando HANA local..."
            if [ "$LOCAL_ROLE" == "secondary" ]; then
                if hana_running; then
                    log "HANA ya esta corriendo localmente, no se requiere accion"
                else
                    log "Arrancando SAP HANA..."
                    /usr/local/bin/start_hana.sh
                fi
            fi
            FAILURES=0
        fi
    fi
    sleep $INTERVAL
done
