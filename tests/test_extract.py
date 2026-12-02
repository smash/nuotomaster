#!/usr/bin/env python3
"""Automated unit & data-integrity tests for scripts/extract_data.py and data/*.json."""

import os
import re
import sys
import json
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import extract_data as ex  # noqa: E402


class TestExtractionHelpers(unittest.TestCase):
    def test_utf8_accents_and_apostrophes(self):
        self.assertEqual(ex.title_case_italian("D'ANGELO  NICOLO`"), "D'Angelo Nicolò")
        self.assertEqual(ex.title_case_italian("ARCANA`  FRANCESCO"), "Arcanà Francesco")
        self.assertEqual(ex.title_case_italian("DELL'OLIO  MARCO"), "Dell'Olio Marco")

    def test_time_to_centiseconds(self):
        self.assertEqual(ex.parse_time_to_cs("01.05.30"), 6530)
        self.assertEqual(ex.parse_time_to_cs("00.29.91"), 2991)
        self.assertEqual(ex.parse_time_to_cs("0:21'11.3"), 127130)
        self.assertEqual(ex.parse_time_to_cs("1:25'57.6"), 515760)
        self.assertIsNone(ex.parse_time_to_cs("SQ"))
        self.assertIsNone(ex.parse_time_to_cs("NP"))

    def test_master_category_per_season(self):
        # Born 1981: in 2025 is 44 (M40), in 2026 turns 45 (M45)
        self.assertEqual(ex.compute_master_category(1981, 2025), "M40")
        self.assertEqual(ex.compute_master_category(1981, 2026), "M45")
        self.assertEqual(ex.compute_master_category(2003, 2026), "M20")
        self.assertEqual(ex.compute_master_category(2008, 2026), "U25")

    def test_italian_day_month_decoder(self):
        self.assertEqual(ex.decode_it_day_month("24 lug", "2026"), "2026-07-24")
        self.assertEqual(ex.decode_it_day_month("5 set", "2026"), "2026-09-05")

    def test_region_inference(self):
        self.assertEqual(ex.infer_region("Padova"), "Veneto")
        self.assertEqual(ex.infer_region("Livorno"), "Toscana")
        self.assertEqual(ex.infer_region("Riccione"), "Emilia-Romagna")
        self.assertIsNone(ex.infer_region("Localita Sconosciuta"))


class TestGeneratedDatasets(unittest.TestCase):
    def test_athletes_privacy_zero_fin_codes(self):
        athletes_path = os.path.join(ROOT, "data", "athletes.json")
        self.assertTrue(os.path.exists(athletes_path), "data/athletes.json must exist")
        athletes = json.load(open(athletes_path, encoding="utf-8"))
        self.assertGreater(len(athletes), 10000)
        fin_re = re.compile(r"\b(?:LOM|VEN|LAZ|EMI|TOS|PIE|CAM|LIG|SIC|PUG|SAR)\d{5,7}\b")
        for a in athletes:
            self.assertNotIn("finCode", a, "finCode must never be present in public athletes.json")
            self.assertNotIn("fondoCode", a, "fondoCode must never be present in public athletes.json")
            self.assertIsNone(fin_re.search(a["id"]), f"FIN code leaked in slug: {a['id']}")

    def test_clasxtra_marked_as_2023_archive(self):
        rankings = json.load(open(os.path.join(ROOT, "data", "rankings.json"), encoding="utf-8"))
        extras = [r for r in rankings if r["type"] == "extra"]
        self.assertGreaterEqual(len(extras), 16)
        for r in extras:
            self.assertTrue(r["isArchive"])
            self.assertEqual(r["season"], "2023")

    def test_meets_have_regions_and_valid_schema(self):
        meets = json.load(open(os.path.join(ROOT, "data", "meets.json"), encoding="utf-8"))
        self.assertGreater(len(meets), 150)
        with_region = sum(1 for m in meets if m.get("region"))
        self.assertGreater(with_region, 50, "Expected Italian region inference on calendar meets")


if __name__ == "__main__":
    unittest.main()
