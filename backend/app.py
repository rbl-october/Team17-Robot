from __future__ import annotations
import json
import hashlib
import logging
import os
from pathlib import Path
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from dotenv import load_dotenv
import paho.mqtt.client as mqtt
from core import RobotService, Store
from integrations import FirebaseHistory, ZaloNotifier

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / '.env')
LOG = logging.getLogger('team17')


def flag(name, default=False):
    return os.getenv(name, str(default)).strip().lower() in ('1', 'true', 'yes')


class Application:
    def __init__(self):
        self.stop = threading.Event()
        self.base = os.getenv('MQTT_BASE_TOPIC', 'team17/robot01-bao-a7f3').strip('/')
        cache_key = hashlib.sha256(self.base.encode()).hexdigest()[:12]
        self.store = Store(ROOT / f'robot-{cache_key}.sqlite3')
        self.service = RobotService(self.store,
            stale_seconds=float(os.getenv('DEVICE_STALE_SECONDS', '15')),
            command_timeout=float(os.getenv('COMMAND_TIMEOUT_SECONDS', '8')),
            zalo_enabled=flag('ZALO_ENABLED'), cooldown=float(os.getenv('ZALO_COOLDOWN_SECONDS', '60')))
        self.base = os.getenv('MQTT_BASE_TOPIC', 'team17/robot01-bao-a7f3').strip('/')
        if not self.base or any(c in self.base for c in '#+'):
            raise ValueError('MQTT_BASE_TOPIC must not contain MQTT wildcards')
        self.cloud = None
        mode = os.getenv('STORAGE_MODE', 'local').lower()
        if mode not in ('local', 'firebase'):
            raise ValueError('STORAGE_MODE phải là local hoặc firebase')
        self.service.storage_mode = mode
        if mode == 'firebase':
            credential_path = Path(os.getenv('FIREBASE_SERVICE_ACCOUNT', 'service-account.json'))
            if not credential_path.is_absolute():
                credential_path = ROOT / credential_path
            self.cloud = FirebaseHistory(os.getenv('FIREBASE_DATABASE_URL', ''), str(credential_path),
                                         os.getenv('FIREBASE_ROOT', self.base))
        self.notifier = None
        if self.service.zalo_enabled:
            self.notifier = ZaloNotifier(os.getenv('ZALO_BOT_TOKEN', ''), os.getenv('ZALO_CHAT_ID', ''))
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                  client_id='team17-backend-'+os.urandom(4).hex(), protocol=mqtt.MQTTv311)
        self.client.reconnect_delay_set(min_delay=1, max_delay=15)
        username = os.getenv('MQTT_USERNAME', '')
        if username:
            self.client.username_pw_set(username, os.getenv('MQTT_PASSWORD', ''))
        if flag('MQTT_TLS'):
            self.client.tls_set()
        self.client.on_connect = self.on_connect
        self.client.on_disconnect = self.on_disconnect
        self.client.on_message = self.on_message
        self.service.publisher = self.publish_command

    def on_connect(self, client, userdata, flags, reason_code, properties):
        self.service.broker_connected = not reason_code.is_failure
        if not reason_code.is_failure:
            client.subscribe([(self.base+'/'+suffix, 1) for suffix in ('telemetry', 'state', 'event', 'availability')])
            LOG.info('MQTT connected; listening on %s', self.base)
        else:
            LOG.error('MQTT connection rejected')

    def on_disconnect(self, client, userdata, flags, reason_code, properties):
        self.service.broker_connected = False
        self.service.device_available = False
        LOG.warning('MQTT disconnected; reconnect scheduled')

    def on_message(self, client, userdata, message):
        try:
            if len(message.payload) > 8192:
                raise ValueError('MQTT payload too large')
            suffix = message.topic.removeprefix(self.base+'/')
            if suffix not in ('telemetry', 'state', 'event', 'availability'):
                return
            raw = message.payload.decode('utf-8')
            data = raw if suffix == 'availability' else json.loads(raw)
            self.service.receive(suffix, data, retained=message.retain)
        except (ValueError, TypeError, UnicodeError, KeyError):
            LOG.warning('Ignored malformed MQTT message')

    def publish_command(self, command):
        if not self.client.is_connected():
            return False
        result = self.client.publish(self.base+'/cmd', json.dumps(command), qos=1, retain=False)
        return result.rc == mqtt.MQTT_ERR_SUCCESS

    def cloud_worker(self):
        retry_after = 0
        while not self.stop.wait(.5):
            if not self.cloud or time.time() < retry_after:
                continue
            try:
                for record in self.store.pending_cloud():
                    self.cloud.save(record)
                    self.store.mark_synced(record['id'])
                    self.service.last_cloud_sync = int(time.time()*1000)
                self.service.cloud_error = None
            except Exception:
                # Cloud libraries can include credential/project URLs in exception text.
                self.service.cloud_error = 'Đồng bộ Firebase thất bại; giữ bản ghi chờ và thử lại sau 10 giây.'
                LOG.warning('Firebase write failed; local outbox retained')
                retry_after = time.time()+10

    def zalo_worker(self):
        while not self.stop.wait(.5):
            if not self.notifier:
                continue
            for alert in self.store.pending_alerts():
                self.store.alert_status(alert['id'], 'sending')
                try:
                    self.notifier.send('[Robot Nhóm 17] '+alert['message'])
                    self.store.alert_status(alert['id'], 'sent')
                    self.service.zalo_error = None
                except Exception:
                    # Do not auto-retry an ambiguous send: it could duplicate a phone message.
                    self.store.alert_status(alert['id'], 'failed_or_unknown', 'Kiểm tra điện thoại và cấu hình Zalo; không tự gửi lại.')
                    self.service.zalo_error = 'Gửi Zalo thất bại hoặc chưa xác định; xem nhật ký cảnh báo.'
                    LOG.warning('Zalo send failed or uncertain; no automatic resend')

    def history(self, limit):
        if self.cloud:
            try:
                return {'source': 'firebase', 'records': self.cloud.history(limit)}
            except Exception:
                # No silent substitution of local history for cloud data.
                raise RuntimeError('Không truy vấn được Firebase. Biểu đồ cloud chưa có dữ liệu xác nhận.') from None
        return {'source': 'local', 'records': self.store.history(limit)}

    def start(self):
        self.client.connect_async(os.getenv('MQTT_HOST', 'broker.hivemq.com'),
                                  int(os.getenv('MQTT_PORT', '1883')), keepalive=30)
        self.client.loop_start()
        # A crash during sending must not replay notifications automatically on reboot.
        with self.store.lock, self.store.db:
            self.store.db.execute("UPDATE alerts SET status='unknown_after_restart' WHERE status='sending'")
        for target in (self.cloud_worker, self.zalo_worker):
            threading.Thread(target=target, daemon=True).start()

    def close(self):
        self.stop.set()
        self.client.disconnect()
        self.client.loop_stop()


