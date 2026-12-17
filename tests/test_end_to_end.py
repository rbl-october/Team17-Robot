"""Local MQTT + real HTTP + fake ESP contract. NO Firebase/Zalo external calls.
Optional dependencies: pip install -r tests/requirements.txt
"""
import asyncio
import json
import os
from pathlib import Path
import shutil
import socket
import sys
import tempfile
import threading
import time
import unittest
import urllib.request
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
try:
    from amqtt.broker import Broker
    HAS_AMQTT=True
except ImportError:
    HAS_AMQTT=False
import paho.mqtt.client as mqtt
import app as webapp
from test_core import sample


def port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0));return s.getsockname()[1]


def wait_until(fn,seconds=8):
    until=time.monotonic()+seconds
    while time.monotonic()<until:
        value=fn()
        if value:return value
        time.sleep(.05)
    raise AssertionError('Timed out waiting for end-to-end result')


@unittest.skipUnless(HAS_AMQTT,'Optional amqtt not installed')
class EndToEndTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.oldroot=webapp.ROOT
        webapp.ROOT=Path(cls.temp.name)
        shutil.copytree(cls.oldroot/'static',webapp.ROOT/'static')
        cls.oldenv=dict(os.environ)
        cls.mqtt_port=port();cls.http_port=port();cls.base='team17/test-'+os.urandom(4).hex()
        os.environ.update(MQTT_HOST='127.0.0.1',MQTT_PORT=str(cls.mqtt_port),MQTT_TLS='false',
                          MQTT_USERNAME='',MQTT_PASSWORD='',MQTT_BASE_TOPIC=cls.base,STORAGE_MODE='local',ZALO_ENABLED='false')
        cls.loop=asyncio.new_event_loop();cls.ready=threading.Event()
        def runner():
            asyncio.set_event_loop(cls.loop)
            async def start():
                cls.broker=Broker({'listeners':{'default':{'type':'tcp','bind':f'127.0.0.1:{cls.mqtt_port}'}},
                                   'sys_interval':0,'plugins':{'amqtt.plugins.authentication.AnonymousAuthPlugin':{'allow_anonymous':True}}})
                await cls.broker.start();cls.ready.set()
            cls.loop.run_until_complete(start());cls.loop.run_forever()
        cls.thread=threading.Thread(target=runner,daemon=True);cls.thread.start()
        if not cls.ready.wait(10):raise RuntimeError('Local broker failed to start')
        cls.app=webapp.Application()
        cls.http=webapp.ThreadingHTTPServer(('127.0.0.1',cls.http_port),webapp.make_handler(cls.app))
        threading.Thread(target=cls.http.serve_forever,daemon=True).start();cls.app.start()
        cls.fake=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id='fake-esp-test')
        def connected(c,u,f,r,p):c.subscribe(cls.base+'/cmd',1)
        def message(c,u,m):
            command=json.loads(m.payload)
            ack={'boot_id':'boot-a','suction_enabled':command['enabled'],
                 'command_id':command['command_id'],'result':'applied'}
            c.publish(cls.base+'/state',json.dumps(ack))
        cls.fake.on_connect=connected;cls.fake.on_message=message
        cls.fake.connect('127.0.0.1',cls.mqtt_port);cls.fake.loop_start()
        wait_until(lambda:cls.app.service.broker_connected and cls.fake.is_connected())
        time.sleep(.2)
        cls.fake.publish(cls.base+'/telemetry',json.dumps(sample()))
        wait_until(lambda:cls.app.service.snapshot()['device_online'])
        cls.url=f'http://127.0.0.1:{cls.http_port}'

    @classmethod
    def tearDownClass(cls):
        cls.fake.disconnect();cls.fake.loop_stop();cls.app.close()
        cls.http.shutdown();cls.http.server_close()
        asyncio.run_coroutine_threadsafe(cls.broker.shutdown(),cls.loop).result(timeout=10)
        cls.loop.call_soon_threadsafe(cls.loop.stop);cls.thread.join(2)
        cls.app.store.db.close();webapp.ROOT=cls.oldroot;os.environ.clear();os.environ.update(cls.oldenv);cls.temp.cleanup()

    def test_01_web_to_mqtt_to_fake_esp_to_web(self):
        request=urllib.request.Request(self.url+'/api/suction',data=b'{"enabled":true}',
                                      headers={'Content-Type':'application/json'},method='POST')
        with urllib.request.urlopen(request) as r:
            self.assertEqual(r.status,202);command=json.load(r)['command']
        wait_until(lambda:self.app.service.snapshot()['command']['status']=='applied')
        with urllib.request.urlopen(self.url+'/api/state') as r:s=json.load(r)
        self.assertEqual(s['command']['command_id'],command['command_id'])
        self.assertTrue(s['telemetry']['suction_enabled'])

    def test_02_sensor_to_history_and_dust_alert(self):
        self.fake.publish(self.base+'/telemetry',json.dumps(sample(2,full=True)))
        wait_until(lambda:len(self.app.store.alerts())>0)
        with urllib.request.urlopen(self.url+'/api/history') as r:h=json.load(r)
        self.assertEqual(h['source'],'local')
        self.assertTrue(h['records'][-1]['dust_full'])
        self.assertEqual(self.app.store.alerts()[0]['status'],'disabled')

    def test_03_dashboard(self):
        with urllib.request.urlopen(self.url+'/') as r:html=r.read().decode()
        self.assertIn('ID 2',html);self.assertIn('ID 8',html)

    def test_04_browser_optional(self):
        if os.getenv('TEST_BROWSER')!='1':self.skipTest('Set TEST_BROWSER=1 to run Chromium checks')
        from playwright.sync_api import sync_playwright
        # Fresh sample, then exercise actual DOM and the HTTP command button.
        self.fake.publish(self.base+'/telemetry',json.dumps(sample(3)))
        wait_until(lambda:(self.app.service.latest or {}).get('seq')==3)
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True, executable_path=os.getenv('CHROMIUM_PATH') or None, args=['--no-sandbox'])
            page=browser.new_page(viewport={'width':1280,'height':1100})
            errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
            page.goto(self.url);page.wait_for_function("document.querySelector('#connection').textContent === 'Robot trực tuyến'")
            self.assertIn('28.0',page.locator('#temperature').inner_text())
            page.locator('#on').click()
            page.wait_for_function("document.querySelector('#command').textContent.startsWith('ESP đã xác nhận')")
            self.assertIn('Đã đặt BẬT',page.locator('#suction').inner_text())
            page.screenshot(path='/tmp/team17-dashboard-qa.png',full_page=True)
            self.assertEqual(errors,[])
            browser.close()

if __name__=='__main__':unittest.main()
