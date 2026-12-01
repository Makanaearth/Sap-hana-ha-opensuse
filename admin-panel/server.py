#!/usr/bin/env python3
"""Web admin panel for the two-node SAP HANA failover lab (module 5).

Runs on both nodes (port 8080). Each node shows its own state and queries the
peer's /status endpoint. Values below are for Server 1; on Server 2 swap
PEER_IP / LOCAL_IP / LOCAL_NAME / PEER_NAME.

Install to: /usr/local/bin/webadmin/server.py   (chmod +x)
Lab use only: the panel has no authentication.
"""

import http.server
import subprocess
import json
from urllib.parse import parse_qs
from urllib.request import urlopen

PORT = 8080
PEER_IP = '172.16.24.202'      # IP of the peer server
LOCAL_IP = '172.16.24.201'     # IP of this server
LOCAL_NAME = 'Server 1 (secundario)'
PEER_NAME = 'Server 2 (primario)'


def get_hana_status():
    """Verifica si hdbnameserver está corriendo en este servidor."""
    try:
        result = subprocess.run(
            'ps aux | grep hdbnameserver | grep -v grep',
            shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10
        )
        return 'Corriendo' if 'hdbnameserver' in result.stdout.decode() else 'Detenido'
    except:
        return 'Desconocido'


def get_peer_hana_status():
    """Consulta el estado de HANA en el servidor par via HTTP."""
    try:
        response = urlopen(f'http://{PEER_IP}:{PORT}/status', timeout=3)
        data = json.loads(response.read().decode())
        return data.get('hana', 'Desconocido')
    except:
        return 'Desconocido'


def get_peer_status():
    """Verifica conectividad de red con el servidor par via ping."""
    try:
        result = subprocess.run(
            ['ping', '-c', '1', '-W', '2', PEER_IP],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5
        )
        return 'online' if result.returncode == 0 else 'offline'
    except:
        return 'Desconocido'


def run_script(script):
    """Ejecuta un script de arranque o paro de HANA en segundo plano."""
    try:
        subprocess.Popen([script])
        return True
    except:
        return False


def run_peer_action(action):
    """Envía un comando de arranque o paro al servidor par via HTTP POST."""
    try:
        import urllib.request
        data = f'action={action}'.encode()
        req = urllib.request.Request(
            f'http://{PEER_IP}:{PORT}/action',
            data=data,
            method='POST'
        )
        urlopen(req, timeout=5)
        return True
    except:
        return False


HTML = '''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta http-equiv="refresh" content="10">
    <title>SAP HANA Admin</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; background: #f0f0f0; }}
        h1 {{ color: #003366; }}
        .card {{ background: white; padding: 20px; margin: 10px 0; border-radius: 8px; box-shadow: 2px 2px 5px #ccc; }}
        .status-ok {{ color: green; font-weight: bold; }}
        .status-err {{ color: red; font-weight: bold; }}
        button {{ padding: 10px 20px; margin: 5px; border: none; border-radius: 5px; cursor: pointer; font-size: 14px; }}
        .btn-start {{ background: #28a745; color: white; }}
        .btn-stop {{ background: #dc3545; color: white; }}
        table {{ width: 100%; border-collapse: collapse; }}
        td, th {{ padding: 10px; border: 1px solid #ddd; text-align: left; }}
        th {{ background: #003366; color: white; }}
    </style>
</head>
<body>
    <h1>SAP HANA - Panel de Administracion</h1>
    <div class="card">
        <h2>Estado del Sistema</h2>
        <table>
            <tr><th>Servidor</th><th>IP</th><th>Estado Red</th><th>HANA</th></tr>
            <tr>
                <td><b>{local_name}</b></td>
                <td>{local_ip}</td>
                <td class="status-ok">online</td>
                <td class="{hana_local_class}">{hana_local}</td>
            </tr>
            <tr>
                <td><b>{peer_name}</b></td>
                <td>{peer_ip}</td>
                <td class="{peer_net_class}">{peer_net}</td>
                <td class="{hana_peer_class}">{hana_peer}</td>
            </tr>
        </table>
    </div>
    <div class="card">
        <h2>Control de SAP HANA - {local_name}</h2>
        <form method="POST" action="/action">
            <button class="btn-start" name="action" value="start">▶ Arrancar HANA</button>
            <button class="btn-stop" name="action" value="stop">■ Detener HANA</button>
        </form>
    </div>
    <div class="card">
        <h2>Control de SAP HANA - {peer_name}</h2>
        <form method="POST" action="/peer_action">
            <button class="btn-start" name="action" value="start">▶ Arrancar HANA</button>
            <button class="btn-stop" name="action" value="stop">■ Detener HANA</button>
        </form>
    </div>
    {message}
    <div class="card">
        <small>Pagina actualizada automaticamente cada 10 segundos</small>
    </div>
</body>
</html>'''


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def send_html(self, message=''):
        hana_local = get_hana_status()
        hana_peer = get_peer_hana_status()
        peer_net = get_peer_status()
        hana_local_class = 'status-ok' if hana_local == 'Corriendo' else 'status-err'
        hana_peer_class = 'status-ok' if hana_peer == 'Corriendo' else 'status-err'
        peer_net_class = 'status-ok' if peer_net == 'online' else 'status-err'
        html = HTML.format(
            local_name=LOCAL_NAME,
            local_ip=LOCAL_IP,
            peer_name=PEER_NAME,
            peer_ip=PEER_IP,
            hana_local=hana_local,
            hana_local_class=hana_local_class,
            hana_peer=hana_peer,
            hana_peer_class=hana_peer_class,
            peer_net=peer_net,
            peer_net_class=peer_net_class,
            message=f'<div class="card"><p style="color:blue">{message}</p></div>' if message else ''
        )
        self.send_response(200)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(html.encode())

    def do_GET(self):
        if self.path == '/status':
            status = {'hana': get_hana_status()}
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(status).encode())
        else:
            self.send_html()

    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(length).decode()
        params = parse_qs(body)
        action = params.get('action', [''])[0]
        message = ''
        if self.path == '/action':
            if action == 'start':
                run_script('/usr/local/bin/start_hana.sh')
                message = 'Comando de arranque enviado a este servidor...'
            elif action == 'stop':
                run_script('/usr/local/bin/stop_hana.sh')
                message = 'Comando de paro enviado a este servidor...'
        elif self.path == '/peer_action':
            if action == 'start':
                run_peer_action('start')
                message = f'Comando de arranque enviado a {PEER_NAME}...'
            elif action == 'stop':
                run_peer_action('stop')
                message = f'Comando de paro enviado a {PEER_NAME}...'
        self.send_html(message)


if __name__ == '__main__':
    server = http.server.HTTPServer(('0.0.0.0', PORT), Handler)
    print(f'Servidor web iniciado en puerto {PORT}')
    server.serve_forever()
