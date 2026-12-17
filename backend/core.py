"""Domain logic for IDs 2, 4, 6, 8; external services are injected for tests."""
from __future__ import annotations
import hashlib
import json
import math
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path


def finite_number(value, low, high):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and low <= value <= high)


def normalise_telemetry(data):
    if not isinstance(data, dict):
        raise ValueError('Telemetry must be an object')
    boot = data.get('boot_id')
    seq = data.get('seq')
    if not isinstance(boot, str) or not 1 <= len(boot) <= 64:
        raise ValueError('Invalid boot_id')
    if not isinstance(seq, int) or isinstance(seq, bool) or not 0 <= seq < 2**32:
        raise ValueError('Invalid seq')
    valid_temp = data.get('temperature_valid') is True
    temp = data.get('temperature_c')
    if valid_temp and not finite_number(temp, -40, 80):
        raise ValueError('Invalid temperature')
    valid_dust = data.get('dust_valid') is True
    distance = data.get('dust_distance_cm')
    if valid_dust and (not finite_number(distance, 2, 400)
                       or type(data.get('dust_full')) is not bool):
        raise ValueError('Invalid dust measurement')
    if type(data.get('suction_enabled')) is not bool:
        raise ValueError('Invalid relay state')
    uptime = data.get('uptime_ms')
    if not isinstance(uptime, int) or isinstance(uptime, bool) or uptime < 0:
        raise ValueError('Invalid uptime')
    return {
        'boot_id': boot, 'seq': seq, 'uptime_ms': uptime,
        'temperature_c': temp if valid_temp else None,
        'temperature_valid': valid_temp,
        'dust_distance_cm': distance if valid_dust else None,
        'dust_full': data.get('dust_full') if valid_dust else None,
        'dust_valid': valid_dust,
        'suction_enabled': data['suction_enabled'],
        'buzzer_enabled': data.get('buzzer_enabled') if type(data.get('buzzer_enabled')) is bool else None,
        'sensor_model': str(data.get('sensor_model', 'unknown'))[:32],
        'simulation': data.get('simulation') is True,
    }


