"""
analysis.py
Primary Programmer: Arianne Denise Sumalinog
Reviewer: Keanna Lois Polvoriza


Answers the project's analytical questions from the merged dataset.


Q1  cumulative_changes()  : wage % change vs CPI % change per region and sector
Q2  cumulative_changes()  : real (inflation-adjusted) wage % change per region
    annual_real_wage()    : yearly average real wage
    yoy_changes()         : year-over-year changes (captures inflation spikes)
Q3  ncr_comparison()      : NCR vs the other regions
Also: detect_patterns(), verify_calculations() (NumPy), benchmark_real_wage()
"""


import time


import numpy as np
import pandas as pd


NCR = "NCR"
# Example comparison set from the proposal: two NCR-adjacent hubs and the lowest-wage region.
# Change this list if the instructor recommends a different selection.
SELECTED_REGIONS = ["III", "IV-A", "BARMM"]


GROUP = ["region_code", "sector"]




def _pct(start, end):
    return (end - start) / start * 100




# --------------------------------------------------
# Q1 and Q2: cumulative change
# --------------------------------------------------


def cumulative_changes(merged: pd.DataFrame) -> pd.DataFrame:
    """
    For each region + sector, compare the first and last month that have
    wage AND CPI available (normally Jan 2018 and Apr 2022).


    The periods actually used are reported in start_period / end_period, so a
    region missing its first month is visible instead of silently skewed.
    """
    usable = merged.dropna(subset=["nominal_wage", "cpi", "real_wage"])
    rows = []


    for (code, sector), g in usable.groupby(GROUP, sort=False):
        g = g.sort_values("period")
        first, last = g.iloc[0], g.iloc[-1]
        rows.append({
            "region_code": code,
            "region": first["region"],
            "sector": sector,
            "start_period": first["period"],
            "end_period": last["period"],
            "wage_start": first["nominal_wage"],
            "wage_end": last["nominal_wage"],
            "cpi_start": first["cpi"],
            "cpi_end": last["cpi"],
            "real_start": first["real_wage"],
            "real_end": last["real_wage"],
            "wage_pct": _pct(first["nominal_wage"], last["nominal_wage"]),
            "cpi_pct": _pct(first["cpi"], last["cpi"]),
            "real_pct": _pct(first["real_wage"], last["real_wage"]),
        })


    out = pd.DataFrame(rows)
    out["gap_pp"] = out["wage_pct"] - out["cpi_pct"]       # percentage-point gap
    out["outpaced_inflation"] = out["wage_pct"] > out["cpi_pct"]
    return out.sort_values(["sector", "real_pct"], ascending=[True, False]).reset_index(drop=True)




def annual_real_wage(merged: pd.DataFrame) -> pd.DataFrame:
    """Average real wage per year (2022 covers Jan-Apr only)."""
    df = merged.assign(year=merged["period"].dt.year)
    return (
        df.groupby(["sector", "region_code", "year"])["real_wage"]
        .mean()
        .unstack("year")
        .reset_index()
    )




def yoy_changes(merged: pd.DataFrame) -> pd.DataFrame:
    """Month-over-same-month-last-year % change for wage, CPI and real wage."""
    df = merged.sort_values(["sector", "region_code", "period"]).copy()
    grouped = df.groupby(GROUP)
    for col, name in [("nominal_wage", "wage_yoy_pct"),
                      ("cpi", "cpi_yoy_pct"),
                      ("real_wage", "real_yoy_pct")]:
        df[name] = (df[col] / grouped[col].shift(12) - 1) * 100
    return df[["region_code", "sector", "period", "wage_yoy_pct", "cpi_yoy_pct", "real_yoy_pct"]]




# --------------------------------------------------
# Q3: NCR vs other regions
# --------------------------------------------------


def ncr_comparison(summary: pd.DataFrame, selected=None) -> pd.DataFrame:
    """
    Compare each non-NCR region with NCR, per sector:
      real_pct_diff_vs_ncr : real change minus NCR's real change (percentage points)
      real_level_vs_ncr_pct: region's final real wage as % of NCR's final real wage
    `selected` marks the regions chosen for the focused comparison.
    """
    selected = SELECTED_REGIONS if selected is None else selected


    ncr = (
        summary[summary["region_code"] == NCR]
        .set_index("sector")[["real_pct", "real_end"]]
        .add_prefix("ncr_")
    )
    out = summary[summary["region_code"] != NCR].merge(
        ncr, left_on="sector", right_index=True, how="left"
    )
    out["real_pct_diff_vs_ncr"] = out["real_pct"] - out["ncr_real_pct"]
    out["real_level_vs_ncr_pct"] = out["real_end"] / out["ncr_real_end"] * 100
    out["selected"] = out["region_code"].isin(selected)
    return out.reset_index(drop=True)




