"""Keep one MQTT namespace in backend, Wokwi and Arduino copies."""
import argparse
import re
import secrets
import shutil
from pathlib import Path
from dotenv import dotenv_values, set_key
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument('--topic',help='Example: team17/robot01-bao-2412019')
a=p.parse_args()
env=ROOT/'backend/.env'
if not env.exists():shutil.copyfile(ROOT/'backend/.env.example',env)
values=dotenv_values(env)
topic=a.topic or values.get('MQTT_BASE_TOPIC') or 'team17/robot01-'+secrets.token_hex(3)
if not re.fullmatch(r'[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*',topic):
    raise SystemExit('Topic chỉ dùng chữ, số, -, _, và / giữa các cấp.')
set_key(str(env),'MQTT_BASE_TOPIC',topic)
set_key(str(env),'FIREBASE_ROOT',topic)
config=ROOT/'firmware/config.h'
text=config.read_text()
text=re.sub(r'constexpr const char\* MQTT_BASE_TOPIC = "[^"]*";',f'constexpr const char* MQTT_BASE_TOPIC = "{topic}";',text)
config.write_text(text)
sketch=(ROOT/'firmware/sketch.ino').read_text()
flat=sketch.replace('#include "config.h"',text.replace('#pragma once','')).replace('#include "dust_filter.h"',(ROOT/'firmware/dust_filter.h').read_text().replace('#pragma once',''))
w=ROOT/'wokwi';w.mkdir(exist_ok=True)
(w/'sketch.ino').write_text(flat)
for name in ('diagram.json','libraries.txt'):shutil.copyfile(ROOT/'firmware'/name,w/name)
h=ROOT/'arduino/Team17Bao';h.mkdir(parents=True,exist_ok=True)
(h/'Team17Bao.ino').write_text(sketch)
(h/'config.h').write_text(text.replace('#define WOKWI_SIMULATION 1','#define WOKWI_SIMULATION 0'))
shutil.copyfile(ROOT/'firmware/dust_filter.h',h/'dust_filter.h')
print('MQTT namespace:',topic)
print('Đã đồng bộ backend/.env, firmware, wokwi và arduino/Team17Bao.')
print('Khi đổi code firmware, chạy lại script để cập nhật hai bản sao.')
print('Chế độ cloud/Zalo và token hiện có được giữ nguyên.')