class Store:
    def __init__(self, filename):
        self.lock = threading.RLock()
        self.db = sqlite3.connect(str(filename), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript('''
            CREATE TABLE IF NOT EXISTS telemetry(
              id TEXT PRIMARY KEY, received_at_ms INTEGER NOT NULL,
              payload TEXT NOT NULL, cloud_synced INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS alerts(
              id TEXT PRIMARY KEY, created_at_ms INTEGER NOT NULL,
              kind TEXT NOT NULL, message TEXT NOT NULL, status TEXT NOT NULL,
              detail TEXT NOT NULL DEFAULT '');
            CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        ''')
        self.db.commit()

    def add(self, record):
        key = hashlib.sha256(f"{record['boot_id']}:{record['seq']}".encode()).hexdigest()[:32]
        record = dict(record, id=key)
        with self.lock, self.db:
            cur = self.db.execute('INSERT OR IGNORE INTO telemetry(id, received_at_ms, payload) VALUES(?,?,?)',
                                  (key, record['received_at_ms'], json.dumps(record, allow_nan=False)))
            return record, cur.rowcount == 1

    def history(self, limit=120, synced_only=False):
        where = 'WHERE cloud_synced=1' if synced_only else ''
        with self.lock:
            rows = self.db.execute(f'SELECT payload FROM telemetry {where} ORDER BY received_at_ms DESC LIMIT ?', (limit,)).fetchall()
        return [json.loads(r['payload']) for r in reversed(rows)]

    def pending_cloud(self, limit=20):
        with self.lock:
            rows = self.db.execute('SELECT payload FROM telemetry WHERE cloud_synced=0 ORDER BY received_at_ms LIMIT ?', (limit,)).fetchall()
        return [json.loads(r['payload']) for r in rows]

    def mark_synced(self, key):
        with self.lock, self.db:
            self.db.execute('UPDATE telemetry SET cloud_synced=1 WHERE id=?', (key,))

    def counts(self):
        with self.lock:
            row = self.db.execute('SELECT COUNT(*) AS total, COALESCE(SUM(cloud_synced),0) AS synced FROM telemetry').fetchone()
        return dict(row)

    def setting(self, key, default=None):
        with self.lock:
            row = self.db.execute('SELECT value FROM settings WHERE key=?', (key,)).fetchone()
        return json.loads(row['value']) if row else default

    def set_setting(self, key, value):
        with self.lock, self.db:
            self.db.execute('INSERT OR REPLACE INTO settings VALUES(?,?)', (key, json.dumps(value)))

    def alert(self, kind, message, key=None, status='pending'):
        key = key or uuid.uuid4().hex
        with self.lock, self.db:
            cur = self.db.execute('INSERT OR IGNORE INTO alerts(id,created_at_ms,kind,message,status) VALUES(?,?,?,?,?)',
                                  (key, int(time.time()*1000), kind, message, status))
        return key, cur.rowcount == 1

    def alerts(self, limit=30):
        with self.lock:
            return [dict(r) for r in self.db.execute('SELECT * FROM alerts ORDER BY created_at_ms DESC LIMIT ?', (limit,))]

    def pending_alerts(self):
        with self.lock:
            return [dict(r) for r in self.db.execute("SELECT * FROM alerts WHERE status='pending' ORDER BY created_at_ms LIMIT 10")]

    def alert_status(self, key, status, detail=''):
        with self.lock, self.db:
            self.db.execute('UPDATE alerts SET status=?,detail=? WHERE id=?', (status, detail[:160], key))


class RobotService:
    def __init__(self, store, *, clock=time.time, stale_seconds=15, command_timeout=8,
                 zalo_enabled=False, cooldown=60):
        self.store = store
        self.clock = clock
        self.stale_seconds = stale_seconds
        self.command_timeout = command_timeout
        self.zalo_enabled = zalo_enabled
        self.cooldown = cooldown
        self.lock = threading.RLock()
        self.broker_connected = False
        self.device_available = False
        self.last_seen = None
        self.latest = None
        self.current_boot = None
        self.command = None
        self.publisher = None
        self.storage_mode = 'local'
        self.cloud_error = None
        self.zalo_error = None
        self.last_cloud_sync = None

    def receive(self, suffix, data, retained=False):
        with self.lock:
            if suffix == 'availability':
                # Retained online is not enough: wait for a fresh state/telemetry.
                if data == 'offline':
                    self.device_available = False
                    if self.command and self.command['status'] == 'pending':
                        self.command['status'] = 'device_offline'
                return
            if not isinstance(data, dict):
                raise ValueError('Payload must be an object')
            if suffix == 'telemetry':
                if retained:
                    return  # never persist stale retained measurements as new history
                record = normalise_telemetry(data)
                record['received_at_ms'] = int(self.clock()*1000)
                record, inserted = self.store.add(record)
                if not inserted:
                    return
                # Do not let an old sequence make current data move backwards.
                if self.latest and record['boot_id'] == self.latest['boot_id'] and record['seq'] <= self.latest['seq']:
                    return
                self._seen(record['boot_id'])
                self.latest = record
                if record['dust_valid']:
                    active = self.store.setting('dust_full_active', False)
                    if record['dust_full'] and not active:
                        self._alert('dust_full', 'Hộp bụi đạt ngưỡng đầy. Hãy kiểm tra và đổ hộp bụi.')
                    self.store.set_setting('dust_full_active', record['dust_full'])
            elif suffix == 'state':
                if retained:
                    return
                boot = data.get('boot_id')
                if not isinstance(boot, str) or not boot or type(data.get('suction_enabled')) is not bool:
                    raise ValueError('Invalid state')
                self._seen(boot)
                cmd_id = data.get('command_id')
                if self.command and self.command['status'] == 'pending' and cmd_id == self.command['command_id']:
                    if boot != self.command['target_boot_id']:
                        return
                    if data.get('result') == 'applied' and data.get({'set_suction': 'suction_enabled', 'set_buzzer': 'buzzer_enabled'}[self.command['action']]) == self.command['enabled']:
                        self.command['status'] = 'applied'
                    else:
                        self.command['status'] = 'rejected'
                if self.latest and self.latest['boot_id'] == boot:
                    self.latest = dict(self.latest, suction_enabled=data['suction_enabled'])
                    if type(data.get('buzzer_enabled')) is bool:
                        self.latest['buzzer_enabled'] = data['buzzer_enabled']
            elif suffix == 'event':
                if retained:
                    return
                if data.get('kind') == 'suspected_stuck':
                    event_id = data.get('event_id')
                    if not isinstance(event_id, str) or not 1 <= len(event_id) <= 128:
                        raise ValueError('Event requires unique event_id')
                    self._alert('suspected_stuck', 'Robot nghi bị kẹt: thuật toán tránh vật cản báo không thoát được. Hãy kiểm tra.',
                                hashlib.sha256(event_id.encode()).hexdigest())
                elif data.get('kind') == 'stuck_cleared':
                    # Hook for Nhan. No extra sensor or fake detection is added here.
                    pass
                else:
                    raise ValueError('Unsupported event kind')

    def _seen(self, boot):
        if self.current_boot and boot != self.current_boot and self.command and self.command['status'] == 'pending':
            self.command['status'] = 'device_restarted'
        self.current_boot = boot
        self.last_seen = self.clock()
        self.device_available = True

    def _alert(self, kind, message, key=None):
        # Unique event ID is checked before cooldown; duplicates never create new sends.
        if key and any(a['id'] == key for a in self.store.alerts(100)):
            return
        last = self.store.setting('last_alert_'+kind)
        if last is not None and self.clock()-last < self.cooldown:
            return
        status = 'pending' if self.zalo_enabled else 'disabled'
        _, inserted = self.store.alert(kind, message, key, status)
        if inserted:
            self.store.set_setting('last_alert_'+kind, self.clock())

    def snapshot(self):
        with self.lock:
            if self.command and self.command['status'] == 'pending' and self.clock()-self.command['created_at'] >= self.command_timeout:
                self.command['status'] = 'timeout'
            online = bool(self.broker_connected and self.device_available and self.last_seen is not None
                          and self.clock()-self.last_seen < self.stale_seconds)
            return {
                'broker_connected': self.broker_connected, 'device_online': online,
                'last_seen_ms': int(self.last_seen*1000) if self.last_seen is not None else None,
                'telemetry': dict(self.latest) if self.latest else None,
                'command': dict(self.command) if self.command else None,
                'storage': {'mode': self.storage_mode, **self.store.counts(), 'error': self.cloud_error,
                            'last_sync_ms': self.last_cloud_sync},
                'zalo': {'enabled': self.zalo_enabled, 'error': self.zalo_error},
                'alerts': self.store.alerts(),
            }

    def set_suction(self, enabled):
        return self.set_actuator('set_suction', enabled)

    def set_buzzer(self, enabled):
        return self.set_actuator('set_buzzer', enabled)

    def set_actuator(self, action, enabled):
        if action not in ('set_suction', 'set_buzzer'):
            raise ValueError('Unsupported action')
        if type(enabled) is not bool:
            raise ValueError('enabled must be true or false')
        with self.lock:
            state = self.snapshot()
            if not state['device_online'] or not self.current_boot:
                raise RuntimeError('Thiết bị chưa có dữ liệu mới hoặc đã mất kết nối.')
            if self.command and self.command['status'] == 'pending':
                raise RuntimeError('Lệnh trước đang chờ ESP xác nhận.')
            if action == 'set_buzzer' and (not self.latest or self.latest['boot_id'] != self.current_boot or type(self.latest.get('buzzer_enabled')) is not bool):
                raise RuntimeError('Firmware chưa gửi trạng thái buzzer.')
            command = {'command_id': uuid.uuid4().hex, 'action': action,
                       'enabled': enabled, 'target_boot_id': self.current_boot}
            self.command = {**command, 'created_at': self.clock(), 'status': 'pending'}
            if self.publisher is None or not self.publisher(command):
                self.command['status'] = 'publish_failed'
                raise RuntimeError('Không gửi được lệnh tới MQTT broker.')
            return dict(self.command)
