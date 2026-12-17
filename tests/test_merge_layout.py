"""Regression checks for the shared pin map and original Nhan components."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class MergeLayoutTests(unittest.TestCase):
    def test_original_parts_preserved_and_ground_fixed(self):
        old = json.loads((ROOT / 'original/diagram.json').read_text())
        now = json.loads((ROOT / 'wokwi/diagram.json').read_text())
        parts = {part['id']: part for part in now['parts']}
        self.assertEqual(len(parts), len(now['parts']))
        for part in old['parts']:
            for field in ('id', 'type', 'top', 'left', 'rotate'):
                if field in part:
                    self.assertEqual(parts[part['id']][field], part[field])
        wires = {frozenset(c[:2]) for c in now['connections']}
        self.assertEqual(len(wires), len(now['connections']))
        for wire in wires:
            self.assertNotIn('esp:CMD', wire)
            for pin in wire:
                self.assertTrue(pin.startswith('$') or pin.split(':')[0] in parts)
        for src, dst in [
            ('esp:5V', 'bb1:tp.1'),
            ('esp:GND.1', 'bb1:tn.1'),
            ('ultrasonic1:VCC', 'bb1:tp.2'),
            ('ultrasonic1:GND', 'bb1:tn.2'),
            ('ultrasonic1:TRIG', 'esp:2'),
            ('ultrasonic1:ECHO', 'echoR1:1'),
            ('echoR1:2', 'esp:4'),
            ('echoR1:2', 'echoR2:1'),
            ('echoR2:2', 'esp:GND.1'),
            ('dht1:SDA', 'esp:21'),
            ('relay1:IN', 'esp:23'),
        ]:
            self.assertIn(frozenset((src, dst)), wires)

    def test_shared_firmware_pin_map_and_functions(self):
        ino = (ROOT / 'wokwi/sketch.ino').read_text()
        for pin, value in [('PIN_TRIG', 2), ('PIN_ECHO', 4),
                           ('PIN_DHT', 21), ('PIN_RELAY', 23)]:
            self.assertRegex(ino, rf'\b{pin}\s*=\s*{value}\s*;')
        for name in ('setup', 'loop', 'getEmptiness', 'checkEmptiness'):
            self.assertEqual(len(re.findall(r'\b(?:void|double)\s+'+name+r'\s*\(', ino)), 1)
        self.assertIn('checkEmptiness(getEmptiness());', ino)
        for name in ('diagram.json', 'libraries.txt'):
            self.assertEqual((ROOT/'wokwi'/name).read_bytes(), (ROOT/'firmware'/name).read_bytes())
        self.assertEqual((ROOT/'arduino/Team17Bao/Team17Bao.ino').read_bytes(), (ROOT/'firmware/sketch.ino').read_bytes())
        self.assertIn('#define WOKWI_SIMULATION 0', (ROOT/'arduino/Team17Bao/config.h').read_text())


if __name__ == '__main__':
    unittest.main()
