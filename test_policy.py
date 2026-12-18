from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
from hashlib import sha1
import os
import json

from turna import usage_notice
from turna_policy import DISCLOSURE, MODEL, REV, ROOT, model_source, notice_text
from turna_server import make_app
from test_server import TestClient


class PolicyTests(TestCase):
    def test_original_model_documents(self):
        hashes = {"LICENSE":"34fad24d0412e8607c1cd64448adab9bdf563735",
                  "NOTICE":"6f28e01519041733491cdcf23b2d7caa37477b62",
                  "TRADEMARK.md":"15de08566d4d08e1d69b33bd0a109cd37567c525"}
        for name, expected in hashes.items():
            data = (ROOT/"third_party"/"bilge"/name).read_bytes()
            self.assertEqual(sha1(f"blob {len(data)}\0".encode()+data).hexdigest(),expected)

    def test_notice(self):
        n=usage_notice()
        self.assertEqual(n["model_license"], "bilge-community-1.0")
        self.assertEqual(n["revision"], REV)
        for text in ("yapay zekâ","insan","taraflı","tarihî","uzman"):
            self.assertIn(text, n["disclosure"])
        for key in ("policy","privacy","restrictions","attribution","license_url","terms_url"):
            self.assertIn(n[key],notice_text(full=True))

    def test_revision(self):
        with patch.dict(os.environ,{"TURNA_MODEL":MODEL,"TURNA_REVISION":REV}):
            self.assertEqual(model_source(),MODEL)
            os.environ["TURNA_REVISION"]="main"
            with self.assertRaises(ValueError):
                model_source()

    def test_local_mismatch(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ,{"TURNA_MODEL":tmp,"TURNA_REVISION":REV}):
            with self.assertRaisesRegex(ValueError,"eksik"):
                model_source()
            first=next(iter(json.loads((ROOT/"bilge-files.json").read_text())))
            path=Path(tmp)/first
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text("changed")
            with self.assertRaisesRegex(ValueError,"uyuşmayan"):
                model_source()

    def test_http_notice(self):
        if TestClient is None:
            self.skipTest("server extra required")
        with TestClient(make_app()) as client:
            home=client.get("/").text
            self.assertLess(home.index(DISCLOSURE),home.index('id="query"'))
            self.assertIn(usage_notice()["restrictions"],home)
            self.assertEqual(client.get("/notice").json(),usage_notice())
