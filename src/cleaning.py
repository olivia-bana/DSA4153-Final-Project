"""
cleaning.py
Primary Programmer: Princess Kassy Mercado
Reviewer: Rianne Rose Mendoza

Turns the validated raw CPI and Minimum Wage datasets into tidy (long) tables
that the Integration step can merge on  region_code + period.

Outputs
-------
cpi_clean  : region, region_code, period, cpi, cpi_interpolated
wage_clean : region, region_code, sector, period, nominal_wage, wage_missing
"""

from pathlib import Path
import logging

import numpy as np
import pandas as pd

from .validation import (
    EXPECTED_MONTHS,
    CPI_REGIONS,
    WAGE_REGIONS,
    WAGE_SECTORS,
    validate_all_datasets,
)

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "Outputs" / "cleaned"

ALL_ITEMS = "0 - ALL ITEMS"

# Fixed month lookup so parsing never depends on the computer's locale
MONTHS = {m: i for i, m in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
     "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], start=1)}

# Standard region naming: wage code (IV-A, IV-B, CARAGA...) <-> CPI name.
# Both lists are in the same order (NCR, CAR, I, II, III, IV-A, IV-B/MIMAROPA, ...).
assert len(WAGE_REGIONS) == len(CPI_REGIONS) == 17
CODE_TO_REGION = dict(zip(WAGE_REGIONS, CPI_REGIONS))
REGION_TO_CODE = {v: k for k, v in CODE_TO_REGION.items()}


# --------------------------------------------------
# Helpers
# --------------------------------------------------

def _norm(value) -> str:
    """Uppercase and collapse whitespace so label matching is forgiving."""
    return " ".join(str(value).upper().split())


def _to_number(series: pd.Series) -> pd.Series:
    """Text -> float. '..', '', '-', 'n/a', and other junk become NaN."""
    text = (
        series.astype("string")
        .str.strip()
        .str.replace(",", "", regex=False)
        .str.replace("₱", "", regex=False)
    )
    return pd.to_numeric(text, errors="coerce").astype("float64")


def _make_period(year, month_text):
    """(2018, 'Jan') -> Period('2018-01'); returns None if not a valid month."""
    year = pd.to_numeric(year, errors="coerce")
    month = MONTHS.get(str(month_text).strip()[:3].upper())
    if pd.isna(year) or month is None:
        return None
    return pd.Period(year=int(year), month=month, freq="M")


def _get_wage_frame(wage_raw) -> pd.DataFrame:
    """Accept a DataFrame or a {sheet: DataFrame} dict and return one sheet."""
    if isinstance(wage_raw, pd.DataFrame):
        return wage_raw
    if isinstance(wage_raw, dict) and wage_raw:
        sector_keys = {_norm(s) for s in WAGE_SECTORS}
        for name, sheet in wage_raw.items():
            if sheet.iloc[:, 0].map(_norm).isin(sector_keys).any():
                return sheet
        raise ValueError("No sheet in the wage workbook contains the sector labels.")
    raise ValueError("Wage dataset is empty or invalid.")


def _fill_short_gaps(series: pd.Series, limit: int) -> pd.Series:
    """Interpolate only gaps of <= `limit` months that sit between known values."""
    is_na = series.isna()
    run_id = (is_na != is_na.shift()).cumsum()
    run_len = is_na.groupby(run_id).transform("sum")
    filled = series.interpolate(limit_area="inside")
    return filled.where(~(is_na & (run_len > limit)), series)


# --------------------------------------------------
# 1. CPI CLEANING
# --------------------------------------------------

def clean_cpi_data(cpi_raw: pd.DataFrame, interpolate_limit: int = 2):
    """
    Keep regional 'All Items' CPI for Jan 2018 - Apr 2022 in long format.

    Missing values ('..') are converted to NaN. Gaps of up to `interpolate_limit`
    months *between* known values are linearly interpolated and flagged in
    `cpi_interpolated`; longer gaps and gaps at the start/end stay NaN.
    """
    if "Geolocation" not in cpi_raw.columns:
        raise ValueError(
            "CPI data has no 'Geolocation' column - the title row was probably not skipped."
        )

    geo = cpi_raw["Geolocation"].astype(str).str.lstrip(".").str.strip()
    commodity = cpi_raw["Commodity Description"].map(_norm)

    target = cpi_raw.loc[geo.isin(CPI_REGIONS) & commodity.eq(ALL_ITEMS)].copy()
    target["region"] = geo.loc[target.index]
    dupes = int(target["region"].duplicated().sum())
    target = target.drop_duplicates(subset="region", keep="first")

    # Map "2018 Jan"-style columns to periods inside the study window
    period_cols = {}
    for col in cpi_raw.columns:
        parts = str(col).split()
        if len(parts) == 2:
            period = _make_period(parts[0], parts[1])
            if period is not None and period in EXPECTED_MONTHS:
                period_cols[col] = period

    long = target.melt(
        id_vars="region", value_vars=list(period_cols), var_name="col", value_name="raw"
    )
    long["period"] = long["col"].map(period_cols)
    long["cpi"] = _to_number(long["raw"])
    long = long.sort_values(["region", "period"]).reset_index(drop=True)

    was_missing = long["cpi"].isna()
    long["cpi"] = long.groupby("region")["cpi"].transform(
        lambda s: _fill_short_gaps(s, interpolate_limit)
    )
    long["cpi_interpolated"] = was_missing & long["cpi"].notna()

    long["region_code"] = long["region"].map(REGION_TO_CODE)
    clean = long[["region", "region_code", "period", "cpi", "cpi_interpolated"]]

    report = {
        "rows": len(clean),
        "regions": clean["region"].nunique(),
        "months": clean["period"].nunique(),
        "duplicate_regions_dropped": dupes,
        "missing_before": int(was_missing.sum()),
        "interpolated": int(clean["cpi_interpolated"].sum()),
        "still_missing": int(clean["cpi"].isna().sum()),
    }
    return clean, report


# --------------------------------------------------
# 2. WAGE CLEANING
# --------------------------------------------------

def clean_wage_data(wage_raw, ffill_wages: bool = False):
    """
    Reshape all three sector blocks (non-agriculture, agriculture plantation,
    agriculture non-plantation) into one long table for Jan 2018 - Apr 2022.

    ffill_wages=False leaves unreported months as NaN (safest default).
    ffill_wages=True carries the last reported wage forward within each
    region+sector, flagged in `wage_missing`; document this choice if you use it.
    """
    df = _get_wage_frame(wage_raw)
    labels = df.iloc[:, 0].map(_norm)

    sector_keys = {_norm(s): s for s in WAGE_SECTORS}
    region_keys = {_norm(c): c for c in WAGE_REGIONS}

    starts = [(i, sector_keys[lab]) for i, lab in enumerate(labels) if lab in sector_keys]
    if len(starts) != len(WAGE_SECTORS):
        raise ValueError(
            f"Expected {len(WAGE_SECTORS)} sector blocks, found {len(starts)}. "
            f"Labels seen: {[s for _, s in starts]}"
        )

    pieces = []
    duplicate_regions = 0

    for k, (start, sector) in enumerate(starts):
        end = starts[k + 1][0] if k + 1 < len(starts) else len(df)
        block = df.iloc[start:end].reset_index(drop=True)
        block_labels = block.iloc[:, 0].map(_norm)

        header = np.flatnonzero(block_labels.eq("REGION").to_numpy())
        if len(header) != 1:
            raise ValueError(f"Could not find the single 'REGION' header row in {sector}.")
        h = header[0]

        years = pd.to_numeric(block.iloc[h, 1:], errors="coerce").ffill()
        months = block.iloc[h + 1, 1:]

        period_cols = {}
        for col in years.index:
            period = _make_period(years[col], months[col])
            if period is not None and period in EXPECTED_MONTHS:
                period_cols[col] = period

        # Region rows sit below the two header rows
        is_region = block_labels.isin(region_keys) & (block.index > h + 1)
        records = block.loc[is_region, [block.columns[0], *period_cols]].copy()
        records.columns = ["label", *period_cols]
        records["region_code"] = records["label"].map(lambda s: region_keys[_norm(s)])
        duplicate_regions += int(records["region_code"].duplicated().sum())
        records = records.drop_duplicates(subset="region_code", keep="first")

        long = records.melt(
            id_vars="region_code",
            value_vars=list(period_cols),
            var_name="col",
            value_name="raw",
        )
        long["period"] = long["col"].map(period_cols)
        long["nominal_wage"] = _to_number(long["raw"])
        long["sector"] = sector
        pieces.append(long[["region_code", "sector", "period", "nominal_wage"]])

    wage = pd.concat(pieces, ignore_index=True)
    wage = wage.sort_values(["sector", "region_code", "period"]).reset_index(drop=True)

    # Wages must be positive; anything else is treated as missing, not silently kept
    bad = wage["nominal_wage"].le(0)
    if bad.any():
        logger.warning("%d non-positive wage values set to NaN.", int(bad.sum()))
        wage.loc[bad, "nominal_wage"] = np.nan

    wage["wage_missing"] = wage["nominal_wage"].isna()
    still_missing_flag = wage["wage_missing"].copy()
    if ffill_wages:
        wage["nominal_wage"] = wage.groupby(["sector", "region_code"])["nominal_wage"].ffill()

    wage["region"] = wage["region_code"].map(CODE_TO_REGION)
    wage = wage[["region", "region_code", "sector", "period", "nominal_wage", "wage_missing"]]

    report = {
        "rows": len(wage),
        "sectors": wage["sector"].nunique(),
        "regions": wage["region_code"].nunique(),
        "months": wage["period"].nunique(),
        "duplicate_regions_dropped": duplicate_regions,
        "missing_before": int(still_missing_flag.sum()),
        "still_missing": int(wage["nominal_wage"].isna().sum()),
    }
    return wage, report


# --------------------------------------------------
# 3. MASTER FUNCTION AND OUTPUT
# --------------------------------------------------

def save_clean_data(cpi_clean, wage_clean, out_dir: Path = OUTPUT_DIR) -> None:
    """Write cleaned tables to CSV so teammates can inspect them."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cpi_clean.assign(period=cpi_clean["period"].astype(str)).to_csv(
        out_dir / "cpi_clean.csv", index=False)
    wage_clean.assign(period=wage_clean["period"].astype(str)).to_csv(
        out_dir / "wage_clean.csv", index=False)
    print(f"[CLEANING] Saved cleaned files to {out_dir}")


def clean_all_datasets(validated=None, save: bool = True) -> dict:
    """Master cleaning entry point called by main.py."""
    print("\n--- STARTING DATA CLEANING ---")

    if validated is None:
        validated = validate_all_datasets()

    cpi_clean, cpi_report = clean_cpi_data(validated["cpi_raw"])
    wage_clean, wage_report = clean_wage_data(validated["wage_raw"])

    print(f"[CLEANING] CPI:  {cpi_report}")
    print(f"[CLEANING] Wage: {wage_report}")

    if save:
        save_clean_data(cpi_clean, wage_clean)

    print("--- DATA CLEANING COMPLETE ---\n")
    return {
        "cpi_clean": cpi_clean,
        "wage_clean": wage_clean,
        "cleaning_report": {"cpi": cpi_report, "wage": wage_report},
    }


if __name__ == "__main__":
    # Run from the project root:  python -m src.cleaning
    result = clean_all_datasets()
    print(result["cpi_clean"].head())
    print(result["wage_clean"].head())
