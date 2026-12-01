"""
validation.py
Primary Programmer: Olivia Patricia Jovita Baña
Reviewer: Princess Kassy Mercado

Validates the structure, coverage, and quality
of the raw CPI and Minimum Wage datasets.
"""

import pandas as pd
import numpy as np
import logging

from .acquisition import (
    acquire_all_datasets,
    _find_file,
    _read_tabular_file
)

logger = logging.getLogger(__name__)

EXPECTED_MONTHS = pd.period_range(
    "2018-01", "2022-04", freq="M"
)

CPI_COLUMNS = [
    "Geolocation",
    "Commodity Description"
]

CPI_REGIONS = [
    "National Capital Region (NCR)",
    "Cordillera Administrative Region (CAR)",
    "Region I (Ilocos Region)",
    "Region II (Cagayan Valley)",
    "Region III (Central Luzon)",
    "Region IV-A (CALABARZON)",
    "MIMAROPA Region",
    "Region V (Bicol Region)",
    "Region VI (Western Visayas)",
    "Region VII (Central Visayas)",
    "Region VIII (Eastern Visayas)",
    "Region IX (Zamboanga Peninsula)",
    "Region X (Northern Mindanao)",
    "Region XI (Davao Region)",
    "Region XII (SOCCSKSARGEN)",
    "Region XIII (Caraga)",
    "Bangsamoro Autonomous Region in Muslim Mindanao (BARMM)"
]

WAGE_REGIONS = [
    "NCR", "CAR", "I", "II", "III",
    "IV-A", "IV-B", "V", "VI", "VII",
    "VIII", "IX", "X", "XI", "XII",
    "CARAGA", "BARMM"
]

WAGE_SECTORS = [
    "NON - AGRICULTURE",
    "AGRICULTURE (Plantation)",
    "AGRICULTURE (Non Plantation)"
]


# --------------------------------------------------
# 1. CPI ACQUISITION FALLBACK
# --------------------------------------------------

def prepare_cpi_data(df):
    """Reload CPI data if acquisition includes the title row."""

    if df.shape[1] == 1 and not df.empty:

        logger.warning(
            "CPI header was incorrectly loaded. "
            "Reloading with skiprows=1."
        )

        filepath = _find_file("Consumer Price Index*")

        df = _read_tabular_file(
            filepath,
            skiprows=1,
            dtype=str,
            keep_default_na=False
        )

    return df


# --------------------------------------------------
# 2. NUMERIC DATA QUALITY CHECK
# --------------------------------------------------

def check_numeric_quality(values):
    """Count missing, invalid, and non-positive values."""

    text = values.astype("string").apply(
        lambda col: col.str.strip()
    )

    missing = text.isna() | text.isin(["", ".."])

    numeric = text.apply(
        pd.to_numeric, errors="coerce"
    )

    array = numeric.to_numpy(
        dtype=float, na_value=np.nan
    )

    missing_array = missing.to_numpy(dtype=bool)

    invalid = ~np.isfinite(array) & ~missing_array

    non_positive = np.isfinite(array) & (array <= 0)

    return {
        "missing": int(missing_array.sum()),
        "invalid": int(invalid.sum()),
        "non_positive": int(non_positive.sum())
    }


# --------------------------------------------------
# 3. CPI VALIDATION
# --------------------------------------------------

