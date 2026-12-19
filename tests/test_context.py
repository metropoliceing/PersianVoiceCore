import unittest,tempfile,json
from pathlib import Path
from voicecore.context import select_terms,normalize
class ContextTests(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize("يك"),"یک")
    def test_scope_budget_review(self):
        with tempfile.TemporaryDirectory() as d:
            rows=[dict(domain="soil",canonical="خاک",review_status="approved"),dict(domain="soil",canonical="پروکتور",review_status="pending"),dict(domain="retail",canonical="فاکتور",review_status="approved")]
            (Path(d)/"a.jsonl").write_text("\n".join(map(json.dumps,rows)),encoding="utf-8")
            self.assertEqual(select_terms(d,"soil",3),"خاک")
            self.assertEqual(select_terms(d,"soil",2),"")
