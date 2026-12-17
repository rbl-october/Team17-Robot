import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from integrations import zalo_call, FirebaseHistory

class Response(io.BytesIO):
    def __enter__(self):return self
    def __exit__(self,*args):self.close()

class IntegrationContractTests(unittest.TestCase):
    def test_zalo_exact_body_and_success(self):
        captured=[]
        def fake(request,timeout):
            captured.append(request)
            return Response(b'{"ok":true,"result":{"message_id":"test"}}')
        with patch('urllib.request.urlopen',fake):
            zalo_call('fake-token','sendMessage',{'chat_id':'test-chat','text':'Canh bao'})
        self.assertEqual(captured[0].method,'POST')
        self.assertEqual(json.loads(captured[0].data),{'chat_id':'test-chat','text':'Canh bao'})

    def test_zalo_error_does_not_leak_token(self):
        with patch('urllib.request.urlopen',side_effect=TimeoutError()):
            with self.assertRaises(RuntimeError) as err:zalo_call('SECRET','sendMessage',{})
        self.assertNotIn('SECRET',str(err.exception))

    def test_firebase_retry_uses_same_record_key(self):
        class Ref:
            def __init__(self,path=''):self.path=path
            def child(self,key):return Ref(self.path+'/'+key)
            def set(self,value):writes.append((self.path,value))
        writes=[]
        cloud=object.__new__(FirebaseHistory);cloud.root=Ref()
        record={'id':'sample-key','temperature_c':28}
        cloud.save(record);cloud.save(record)
        self.assertEqual(writes[0][0],'/history/sample-key')
        self.assertEqual(writes[0],writes[1])

if __name__=='__main__':unittest.main()