def validate_cpi_data(df):
    """Validate CPI structure, regions, periods, and values."""

    print("\n--- CPI VALIDATION ---")

    if not isinstance(df, pd.DataFrame) or df.empty:
        raise ValueError("CPI dataset is empty or invalid.")

    # Required fields
    missing_columns = [
        col for col in CPI_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing CPI columns: {missing_columns}"
        )

    # Required monthly periods
    expected_columns = [
        period.strftime("%Y %b")
        for period in EXPECTED_MONTHS
    ]

    missing_periods = [
        col for col in expected_columns
        if col not in df.columns
    ]

    if missing_periods:
        raise ValueError(
            f"Missing CPI periods: {missing_periods}"
        )

    # Raw dataset quality
    raw_quality = check_numeric_quality(
        df[expected_columns]
    )

    print(f"Total rows: {len(df)}")
    print(f"Total columns: {len(df.columns)}")
    print(f"Required months: {len(expected_columns)}")
    print(f"Raw missing values: {raw_quality['missing']}")
    print(f"Raw invalid values: {raw_quality['invalid']}")
    print(f"Duplicate rows: {df.duplicated().sum()}")

    # Select regional All Items CPI for validation only
    region_names = (
        df["Geolocation"]
        .astype(str)
        .str.strip()
        .str.lstrip(".")
        .str.strip()
    )

    commodity = (
        df["Commodity Description"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    target = df.loc[
        region_names.isin(CPI_REGIONS)
        & commodity.eq("0 - ALL ITEMS")
    ].copy()

    target["Region"] = region_names.loc[target.index]

    # Regional coverage
    missing_regions = sorted(
        set(CPI_REGIONS) - set(target["Region"])
    )

    if missing_regions:
        raise ValueError(
            f"Missing CPI regions: {missing_regions}"
        )

    if target["Region"].duplicated().any():
        raise ValueError("Duplicate regional CPI records.")

    # Target data quality
    quality = check_numeric_quality(
        target[expected_columns]
    )

    print(f"Target regions: {target['Region'].nunique()}/17")
    print(f"Target missing values: {quality['missing']}")
    print(f"Target invalid values: {quality['invalid']}")
    print(f"Non-positive CPI values: {quality['non_positive']}")

    if any(quality.values()):
        logger.warning(
            "Target CPI data contains quality issues "
            "requiring cleaning."
        )

    print("[PASS] CPI structure and coverage validated.")

    return quality


# --------------------------------------------------
# 4. MINIMUM WAGE VALIDATION
# --------------------------------------------------

def validate_wage_data(df):
    """Validate all three minimum wage sector blocks."""

    print("\n--- MINIMUM WAGE VALIDATION ---")

    if not isinstance(df, pd.DataFrame) or df.empty:
        raise ValueError("Wage dataset is empty or invalid.")

    labels = df.iloc[:, 0].astype(str).str.strip()

    print(f"Total rows: {len(df)}")
    print(f"Total columns: {len(df.columns)}")

    results = {}

    for sector in WAGE_SECTORS:

        print(f"\nSector: {sector}")

        # Locate the sector
        positions = np.flatnonzero(
            labels.eq(sector).to_numpy()
        )

        if len(positions) != 1:
            raise ValueError(
                f"Missing or duplicate sector: {sector}"
            )

        start = positions[0]

        # Locate the next sector or end of dataset
        next_sectors = np.flatnonzero(
            labels.isin(WAGE_SECTORS).to_numpy()
        )

        next_sectors = next_sectors[next_sectors > start]

        end = (
            next_sectors[0]
            if len(next_sectors)
            else len(df)
        )

        block = df.iloc[start:end].reset_index(drop=True)

        block_labels = (
            block.iloc[:, 0].astype(str).str.strip()
        )

        # Locate year and month headers
        header_positions = np.flatnonzero(
            block_labels.eq("REGION").to_numpy()
        )

        if len(header_positions) != 1:
            raise ValueError(
                f"Invalid year header in {sector}"
            )

        header = header_positions[0]

        years = block.iloc[header, 1:].ffill()
        months = block.iloc[header + 1, 1:]

        # Identify columns within the study period
        period_columns = {}

        for col in years.index:

            year = pd.to_numeric(
                years[col], errors="coerce"
            )

            if pd.isna(year):
                continue

            month = str(months[col]).strip()[:3]

            date = pd.to_datetime(
                f"{int(year)} {month}",
                format="%Y %b",
                errors="coerce"
            )

            if pd.isna(date):
                continue

            period = date.to_period("M")

            if period in EXPECTED_MONTHS:

                if period in period_columns:
                    raise ValueError(
                        f"Duplicate period in {sector}: {period}"
                    )

                period_columns[period] = col

        missing_periods = sorted(
            set(EXPECTED_MONTHS) - set(period_columns)
        )

        if missing_periods:
            raise ValueError(
                f"Missing wage periods in {sector}: "
                f"{missing_periods}"
            )

        # Select regional wage records
        records = block.loc[
            block_labels.isin(WAGE_REGIONS)
        ]

        regions = (
            records.iloc[:, 0].astype(str).str.strip()
        )

        missing_regions = sorted(
            set(WAGE_REGIONS) - set(regions)
        )

        if missing_regions:
            raise ValueError(
                f"Missing regions in {sector}: "
                f"{missing_regions}"
            )

        if regions.duplicated().any():
            raise ValueError(
                f"Duplicate regions in {sector}"
            )

        # Check wage values within the study period
        selected_columns = [
            period_columns[period]
            for period in EXPECTED_MONTHS
        ]

        quality = check_numeric_quality(
            records[selected_columns]
        )

        results[sector] = quality

        print(f"Regions: {regions.nunique()}/17")
        print(f"Required months: {len(period_columns)}/52")
        print(f"Missing values: {quality['missing']}")
        print(f"Invalid values: {quality['invalid']}")
        print(f"Non-positive wages: {quality['non_positive']}")

        if any(quality.values()):
            logger.warning(
                f"{sector} contains data quality issues "
                "requiring cleaning."
            )

        print(f"[PASS] {sector} structure validated.")

    print("\n[PASS] All three wage sectors validated.")

    return results


# --------------------------------------------------
# 5. MASTER VALIDATION FUNCTION
# --------------------------------------------------

def validate_all_datasets(datasets=None):
    """Run validation and return datasets for cleaning."""

    print("\n--- STARTING DATA VALIDATION ---")

    if datasets is None:
        datasets = acquire_all_datasets()

    cpi = prepare_cpi_data(datasets["cpi_raw"])
    wage = datasets["wage_raw"]

    validate_cpi_data(cpi)
    validate_wage_data(wage)

    print("\n--- DATA VALIDATION COMPLETE ---")

    return {
        "cpi_raw": cpi,
        "wage_raw": wage
    }
