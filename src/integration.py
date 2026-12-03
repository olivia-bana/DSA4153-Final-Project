"""
integration.py
Primary Programmer: Rianne Rose Mendoza
Reviewer: Arianne Denise Sumalinog


Merges the cleaned wage table with the cleaned CPI table and computes the
inflation-adjusted (real) minimum wage.


Merge design
------------
Wage rows are the "left" table: one row per region + sector + month.
CPI has no sector, so each region-month CPI value is shared by all three
sector rows (many wage rows -> one CPI row, enforced with validate="many_to_one").


    real_wage = nominal_wage / cpi * 100        (CPI base: 2018 = 100)
"""


import pandas as pd


KEYS = ["region_code", "period"]
REQUIRED_CPI = KEYS + ["cpi", "cpi_interpolated"]
REQUIRED_WAGE = KEYS + ["region", "sector", "nominal_wage", "wage_missing"]


OUTPUT_COLUMNS = [
    "region", "region_code", "sector", "period",
    "nominal_wage", "cpi", "real_wage",
    "cpi_interpolated", "wage_missing",
]




def _require(df: pd.DataFrame, columns: list, name: str) -> None:
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise ValueError(f"{name} is missing required columns: {missing}")




def integrate_datasets(cpi_clean: pd.DataFrame, wage_clean: pd.DataFrame):
    """
    Merge wage and CPI on region_code + period and add `real_wage`.


    Returns (merged_df, report_dict). Raises ValueError if keys are not unique
    or the merge changes the number of wage rows.
    """
    _require(cpi_clean, REQUIRED_CPI, "cpi_clean")
    _require(wage_clean, REQUIRED_WAGE, "wage_clean")


    if cpi_clean.duplicated(KEYS).any():
        raise ValueError("cpi_clean has duplicate region_code + period keys.")
    if wage_clean.duplicated(KEYS + ["sector"]).any():
        raise ValueError("wage_clean has duplicate region_code + sector + period keys.")


    merged = wage_clean.merge(
        cpi_clean[REQUIRED_CPI],
        on=KEYS,
        how="left",
        validate="many_to_one",
        indicator=True,
    )


    unmatched = int((merged["_merge"] == "left_only").sum())
    merged = merged.drop(columns="_merge")


    if len(merged) != len(wage_clean):
        raise ValueError(
            f"Merge changed the row count: {len(wage_clean)} wage rows -> {len(merged)}."
        )


    # CPI rows with no wage record at all (reverse check)
    wage_keys = wage_clean[KEYS].drop_duplicates()
    cpi_unused = int(
        (cpi_clean[KEYS].merge(wage_keys, on=KEYS, how="left", indicator=True)["_merge"]
         == "left_only").sum()
    )


    merged["cpi_interpolated"] = merged["cpi_interpolated"].eq(True)
    merged["real_wage"] = merged["nominal_wage"] / merged["cpi"] * 100


    merged = (
        merged[OUTPUT_COLUMNS]
        .sort_values(["sector", "region_code", "period"])
        .reset_index(drop=True)
    )


    report = {
        "wage_rows": len(wage_clean),
        "cpi_rows": len(cpi_clean),
        "merged_rows": len(merged),
        "wage_rows_without_cpi": unmatched,
        "cpi_rows_without_wage": cpi_unused,
        "missing_nominal_wage": int(merged["nominal_wage"].isna().sum()),
        "missing_cpi": int(merged["cpi"].isna().sum()),
        "usable_rows": int(merged["real_wage"].notna().sum()),
    }


    print(f"[INTEGRATION] {report}")
    if unmatched:
        print(f"[INTEGRATION WARNING] {unmatched} wage rows had no matching CPI row "
              f"(check region_code and period formats).")


    return merged, report


