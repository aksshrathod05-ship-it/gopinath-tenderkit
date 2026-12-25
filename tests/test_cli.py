import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

class CliTests(unittest.TestCase):
    def test_example(self):
        r=subprocess.run([sys.executable,"-m","tenderkit","examples/synthetic_tenders.csv",
                          "--district","Kheda","--min","1 lakh","--max","3 crore",
                          "--active-on","2027-01-01"],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual([x["tender_id"] for x in json.loads(r.stdout)],["DEMO-001"])
    def test_invalid_input(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.json";p.write_text('[{"title":"Missing ID"}]')
            r=subprocess.run([sys.executable,"-m","tenderkit",str(p)],capture_output=True,text=True)
            self.assertEqual(r.returncode,2)
            self.assertIn("Record 1",r.stderr)
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"data.json"; p.write_text("[]")
            r=subprocess.run([sys.executable,"-m","tenderkit",str(p),"--output",str(p)],capture_output=True,text=True)
            self.assertEqual(r.returncode,2)
            self.assertEqual(p.read_text(),"[]")
