"""Read-only dashboard diagnostics; prints no keys/tokens and sends no commands."""
import json
import sys
import urllib.request
base=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8000'
try:
    with urllib.request.urlopen(base+'/api/state',timeout=5) as r:s=json.load(r)
    print('MQTT backend:',s['broker_connected'])
    print('Robot co du lieu moi:',s['device_online'])
    t=s.get('telemetry') or {}
    print('Cam bien:',t.get('sensor_model'))
    print('Nhiet do hop le:',t.get('temperature_valid'))
    print('HC-SR04 hop le:',t.get('dust_valid'))
    print('Luu tru:',s['storage'])
    print('Zalo:',s['zalo'])
    with urllib.request.urlopen(base+'/api/history?limit=5',timeout=15) as r:h=json.load(r)
    print('Nguon lich su:',h['source'],'; so ban ghi:',len(h['records']))
except Exception as e:
    print('Chua ket noi duoc dashboard:',str(e));sys.exit(1)