def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            LOG.debug('HTTP %s', fmt % args)

        def send_json(self, status, data):
            raw = json.dumps(data, ensure_ascii=False, allow_nan=False).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            parsed = urlparse(self.path)
            if parsed.path == '/api/state':
                self.send_json(200, app.service.snapshot())
            elif parsed.path == '/api/history':
                try:
                    limit = int(parse_qs(parsed.query).get('limit', ['120'])[0])
                    if not 1 <= limit <= 500:
                        raise ValueError()
                    self.send_json(200, app.history(limit))
                except ValueError:
                    self.send_json(400, {'error': 'limit phải từ 1 đến 500'})
                except RuntimeError as e:
                    self.send_json(503, {'error': str(e)})
            elif parsed.path in ('/', '/index.html', '/app.js', '/style.css'):
                filename = 'index.html' if parsed.path in ('/', '/index.html') else parsed.path[1:]
                raw = (ROOT / 'static' / filename).read_bytes()
                self.send_response(200)
                self.send_header('Content-Type', {'index.html':'text/html; charset=utf-8',
                                 'app.js':'text/javascript; charset=utf-8', 'style.css':'text/css; charset=utf-8'}[filename])
                self.send_header('Content-Length', str(len(raw)))
                self.send_header('X-Content-Type-Options', 'nosniff')
                self.end_headers()
                self.wfile.write(raw)
            else:
                self.send_json(404, {'error': 'Không có đường dẫn này'})

        def do_POST(self):
            origin = self.headers.get('Origin')
            if origin and origin != 'http://'+self.headers.get('Host', ''):
                return self.send_json(403, {'error': 'Chỉ chấp nhận thao tác từ dashboard cùng địa chỉ'})
            path = urlparse(self.path).path
            if path not in ('/api/suction', '/api/buzzer'):
                return self.send_json(404, {'error': 'Không có API này'})
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 1 <= length <= 2048 or not self.headers.get('Content-Type', '').startswith('application/json'):
                    raise ValueError('Yêu cầu JSON, tối đa 2048 byte')
                body = json.loads(self.rfile.read(length))
                if not isinstance(body, dict):
                    raise ValueError('Yêu cầu phải là object JSON')
                if path == '/api/buzzer':
                    command = app.service.set_buzzer(body.get('enabled'))
                else:
                    command = app.service.set_suction(body.get('enabled'))
                self.send_json(202, {'command': command})
            except (ValueError, TypeError) as e:
                self.send_json(400, {'error': str(e)})
            except RuntimeError as e:
                self.send_json(409, {'error': str(e)})
    return Handler


def main():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    app = Application()
    server = ThreadingHTTPServer((os.getenv('HTTP_HOST', '127.0.0.1'), int(os.getenv('HTTP_PORT', '8000'))), make_handler(app))
    app.start()
    print(f'Dashboard: http://{server.server_address[0]}:{server.server_address[1]}', flush=True)
    print(f'Storage: {app.service.storage_mode}; Zalo enabled: {app.service.zalo_enabled}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        app.close()

if __name__ == '__main__':
    main()
