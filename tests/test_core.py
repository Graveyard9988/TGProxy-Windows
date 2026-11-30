import hashlib
import hmac
import struct
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from proxyfinder import network, engine, probes
from mtproxy_checker.models import Mode
from mtproxy_checker.protocol import parse_res_pq, make_unencrypted_req_pq_multi
from mtproxy_checker.faketls import make_faketls_client_hello, validate_faketls_server_response
from mtproxy_checker.errors import ProtocolError

def item(host='8.8.8.8', secret='ab'*16):
    return network.parse_links(f'https://t.me/proxy?server={host}&port=443&secret={secret}', 'manual')[0]

def good(item, stop, timeout, kind):
    return dict(item, state='reachable', tcp_ms=25, test_kind=kind)

class CoreTests(unittest.TestCase):
    def test_both_is_engine_default(self):
        self.assertEqual(engine.Engine({},lambda event:None).kind,'both')

    def test_both_actually_runs_real_check(self):
        with patch.object(probes,'tcp_ping',return_value={'latency_ms':25}), patch.object(probes,'real_delay',return_value=(150,None)) as real:
            result=probes.measure(item(),threading.Event(),4,'both')
        real.assert_called_once()
        self.assertEqual(result['tcp_ms'],25)
        self.assertEqual(result['real_ms'],150)
        self.assertEqual(result['state'],'verified')

    def test_parse_deduplicate_and_html(self):
        link = item()['link']
        self.assertEqual(len(network.parse_links(link+' '+link.replace('&','&amp;'), 'x')), 1)
        self.assertEqual(network.parse_links(link.replace('8.8.8.8', '127.0.0.1'), 'x'), [])
        self.assertEqual(network.parse_links(link.replace('443', '70000'), 'x'), [])

    def test_dns_private_never_connected(self):
        with patch.object(network.socket, 'getaddrinfo', return_value=[(2,1,6,'',('127.0.0.1',443))]), patch.object(network.socket, 'socket') as sock:
            self.assertIsNone(network.tcp_ping(item(), threading.Event()))
            sock.assert_not_called()
        with patch.object(probes.socket, 'getaddrinfo', return_value=[(2,1,6,'',('127.0.0.1',443))]), patch.object(probes, 'check_proxy') as check:
            self.assertEqual(probes.real_delay(item(), threading.Event())[1], 'NON_PUBLIC_ADDRESS')
            check.assert_not_called()

    def test_tcp_requires_two_successes(self):
        with patch.object(network.socket, 'getaddrinfo', return_value=[(2,1,6,'',('8.8.8.8',443))]), patch.object(network.socket, 'socket') as sock:
            sock.return_value.__enter__.return_value.connect.side_effect=[None,OSError('closed')]
            self.assertIsNone(network.tcp_ping(item(), threading.Event()))

    def test_real_modes_and_pinned_ip(self):
        for secret, mode in [('ee'+'ab'*15,Mode.ABRIDGED),('dd'+'ab'*16,Mode.SECURE),('ee'+'ab'*16+'6578616d706c652e636f6d',Mode.FAKETLS)]:
            with patch.object(probes.socket, 'getaddrinfo', return_value=[(2,1,6,'',('8.8.8.8',443))]), patch.object(probes, 'check_proxy', return_value=SimpleNamespace(ok=True,rtt_ms=123.45)) as check:
                delay,error=probes.real_delay(item('example.com',secret),threading.Event())
                self.assertEqual(delay,123.5)
                self.assertIsNone(error)
                target,options=check.call_args.args
                self.assertEqual(target.host,'8.8.8.8')
                self.assertEqual(options.mode,mode)
                self.assertEqual(options.dc,2)

    def test_protocol_nonce_must_match(self):
        nonce, request=make_unencrypted_req_pq_multi()
        body=struct.pack('<I',0x05162463)+nonce+b'\x42'*16
        frame=b'\0'*16+struct.pack('<I',len(body))+body
        self.assertEqual(parse_res_pq(frame,nonce),'42'*16)
        with self.assertRaises(ProtocolError):
            parse_res_pq(frame,b'\0'*16)

    def test_fake_tls_hmac_is_checked(self):
        secret=b'\x42'*16
        hello,random=make_faketls_client_hello(secret,'example.com',timestamp=123)
        self.assertEqual(len(hello),517)
        self.assertIn(b'example.com',hello)
        response=bytearray(b'\0'*80)
        response[11:43]=hmac.new(secret,random+bytes(response),hashlib.sha256).digest()
        validate_faketls_server_response(secret,random,bytes(response))
        response[-1]=1
        with self.assertRaises(ProtocolError):
            validate_faketls_server_response(secret,random,bytes(response))

    def test_real_does_not_reuse_different_secrets(self):
        for kind,expected in [('tcp',1),('real',2)]:
            events=[]
            with tempfile.TemporaryDirectory() as temp, patch.object(engine,'ROOT',Path(temp)), patch.object(engine,'measure',side_effect=good) as check:
                engine.Engine(dict(mode='test',test_kind=kind,items=[item(),item(secret='cd'*16)]),events.append).run()
            self.assertEqual(check.call_count,expected)
            self.assertEqual(sum(x['type']=='result' for x in events),2)

    def test_slow_source_does_not_delay_first_result(self):
        release,ready=threading.Event(),threading.Event()
        def source(self,repo,branch,path):
            if repo==engine.SOURCES[0][0]:
                self.add([item()])
            else:
                release.wait(3)
        def emit(event):
            if event['type']=='result': ready.set()
        with tempfile.TemporaryDirectory() as temp, patch.object(engine,'ROOT',Path(temp)), patch.object(engine.Engine,'fetch_file',source), patch.object(engine,'measure',side_effect=good):
            runner=engine.Engine(dict(budget=3),emit)
            thread=threading.Thread(target=runner.run)
            thread.start()
            try:
                self.assertTrue(ready.wait(1))
                self.assertTrue(thread.is_alive())
            finally:
                release.set()
                thread.join(3)

    def test_deadline_limits_stalled_source(self):
        release=threading.Event()
        events=[]
        with tempfile.TemporaryDirectory() as temp, patch.object(engine,'ROOT',Path(temp)), patch.object(engine.Engine,'fetch_file',lambda *a: release.wait(3)):
            start=time.monotonic()
            engine.Engine(dict(budget=1),events.append).run()
            self.assertLess(time.monotonic()-start,1.8)
            self.assertTrue(events[-1]['timed_out'])
            release.set()

if __name__ == '__main__':
    unittest.main()
