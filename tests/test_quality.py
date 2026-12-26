"""Exercise both SQL queries offline and prove that bad inputs stop a refresh."""
import csv
from io import BytesIO
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import quality
import refresh


class RefreshTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in ("analysis.sql", "benchmark.sql"):
            shutil.copyfile(refresh.ROOT / name, self.root / name)
        # Synthetic history spans a leap February and both sides of the opening.
        self.records = []
        for i, month in enumerate(quality.history("2026-10")):
            for vector, value in [(quality.ONTARIO, 1100), (quality.OTHER, 300 + i),
                                  ("v1296947208", 100), ("v1296946653", 100),
                                  ("v1296946668", 80), (quality.BRIDGE, 40)]:
                if vector == quality.BRIDGE and month < "2026-07":
                    continue
                self.records.append(dict(REF_DATE=month, VECTOR=vector, VALUE=str(value), SYMBOL=""))

    def run_query(self):
        with (self.root / refresh.DATA).open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["REF_DATE", "VECTOR", "VALUE", "SYMBOL"])
            writer.writeheader()
            writer.writerows(self.records)
        with patch.object(refresh, "ROOT", self.root):
            return refresh.query(self.root)

    def test_bridge_boundary_and_weighted_average(self):
        rows, _, _, _, groups = self.run_query()
        june, july, august, september, october = rows[-5:]
        self.assertEqual(june["gordie_howe_share_pct"], "")
        self.assertEqual(july["gordie_howe_share_pct"], "10.75")
        self.assertEqual(august["gordie_howe_share_change_pp"], "")
        self.assertEqual(september["gordie_howe_share_change_pp"], "-0.03")
        self.assertEqual(float(october["avg_daily_entries_3m"]), round((373+374+375)/92, 2))
        self.assertEqual(groups["2026-10"]["Fort Erie"]["rank_among_four"], "2")
        self.assertEqual(groups["2026-10"]["Queenston Bridge"]["rank_among_four"], "4")

    def test_raw_counts_before_sql_rounding(self):
        for value in ("40.1", "-1", "NaN", "", "Infinity"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "2026-10"):
                self.records[-1]["VALUE"] = value
                quality.observations(self.records, "2026-10")

    def test_failed_refresh_preserves_previous_release(self):
        self.records[-1]["VALUE"] = "40.1"
        source = self.root / "windsor_source.csv"
        with source.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(self.records[0]))
            writer.writeheader()
            writer.writerows(self.records)
        for name in ("monthly.csv", "benchmark.csv", "chart.png", "benchmark.png", "README.md"):
            (self.root / name).write_bytes(b"previous")
        original = {p: p.read_bytes() for p in self.root.iterdir()}
        with (patch.object(refresh, "ROOT", self.root), patch.object(refresh, "SNAPSHOT", source),
              patch("sys.argv", ["refresh.py", "--snapshot"]),
              self.assertRaisesRegex(ValueError, "whole count")):
            refresh.main()
        self.assertEqual(original, {p: p.read_bytes() for p in self.root.iterdir()})

    def test_bulk_download_fallback(self):
        archive = BytesIO()
        with ZipFile(archive, "w") as z:
            z.writestr(refresh.DATA, b"test data")
        archive.seek(0)
        with patch("urllib.request.urlopen", side_effect=[TimeoutError("test timeout"), archive]) as get:
            refresh.download(self.root)
        self.assertEqual([call.args[0].full_url for call in get.call_args_list], [refresh.API, refresh.URL])
        self.assertEqual((self.root / refresh.DATA).read_bytes(), b"test data")

    def test_duplicate_and_gap_in_lookback_year(self):
        for records in (self.records + self.records[:1], self.records[1:],
                        [r for r in self.records if r["REF_DATE"] != "2024-02"]):
            with self.assertRaisesRegex(ValueError, "Duplicate|Missing"):
                quality.observations(records, "2026-10")

    def test_missing_bridge_after_opening(self):
        self.records.pop()
        with self.assertRaisesRegex(ValueError, "Missing"):
            self.run_query()

    def test_impossible_provincial_total(self):
        self.records[-6]["VALUE"] = "400"  # Windsor alone fits, the four locations do not.
        with self.assertRaisesRegex(ValueError, "exceed the Ontario total"):
            self.run_query()

    def test_older_release(self):
        published = self.root / "monthly.csv"
        published.write_text("month\n2026-11\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "older"):
            self.run_query()
        self.assertEqual(published.read_text(encoding="utf-8"), "month\n2026-11\n")

    def test_matching_but_incorrect_growth_rates(self):
        rows, _, _, _, groups = self.run_query()
        rows[-1]["total_yoy_change_pct"] = groups["2026-10"]["Windsor"]["yoy_change_pct"] = "0"
        with self.assertRaisesRegex(ValueError, "total_yoy_change_pct"):
            quality.validate(self.records, rows, groups)

    def test_same_month_revision_and_preliminary_flags(self):
        (self.root / "monthly.csv").write_text("month\n2026-10\n", encoding="utf-8")
        self.records[-1].update(VALUE="45.0", SYMBOL="p")
        rows, _, _, _, groups = self.run_query()
        self.assertEqual(rows[-1]["windsor_total_entries"], "380")
        self.assertEqual(rows[-1]["preliminary"], "true")
        self.assertEqual(groups["2026-10"]["Ontario excluding Windsor"]["preliminary"], "true")
        self.assertEqual(groups["2026-10"]["Ontario"]["preliminary"], "false")
        self.records[-1]["SYMBOL"] = ""
        with self.assertRaisesRegex(ValueError, "preliminary"):
            quality.validate(self.records, rows, groups)


class PublishedDataTests(unittest.TestCase):
    def test_saved_extract_reproduces_both_tables(self):
        with tempfile.TemporaryDirectory() as folder:
            shutil.copyfile(refresh.SNAPSHOT, Path(folder) / refresh.DATA)
            _, monthly, _, benchmark, _ = refresh.query(Path(folder))
        for name, data in (("monthly.csv", monthly), ("benchmark.csv", benchmark)):
            with (refresh.ROOT / name).open(encoding="utf-8") as f:
                self.assertEqual(list(csv.DictReader(f)), list(csv.DictReader(data.splitlines())), name)

    def test_power_bi_import_columns(self):
        model = refresh.ROOT / "powerbi" / "Windsor.SemanticModel" / "model.bim"
        tables = {t["name"]: t for t in json.loads(model.read_text(encoding="utf-8"))["model"]["tables"]}
        for name, filename in (("Windsor", "monthly.csv"), ("Ports", "benchmark.csv")):
            table = tables[name]
            query = "\n".join(table["partitions"][0]["source"]["expression"])
            self.assertIn("/main/" + filename, query)
            with (refresh.ROOT / filename).open(encoding="utf-8") as f:
                header = next(csv.reader(f))
            for column in table["columns"]:
                self.assertIn(column["sourceColumn"].lower(), header)
