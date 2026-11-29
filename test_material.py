"""核对合成来源资料和本地联调入口。"""
import base64
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from source_material import export_sources, load_sources, openssl


class SourceMaterialTests(unittest.TestCase):
    def test_source_signatures(self):
        with TemporaryDirectory() as temp:
            work = Path(temp)
            target = work / "sources"
            export_sources(target)
            for source, records in load_sources().items():
                for record_id, expected in records.items():
                    with self.subTest(source=source, record=record_id):
                        issuer = target / source
                        envelope = json.loads((issuer / f"{record_id}.json").read_text())
                        raw = base64.b64decode(envelope["body_b64"], validate=True)
                        signature = base64.b64decode(envelope["signature_b64"], validate=True)
                        payload = work / "record"
                        signed = work / "signature"
                        payload.write_bytes(raw)
                        signed.write_bytes(signature)
                        openssl("pkeyutl", "-verify", "-pubin", "-inkey", issuer / "public.pem",
                                "-rawin", "-in", payload, "-sigfile", signed)
                        self.assertEqual(json.loads(raw), {
                            "source": source, "id": record_id, "data": expected,
                        })

    def test_related_records(self):
        data = load_sources()
        self.assertEqual(data['tenant-lotus']['volume-7']['context'], data['kms-evidence']['key-use']['context'])
        self.assertLess(data['kms-evidence']['key-use']['used_at'], data['tenant-lotus']['withdrawal']['issued'])
        self.assertGreater(data['recovery-intake']['prepared']['recorded'], data['tenant-lotus']['withdrawal']['issued'])
        self.assertNotEqual(data['scheduler']['primary']['holder'], data['scheduler']['replacement']['holder'])


import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from counterpart import CounterpartServer, load_cassettes


class CounterpartTests(unittest.TestCase):
    def test_recorded_exchange(self):
        for phase, routes in load_cassettes().items():
            with self.subTest(phase=phase), CounterpartServer(("127.0.0.1", 0), routes) as server:
                worker = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
                worker.start()
                try:
                    for path, response in routes.items():
                        body = json.dumps(response["request"]).encode() if "request" in response else None
                        request = Request(f"http://127.0.0.1:{server.server_port}{path}", data=body)
                        try:
                            reply = urlopen(request, timeout=2)
                        except HTTPError as error:
                            reply = error
                        with reply:
                            self.assertEqual(reply.status, response["status"])
                            self.assertEqual(json.load(reply), response["body"])
                finally:
                    server.shutdown()
                    worker.join(timeout=2)



from volume_material import CONTENT, make_volume


class VolumeMaterialTests(unittest.TestCase):
    def test_generated_volume_is_non_plaintext_and_roundtrips(self):
        with TemporaryDirectory() as temp:
            output = Path(temp) / "material"
            make_volume(output)
            encrypted = (output / "delta-3-v7.cms").read_bytes()
            self.assertNotIn(CONTENT.encode("utf-8"), encrypted)
            decoded = openssl("cms", "-decrypt", "-binary", "-inform", "DER", "-in",
                              output / "delta-3-v7.cms", "-recip", output / "holder.pem",
                              "-inkey", output / "holder.key")
            self.assertEqual(decoded.decode(), CONTENT)