# --------------------------------------------------
# Unusual patterns
# --------------------------------------------------


def detect_patterns(merged: pd.DataFrame) -> dict:
    """
    adjustments : number of wage changes and the longest stretch (months) at one
                  wage level per region + sector (long stretches = wage freezes).
    cpi_spikes  : the five biggest month-over-month jumps in the average regional CPI.
    """
    valid = merged.dropna(subset=["nominal_wage"]).sort_values("period")
    rows = []
    for (code, sector), g in valid.groupby(GROUP):
        changed = g["nominal_wage"].diff().fillna(0).ne(0)
        rows.append({
            "region_code": code,
            "sector": sector,
            "wage_changes": int(changed.sum()),
            "longest_same_wage_months": int(changed.cumsum().value_counts().max()),
        })
    adjustments = pd.DataFrame(rows)


    national = (
        merged.drop_duplicates(["region_code", "period"])
        .groupby("period")["cpi"].mean().sort_index()
    )
    mom = (national / national.shift(1) - 1) * 100
    return {"adjustments": adjustments, "cpi_spikes": mom.nlargest(5)}




# --------------------------------------------------
# Verification with NumPy, and benchmark
# --------------------------------------------------


def verify_calculations(summary: pd.DataFrame, merged: pd.DataFrame) -> dict:
    """Independent NumPy re-computation of the main results. Every value should be True."""
    checks = {}


    ok = merged.dropna(subset=["real_wage"])
    expected = ok["nominal_wage"].to_numpy() / ok["cpi"].to_numpy() * 100
    checks["real_wage_formula"] = bool(np.allclose(ok["real_wage"].to_numpy(), expected))


    # Real growth must equal (1 + wage growth) / (1 + CPI growth) - 1
    lhs = 1 + summary["real_pct"].to_numpy() / 100
    rhs = (1 + summary["wage_pct"].to_numpy() / 100) / (1 + summary["cpi_pct"].to_numpy() / 100)
    checks["real_change_identity"] = bool(np.allclose(lhs, rhs))


    # Re-derive one group's result from its raw series
    row = summary.iloc[0]
    g = ok[(ok["region_code"] == row["region_code"]) & (ok["sector"] == row["sector"])]
    g = g.sort_values("period")
    real = g["real_wage"].to_numpy()
    checks["spot_check_real_pct"] = bool(np.isclose((real[-1] / real[0] - 1) * 100, row["real_pct"]))


    checks["no_infinite_values"] = bool(np.isfinite(summary.select_dtypes("number").to_numpy()).all())
    return checks




def benchmark_real_wage(merged: pd.DataFrame, repeats: int = 3) -> pd.DataFrame:
    """Time three ways to compute real wage and confirm they give identical results."""
    wage, cpi = merged["nominal_wage"], merged["cpi"]
    methods = {
        "pandas vectorized": lambda: (wage / cpi * 100).to_numpy(),
        "numpy arrays": lambda: wage.to_numpy() / cpi.to_numpy() * 100,
        "row-wise apply": lambda: merged.apply(
            lambda r: r["nominal_wage"] / r["cpi"] * 100, axis=1).to_numpy(),
    }


    results, reference, rows = {}, None, []
    for name, func in methods.items():
        best = float("inf")
        for _ in range(repeats):
            t0 = time.perf_counter()
            results[name] = func()
            best = min(best, time.perf_counter() - t0)
        if reference is None:
            reference = results[name]
        rows.append({
            "method": name,
            "best_seconds": best,
            "same_as_vectorized": bool(np.allclose(results[name], reference, equal_nan=True)),
        })
    return pd.DataFrame(rows)




# --------------------------------------------------
# Master function
# --------------------------------------------------


def run_analysis(merged: pd.DataFrame, selected=None) -> dict:
    """Run all analyses and return their results in one dictionary."""
    print("\n--- STARTING ANALYSIS ---")
    summary = cumulative_changes(merged)
    result = {
        "summary": summary,
        "annual": annual_real_wage(merged),
        "yoy": yoy_changes(merged),
        "ncr": ncr_comparison(summary, selected),
        **detect_patterns(merged),
        "checks": verify_calculations(summary, merged),
        "benchmark": benchmark_real_wage(merged),
    }
    failed = [k for k, v in result["checks"].items() if not v]
    print(f"[ANALYSIS] Verification: {'ALL PASSED' if not failed else 'FAILED -> ' + str(failed)}")
    print("--- ANALYSIS COMPLETE ---\n")
    return result



