import csv
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
from landed_cost import Offer, Rules, landed_cost  # noqa: E402


class LandedCost(unittest.TestCase):
    def test_below_threshold_no_gst(self):
        r = landed_cost(Offer(500, 1, "FOB", freight=60), Rules(fx=1.5))
        self.assertFalse(r.formal_entry)
        self.assertEqual(r.vat, 0)
        self.assertEqual(r.landed_total, 840.0)  # (500+60)*1.5

    def test_above_threshold_gst_on_voti(self):
        # 1300 USD * 1.55 = 2015 AUD customs value, freight 85*1.55 = 131.75
        r = landed_cost(Offer(1300, 1, "FOB", freight=85), Rules(fx=1.55, broker_fee=90, processing_charge=50))
        self.assertTrue(r.formal_entry)
        self.assertAlmostEqual(r.vat, round((2015 + 131.75) * 0.10, 2))
        self.assertAlmostEqual(r.landed_total, round(2015 + 131.75 + 214.68 + 140, 2), places=1)

    def test_duty_included_in_gst_base(self):
        r = landed_cost(Offer(1000, 2, "FOB"), Rules(fx=1.0, duty_rate=0.05))
        self.assertEqual(r.duty, 100.0)
        self.assertEqual(r.vat, 210.0)

    def test_gst_reclaimable(self):
        r = landed_cost(Offer(2000, 1, "FOB"), Rules(fx=1.0, vat_reclaimable=True))
        self.assertEqual(r.landed_total_ex_vat, r.landed_total - r.vat)

    def test_exw_without_origin_charges_warns(self):
        r = landed_cost(Offer(100, 1, "EXW"), Rules())
        self.assertTrue(any("EXW" in n for n in r.notes))

    def test_ddp_skips_border_tax(self):
        r = landed_cost(Offer(2000, 1, "DDP"), Rules(fx=1.0))
        self.assertEqual(r.vat, 0)
        self.assertTrue(any("DDP" in n for n in r.notes))

    def test_cif_freight_not_double_counted(self):
        # CIF 1300 incl. 85 freight: customs value is FOB-equivalent 1215, total paid stays 1300
        r = landed_cost(Offer(1300, 1, "CIF", freight=85), Rules(fx=1.0))
        self.assertEqual(r.customs_value, 1215.0)
        self.assertEqual(r.landed_total, round(1300 + (1215 + 85) * 0.10, 2))

    def test_padded_lowercase_incoterm(self):
        a = landed_cost(Offer(500, 1, " fob ", freight=60), Rules(fx=1.5))
        self.assertEqual(a.landed_total, 840.0)
        self.assertFalse(any("Unknown" in n for n in a.notes))

    def test_unknown_incoterm_noted(self):
        r = landed_cost(Offer(500, 1, "XYZ"), Rules(fx=1.0))
        self.assertTrue(any("Unknown incoterm" in n for n in r.notes))


class Scripts(unittest.TestCase):
    def test_new_project_and_compare(self):
        slug = "zz-test-" + str(os.getpid())
        d = os.path.join(ROOT, "projects", slug)
        try:
            subprocess.check_call([sys.executable, os.path.join(ROOT, "tools/new_project.py"), slug, "Test widget"],
                                  stdout=subprocess.DEVNULL)
            with open(os.path.join(d, "quotes.csv"), "a", newline="") as f:
                w = csv.writer(f)
                w.writerow(["A Co", "widget v1", "yes", "FOB", "USD", "120", "100", "1", "30", "1", "7d", "", "quoted", "email", ""])
                w.writerow(["B Co", "widget lite", "partial", "FOB", "USD", "", "60", "1", "30", "50", "10d", "", "quoted", "chat", ""])
                w.writerow(["C Co", "widget v1", "yes", "FOB", "USD", "90", "150", "1", "20", "1", "5d", "", "quoted", "chat", ""])
            out = subprocess.check_output([sys.executable, os.path.join(ROOT, "tools/compare_quotes.py"), d], text=True)
            self.assertIn("Best quote, equivalent spec:** A Co", out)
            self.assertIn("Lowest sample outlay:** C Co", out)
            self.assertIn("Caveat:** B Co", out)
            self.assertLess(out.index("| B Co"), out.index("| A Co"))  # ranked by landed cost
        finally:
            subprocess.call(["rm", "-rf", d])

    def test_compare_mixed_currency_and_bom(self):
        slug = "zz-test-cur-" + str(os.getpid())
        d = os.path.join(ROOT, "projects", slug)
        try:
            subprocess.check_call([sys.executable, os.path.join(ROOT, "tools/new_project.py"), slug, "Test"],
                                  stdout=subprocess.DEVNULL)
            hdr = open(os.path.join(d, "quotes.csv")).read()
            rows = [["Yuan Co", "w", "yes", "FOB", "CNY", "", "700", "1", "0", "1", "", "", "quoted", "", ""],
                    ["Dollar Co", "w", "yes", "FOB", "USD", "", "120", "1", "0", "1", "", "", "quoted", "", ""]]
            with open(os.path.join(d, "quotes.csv"), "w", encoding="utf-8-sig", newline="") as f:
                f.write(hdr)
                csv.writer(f).writerows(rows)
            out = subprocess.check_output([sys.executable, os.path.join(ROOT, "tools/compare_quotes.py"), d], text=True)
            # 700 CNY * 0.21 = 147 AUD < 120 USD * 1.55 = 186 AUD
            self.assertIn("equivalent spec:** Yuan Co", out)
        finally:
            subprocess.call(["rm", "-rf", d])

    def test_bad_slug_rejected(self):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools/new_project.py"), "../evil", "x"],
                           capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)

    def test_bundle_skips_dotfiles(self):
        from deploy_pages import bundle
        with tempfile.TemporaryDirectory() as t:
            open(os.path.join(t, "index.html"), "w").write("<p>hi</p>")
            open(os.path.join(t, ".env"), "w").write("SECRET=1")
            os.makedirs(os.path.join(t, ".git"))
            open(os.path.join(t, ".git", "config"), "w").write("x")
            js = bundle(t, verbose=False)
            self.assertIn('"/index.html"', js)
            self.assertNotIn(".env", js)
            self.assertNotIn(".git", js)


if __name__ == "__main__":
    unittest.main()
