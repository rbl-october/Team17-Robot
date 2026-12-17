import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from core import Store, RobotService, normalise_telemetry


def sample(seq=1, full=False, **kwargs):
    return dict(boot_id='boot-a',seq=seq,uptime_ms=2500*seq,temperature_c=28,
        temperature_valid=True,dust_distance_cm=2.5 if full else 8,dust_valid=True,
        dust_full=full,suction_enabled=False,sensor_model='DHT22 (Wokwi)',simulation=True,**kwargs)


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.store=Store(Path(self.temp.name)/'test.sqlite3')
        self.now=1000.
        self.service=RobotService(self.store,clock=lambda:self.now,zalo_enabled=True)
        self.service.broker_connected=True
        self.published=[]
        self.service.publisher=lambda cmd:self.published.append(cmd) or True

    def tearDown(self):
        self.store.db.close();self.temp.cleanup()

    def test_sensor_to_history_and_no_duplicate_sample(self):
        self.service.receive('telemetry',sample())
        self.service.receive('telemetry',sample())
        self.service.receive('telemetry',sample(2))
        rows=self.store.history()
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]['temperature_c'],28)
        self.assertEqual(rows[0]['received_at_ms'],1000000)
        self.assertEqual(self.store.counts(),{'total':2,'synced':0})

    def test_relay_ack_correlates_id_and_value(self):
        self.service.receive('telemetry',sample())
        c=self.service.set_suction(True)
        self.assertEqual(c['status'],'pending')
        self.service.receive('state',{'boot_id':'boot-a','suction_enabled':True,'command_id':'wrong','result':'applied'})
        self.assertEqual(self.service.snapshot()['command']['status'],'pending')
        self.service.receive('state',{'boot_id':'boot-a','suction_enabled':True,'command_id':c['command_id'],'result':'applied'})
        self.assertEqual(self.service.snapshot()['command']['status'],'applied')
        self.assertTrue(self.service.snapshot()['telemetry']['suction_enabled'])

    def test_timeout_does_not_claim_success(self):
        self.service.receive('telemetry',sample());self.service.set_suction(True)
        self.now+=9
        self.assertEqual(self.service.snapshot()['command']['status'],'timeout')

    def test_retained_does_not_create_fresh_data_or_alert(self):
        self.service.receive('availability','online',retained=True)
        self.service.receive('telemetry',sample(full=True),retained=True)
        self.assertFalse(self.service.snapshot()['device_online'])
        self.assertEqual(self.store.counts()['total'],0)
        self.assertEqual(self.store.alerts(),[])

    def test_offline_and_stale_reject_commands(self):
        with self.assertRaises(RuntimeError):self.service.set_suction(True)
        self.service.receive('telemetry',sample());self.now+=16
        self.assertFalse(self.service.snapshot()['device_online'])
        with self.assertRaises(RuntimeError):self.service.set_suction(True)

    def test_restart_invalidates_pending_command(self):
        self.service.receive('telemetry',sample());self.service.set_suction(True)
        data=sample(2);data['boot_id']='boot-b';self.service.receive('telemetry',data)
        self.assertEqual(self.service.snapshot()['command']['status'],'device_restarted')

    def test_dust_alert_on_transition_only_and_cooldown(self):
        self.service.receive('telemetry',sample(full=True))
        self.service.receive('telemetry',sample(2,full=True))
        self.assertEqual(len(self.store.alerts()),1)
        self.service.receive('telemetry',sample(3,full=False))
        self.now+=61
        self.service.receive('telemetry',sample(4,full=True))
        self.assertEqual(len(self.store.alerts()),2)

    def test_invalid_dust_is_not_clear(self):
        self.service.receive('telemetry',sample(full=True))
        data=sample(2);data.update(dust_valid=False,dust_full=None,dust_distance_cm=None)
        self.service.receive('telemetry',data)
        self.assertTrue(self.store.setting('dust_full_active'))
        self.assertIsNone(self.service.snapshot()['telemetry']['dust_full'])

    def test_invalid_temperature_is_not_zero(self):
        data=sample();data.update(temperature_valid=False,temperature_c=None)
        self.service.receive('telemetry',data)
        self.assertIsNone(self.store.history()[0]['temperature_c'])

    def test_bad_numeric_payload_rejected(self):
        for bad in (True,float('nan'),float('inf'),200):
            data=sample();data['temperature_c']=bad
            with self.assertRaises(ValueError):normalise_telemetry(data)

    def test_malformed_command(self):
        self.service.receive('telemetry',sample())
        for bad in ('true',1,None):
            with self.assertRaises(ValueError):self.service.set_suction(bad)

    def test_cloud_outbox_marking(self):
        self.service.receive('telemetry',sample())
        record=self.store.pending_cloud()[0]
        self.store.mark_synced(record['id'])
        self.assertEqual(self.store.counts()['synced'],1)
        self.assertEqual(self.store.pending_cloud(),[])

    def test_stuck_event_unique_and_no_automatic_claim(self):
        self.service.receive('telemetry',sample())
        self.assertEqual(self.store.alerts(),[])
        event={'kind':'suspected_stuck','event_id':'boot-a-1'}
        self.service.receive('event',event);self.now+=61;self.service.receive('event',event)
        self.assertEqual(len(self.store.alerts()),1)

    def test_disabled_zalo_is_labelled_disabled(self):
        self.service.zalo_enabled=False
        self.service.receive('telemetry',sample(full=True))
        self.assertEqual(self.store.alerts()[0]['status'],'disabled')

if __name__=='__main__':unittest.main()
