"""
testing.py
Primary Programmer: Princess Kassy Mercado
Reviewer: Olivia Patricia Jovita Baña

Automated tests for validation helpers, cleaning, integration, analysis,
visualization and the full pipeline, using small synthetic datasets.

Run from the project root:
    python -m unittest discover -s tests -v
(or `python -m pytest tests -v` if pytest is installed)
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")          # no pop-up windows during tests
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd

from src.validation import (
    CPI_REGIONS, WAGE_REGIONS, WAGE_SECTORS, check_numeric_quality,
)
from src.cleaning import clean_cpi_data, clean_wage_data
from src.integration import integrate_datasets
from src.analysis import (
    cumulative_changes, ncr_comparison, detect_patterns,
    verify_calculations, benchmark_real_wage,
)
from src.visualization import generate_all_figures
from main import run_pipeline

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
WAGE_PERIODS = [(y, m) for y in range(2017, 2023) for m in range(1, 13)]


# --------------------------------------------------
# Synthetic raw data builders
# --------------------------------------------------

def make_raw_cpi(overrides=None):
    """Raw CPI as acquisition returns it (all text). cpi = 100 + i + 0.5 * month_index."""
    overrides = overrides or {}
    months = [(y, m) for y in range(2018, 2023) for m in range(1, 13)]
    cols = ["Geolocation", "Commodity Description"] + [f"{y} {MONTH_NAMES[m-1]}" for y, m in months]
    rows = [["PHILIPPINES", "0 - ALL ITEMS"] + ["100"] * len(months)]
    for i, region in enumerate(CPI_REGIONS):
        values = [str(overrides.get((region, f"{y}-{m:02d}"), 100 + i + 0.5 * j))
                  for j, (y, m) in enumerate(months)]
        rows.append([".." + region, "0 - ALL ITEMS"] + values)
        rows.append([".." + region, "1 - FOOD"] + values)
    return pd.DataFrame(rows, columns=cols)


def make_raw_wage(overrides=None):
    """Raw wage sheet (header=None layout). Wage steps up by 5 each calendar year."""
    overrides = overrides or {}
    rows = []
    for k, sector in enumerate(WAGE_SECTORS):
        base = 300 - 50 * k
        years = ["REGION"] + [y if m == 1 else np.nan for y, m in WAGE_PERIODS]
        months = [np.nan] + [MONTH_NAMES[m - 1] for _, m in WAGE_PERIODS]
        rows += [[sector] + [np.nan] * len(WAGE_PERIODS), years, months]
        for i, code in enumerate(WAGE_REGIONS):
            vals = [overrides.get((sector, code, f"{y}-{m:02d}"), base + 10 * i + 5 * (j // 12))
                    for j, (y, m) in enumerate(WAGE_PERIODS)]
            rows.append([code] + vals)
        rows.append([np.nan] * (len(WAGE_PERIODS) + 1))
    return pd.DataFrame(rows)


def clean_pair(cpi_overrides=None, wage_overrides=None):
    cpi, _ = clean_cpi_data(make_raw_cpi(cpi_overrides))
    wage, _ = clean_wage_data(make_raw_wage(wage_overrides))
    return cpi, wage


# --------------------------------------------------
# Tests
# --------------------------------------------------

class TestValidationHelpers(unittest.TestCase):
    def test_numeric_quality_counts(self):
        df = pd.DataFrame({"a": ["1", "..", "abc"], "b": ["0", "-5", "7"]})
        q = check_numeric_quality(df)
        self.assertEqual(q, {"missing": 1, "invalid": 1, "non_positive": 2})


class TestCleaning(unittest.TestCase):
    def test_shapes(self):
        cpi, wage = clean_pair()
        self.assertEqual(len(cpi), 17 * 52)
        self.assertEqual(len(wage), 3 * 17 * 52)
        self.assertEqual(wage["sector"].nunique(), 3)

    def test_region_mapping_iv_b_is_mimaropa(self):
        _, wage = clean_pair()
        self.assertEqual(wage.loc[wage["region_code"] == "IV-B", "region"].iloc[0], "MIMAROPA Region")

    def test_short_cpi_gap_is_interpolated_and_flagged(self):
        region = CPI_REGIONS[0]
        cpi, _ = clean_pair(cpi_overrides={(region, "2019-05"): ".."})
        row = cpi[(cpi["region"] == region) & (cpi["period"] == pd.Period("2019-05"))].iloc[0]
        self.assertTrue(row["cpi_interpolated"])
        self.assertAlmostEqual(row["cpi"], 100 + 0.5 * 16)          # 2019-05 is month index 16

    def test_long_cpi_gap_is_not_filled(self):
        region = CPI_REGIONS[1]
        gap = {(region, f"2019-0{m}"): ".." for m in (3, 4, 5)}      # 3 months > limit of 2
        cpi, _ = clean_pair(cpi_overrides=gap)
        sub = cpi[(cpi["region"] == region) & cpi["period"].between(pd.Period("2019-03"), pd.Period("2019-05"))]
        self.assertEqual(int(sub["cpi"].isna().sum()), 3)

    def test_bad_wage_values_become_nan(self):
        sector = WAGE_SECTORS[0]
        _, wage = clean_pair(wage_overrides={
            (sector, "NCR", "2019-02"): "n/a",
            (sector, "NCR", "2019-03"): 0,
        })
        sub = wage[(wage["region_code"] == "NCR") & (wage["sector"] == sector)
                   & wage["period"].isin([pd.Period("2019-02"), pd.Period("2019-03")])]
        self.assertTrue(sub["nominal_wage"].isna().all())
        self.assertTrue(sub["wage_missing"].all())

    def test_ffill_option_fills_missing_wage(self):
        sector = WAGE_SECTORS[0]
        raw = make_raw_wage({(sector, "NCR", "2019-02"): "n/a"})
        wage, _ = clean_wage_data(raw, ffill_wages=True)
        row = wage[(wage["region_code"] == "NCR") & (wage["sector"] == sector)
                   & (wage["period"] == pd.Period("2019-02"))].iloc[0]
        self.assertFalse(pd.isna(row["nominal_wage"]))
        self.assertTrue(row["wage_missing"])                         # still flagged as originally missing

    def test_duplicate_region_row_is_dropped(self):
        raw = make_raw_wage()
        dup = raw[raw[0] == "NCR"].iloc[[0]]
        raw = pd.concat([raw, dup], ignore_index=True)
        wage, report = clean_wage_data(raw)
        self.assertEqual(len(wage), 3 * 17 * 52)

    def test_missing_sector_raises(self):
        raw = make_raw_wage()
        raw = raw[raw[0] != WAGE_SECTORS[2]]
        with self.assertRaises(ValueError):
            clean_wage_data(raw)


class TestIntegration(unittest.TestCase):
    def test_row_count_preserved_and_formula(self):
        cpi, wage = clean_pair()
        merged, report = integrate_datasets(cpi, wage)
        self.assertEqual(len(merged), len(wage))
        self.assertEqual(report["wage_rows_without_cpi"], 0)
        np.testing.assert_allclose(merged["real_wage"], merged["nominal_wage"] / merged["cpi"] * 100)

    def test_duplicate_cpi_keys_raise(self):
        cpi, wage = clean_pair()
        with self.assertRaises(ValueError):
            integrate_datasets(pd.concat([cpi, cpi.iloc[[0]]]), wage)

    def test_missing_cpi_gives_nan_real_wage(self):
        cpi, wage = clean_pair()
        cpi = cpi[~((cpi["region_code"] == "NCR") & (cpi["period"] == pd.Period("2020-06")))]
        merged, report = integrate_datasets(cpi, wage)
        self.assertEqual(report["wage_rows_without_cpi"], 3)         # one per sector
        self.assertEqual(int(merged["real_wage"].isna().sum()), 3)

    def test_missing_columns_raise(self):
        cpi, wage = clean_pair()
        with self.assertRaises(ValueError):
            integrate_datasets(cpi.drop(columns="cpi"), wage)


class TestAnalysis(unittest.TestCase):
    def setUp(self):
        cpi, wage = clean_pair()
        self.merged, _ = integrate_datasets(cpi, wage)
        self.summary = cumulative_changes(self.merged)

    def test_ncr_non_agriculture_hand_calculation(self):
        row = self.summary[(self.summary["region_code"] == "NCR")
                           & (self.summary["sector"] == WAGE_SECTORS[0])].iloc[0]
        # wage: 305 (Jan 2018) -> 325 (Apr 2022); CPI: 100 -> 125.5
        self.assertAlmostEqual(row["wage_pct"], (325 - 305) / 305 * 100)
        self.assertAlmostEqual(row["cpi_pct"], 25.5)
        self.assertAlmostEqual(row["real_pct"], ((325 / 125.5) / (305 / 100) - 1) * 100)
        self.assertEqual(row["start_period"], pd.Period("2018-01"))
        self.assertEqual(row["end_period"], pd.Period("2022-04"))

    def test_verification_checks_all_pass(self):
        self.assertTrue(all(verify_calculations(self.summary, self.merged).values()))

    def test_ncr_comparison_excludes_ncr_and_marks_selected(self):
        comp = ncr_comparison(self.summary, ["III"])
        self.assertNotIn("NCR", comp["region_code"].values)
        self.assertTrue(comp.loc[comp["region_code"] == "III", "selected"].all())
        self.assertFalse(comp.loc[comp["region_code"] == "V", "selected"].any())

    def test_wage_freeze_detection(self):
        p = detect_patterns(self.merged)["adjustments"]
        row = p[(p["region_code"] == "NCR") & (p["sector"] == WAGE_SECTORS[0])].iloc[0]
        self.assertEqual(row["wage_changes"], 4)                     # raises in 2019, 2020, 2021, 2022
        self.assertEqual(row["longest_same_wage_months"], 12)

    def test_benchmark_methods_agree(self):
        bench = benchmark_real_wage(self.merged, repeats=1)
        self.assertEqual(len(bench), 3)
        self.assertTrue(bench["same_as_vectorized"].all())

    def test_group_with_no_data_is_left_out_not_crashing(self):
        merged = self.merged.copy()
        mask = (merged["region_code"] == "BARMM") & (merged["sector"] == WAGE_SECTORS[1])
        merged.loc[mask, "nominal_wage"] = np.nan
        merged["real_wage"] = merged["nominal_wage"] / merged["cpi"] * 100
        summary = cumulative_changes(merged)
        self.assertEqual(len(summary), 3 * 17 - 1)


class TestVisualizationAndPipeline(unittest.TestCase):
    def test_figures_are_created(self):
        cpi, wage = clean_pair()
        merged, _ = integrate_datasets(cpi, wage)
        summary = cumulative_changes(merged)
        with tempfile.TemporaryDirectory() as tmp:
            paths = generate_all_figures(summary, merged, ["III", "BARMM"], out_dir=Path(tmp))
            self.assertEqual(len(paths), 4)
            for p in paths:
                self.assertGreater(Path(p).stat().st_size, 1000)

    def test_full_pipeline_on_synthetic_raw_data(self):
        result = run_pipeline(
            datasets={"cpi_raw": make_raw_cpi(), "wage_raw": make_raw_wage()},
            make_plots=False, save=False,
        )
        self.assertEqual(len(result["merged"]), 3 * 17 * 52)
        self.assertEqual(len(result["analysis"]["summary"]), 3 * 17)
        self.assertTrue(all(result["analysis"]["checks"].values()))


if __name__ == "__main__":
    unittest.main()
