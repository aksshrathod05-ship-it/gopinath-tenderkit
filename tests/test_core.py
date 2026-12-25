import unittest
from datetime import date
from tenderkit import parse_amount, parse_date, normalize, filter_tenders

def row(**kw):
    base = dict(tender_id="demo", title="Demo notice", source_url="https://example.org/tenders/demo",
                issuer="Example", issuer_district="Ahmedabad", work_district="Kheda",
                amount="₹1,25,000", deadline="15/01/2027")
    base.update(kw)
    return base

class CoreTests(unittest.TestCase):
    def test_amount(self):
        for inp, out in [("₹1,25,000",125000),("INR 2.5 lakh",250000),
                         ("Rs. 1.2 crore",12000000),("5k",5000),
                         (10000,10000),("undisclosed",None),("",None),("0",0)]:
            with self.subTest(inp=inp): self.assertEqual(parse_amount(inp),out)
    def test_invalid_amount(self):
        for inp in ["USD 10", "₹1 lakh–2 lakh", "-10", "1.01", "may be 5000", "₹12,34", "1,,000"]:
            with self.subTest(inp=inp):
                with self.assertRaises(ValueError): parse_amount(inp)
    def test_dates(self):
        self.assertEqual(parse_date("15/01/2027"), date(2027,1,15))
        self.assertEqual(parse_date("2027-01-15"), date(2027,1,15))
        self.assertEqual(parse_date("15 Jan 2027"),date(2027,1,15))
        self.assertIsNone(parse_date("undisclosed"))
        with self.assertRaises(ValueError): parse_date("31/02/2027")
    def test_worksite_not_issuer(self):
        t=normalize(row())
        self.assertEqual(filter_tenders([t],district="kheda"),[t])
        self.assertEqual(filter_tenders([t],district="Ahmedabad"),[])
    def test_budget_dates(self):
        t=normalize(row())
        self.assertEqual(filter_tenders([t],min_amount=125000,max_amount=125000,active_on=date(2027,1,15)),[t])
        self.assertEqual(filter_tenders([t],active_on=date(2027,1,16)),[])
        with self.assertRaises(ValueError): filter_tenders([t], min_amount=2,max_amount=1)
    def test_unknown_budget(self):
        t=normalize(row(amount="undisclosed"))
        self.assertEqual(filter_tenders([t],min_amount=10000),[])
        self.assertEqual(filter_tenders([t],min_amount=10000,include_unknown=True),[t])
    def test_missing_worksite(self):
        t=normalize(row(work_district=""))
        self.assertEqual(t.work_district,"")
        self.assertEqual(filter_tenders([t],district="Ahmedabad"),[])
    def test_duplicate(self):
        t=normalize(row())
        self.assertEqual(filter_tenders([t,t]),[t])
        with self.assertRaises(ValueError): filter_tenders([t,normalize(row(amount="1 lakh"))])
    def test_url_and_fields(self):
        for r in [row(tender_id=""),row(source_url=""),row(source_url="https://user:pass@example.org/a"),row(source_url="file:///etc/passwd")]:
            with self.assertRaises(ValueError): normalize(r)
    def test_schema(self):
        t=normalize(row())
        self.assertEqual(t.as_json()["deadline"],"2027-01-15")

if __name__=="__main__":
    unittest.main()
