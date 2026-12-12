import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from license_audit import check_bundle, digest, read_json, ROOT, registry_index

class LicenseAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.bundle=Path(self.tmp.name)
        (self.bundle/"LICENSES").mkdir()
        (self.bundle/"NOTICES").mkdir()
        (self.bundle/"LICENSES/sa.txt").write_text("Synthetic SA license fixture, not a real release.")
        (self.bundle/"LICENSES/nc-sa.txt").write_text("Synthetic NC-SA license fixture, not a real release.")
        (self.bundle/"NOTICES/sa.txt").write_text("Synthetic author")
        self.reg={"version":1,"sources":[]}
        self.m={"version":1,"channel":"github","components":[],"auxiliary":[]}
        self.add_source("sa","sa","CC-BY-SA-4.0","a"*64)
        self.add_component("sa.sqlite","sa","CC-BY-SA-4.0",[("sa","a"*64)])
    def add_source(self,k,lane,license,h,status="approved"):
        self.reg["sources"].append({"key":k,"lane":lane,"license":license,"status":status,
            "approved_snapshots":[{"sha256":h,"approval":"synthetic test only","attribution":"Synthetic author","channels":["github"],"license_sha256":digest(self.bundle/f"LICENSES/{lane}.txt")}] if status=="approved" else []})
    def add_component(self,path,lane,license,sources):
        with sqlite3.connect(self.bundle/path) as db:
            db.execute("CREATE TABLE source_document(source_key,sha256,license_label,attribution,redistribution_status)")
            db.execute("CREATE TABLE build_metadata(key,value)")
            db.execute("INSERT INTO build_metadata VALUES('release_status','RELEASE_CANDIDATE')")
            db.executemany("INSERT INTO source_document VALUES(?,?,?,'Synthetic author','allowed')",[(k,h,license) for k,h in sources])
        self.m["components"].append({"path":path,"lane":lane,"license":license,"license_file":f"LICENSES/{lane}.txt",
            "notice_file":"NOTICES/sa.txt","sources":[{"key":k,"sha256":h} for k,h in sources]})
    def write(self):
        self.m["auxiliary"]=[{"path":p,"sha256":digest(self.bundle/p)} for p in ["LICENSES/sa.txt","LICENSES/nc-sa.txt","NOTICES/sa.txt"]]
        for c in self.m["components"]:
            c["sha256"]=digest(self.bundle/c["path"])
        (self.bundle/"manifest.json").write_text(json.dumps(self.m))
    def run_check(self):
        self.write();return check_bundle(self.bundle,self.reg,"github")
    def test_valid_synthetic_bundle(self):
        self.assertTrue(self.run_check()["metadata_gate_pass"])
    def test_separate_lanes(self):
        self.add_source("nc","nc-sa","CC-BY-NC-SA-4.0","b"*64)
        self.add_component("nc.sqlite","nc-sa","CC-BY-NC-SA-4.0",[("nc","b"*64)])
        self.assertEqual(self.run_check()["components"],2)
    def test_mixed_lanes_rejected(self):
        self.add_source("nc","nc-sa","CC-BY-NC-SA-4.0","b"*64)
        self.m["components"][0]["sources"].append({"key":"nc","sha256":"b"*64})
        with self.assertRaisesRegex(ValueError,"mixed or relicensed"):self.run_check()
    def test_pending_rejected(self):
        self.reg["sources"][0]["status"]="pending"
        self.reg["sources"][0]["approved_snapshots"]=[]
        with self.assertRaisesRegex(ValueError,"source not approved"):self.run_check()
    def test_wrong_hash(self):
        self.write()
        with (self.bundle/"NOTICES/sa.txt").open("a") as f:f.write("changed")
        with self.assertRaisesRegex(ValueError,"checksum mismatch"):check_bundle(self.bundle,self.reg,"github")
    def test_unknown_extra_file(self):
        (self.bundle/"raw.sql").write_text("untracked")
        with self.assertRaisesRegex(ValueError,"uninventoried"):self.run_check()
    def test_missing_attribution(self):
        (self.bundle/"NOTICES/sa.txt").write_text("unrelated")
        with self.assertRaisesRegex(ValueError,"attribution absent"):self.run_check()
    def test_db_provenance_mismatch(self):
        with sqlite3.connect(self.bundle/"sa.sqlite") as db:
            db.execute("UPDATE source_document SET license_label='MIT'")
        with self.assertRaisesRegex(ValueError,"unapproved DB provenance"):self.run_check()
    def test_demo_rejected(self):
        with sqlite3.connect(self.bundle/"sa.sqlite") as db:
            db.execute("UPDATE build_metadata SET value='DEMONSTRATION_ONLY'")
        with self.assertRaisesRegex(ValueError,"not a release candidate"):self.run_check()
    def test_channel_rejected(self):
        self.reg["sources"][0]["approved_snapshots"][0]["channels"]=["direct"]
        with self.assertRaisesRegex(ValueError,"channel not approved"):self.run_check()
    def test_path_escape_rejected(self):
        self.m["components"][0]["path"]="../escape.sqlite"
        self.m["components"][0]["sha256"]="a"*64
        (self.bundle/"manifest.json").write_text(json.dumps(self.m))
        with self.assertRaises(ValueError):check_bundle(self.bundle,self.reg,"github")
    def test_wrong_license_text(self):
        (self.bundle/"LICENSES/sa.txt").write_text("wrong license")
        with self.assertRaisesRegex(ValueError,"license text checksum"):self.run_check()
    def test_real_registry_valid(self):
        reg=read_json(ROOT/"data/licenses/source-registry.json")
        self.assertTrue(reg["sources"])
        self.assertEqual(len(registry_index(reg)),len(reg["sources"]))
if __name__=="__main__":unittest.main()
