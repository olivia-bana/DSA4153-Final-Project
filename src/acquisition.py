"""
acquisition.py
Primary Programmer: Rianne Rose Mendoza
Reviewer: Olivia Patricia Jovita Baña

Handles repeatable loading and initial staging of raw PSA CPI and DOLE-NWPC
Minimum Wage datasets for the DSA4153 Final Project.
"""

from pathlib import Path
import pandas as pd

# Project root is one level above src/, so this works on any teammate's machine
PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = PROJECT_ROOT / "Datasets"

# The CPI file name in the repo is very long, so we match it by its beginning.
CPI_PATTERN = "Consumer Price Index*"
WAGE_FILENAME = "Minimum_Wage_by_Region_2000-April_2022.xlsx"

_SUPPORTED = {".csv", ".xlsx", ".xls"}


def _find_file(pattern: str) -> Path:
    """Find a dataset file in Datasets/ by name pattern."""
    matches = [p for p in sorted(RAW_DATA_DIR.glob(pattern))
               if p.is_file() and p.suffix.lower() in _SUPPORTED]
    if not matches:
        raise FileNotFoundError(
            f"[ACQUISITION ERROR] No file matching '{pattern}' in {RAW_DATA_DIR}\n"
            f"Fallback: place the backup copy from the shared drive into that folder."
        )
    return matches[0]


def _read_tabular_file(filepath: Path, sheet_name=0, **kwargs):
    """Read a CSV or Excel file without changing its contents."""
    if not filepath.exists():
        raise FileNotFoundError(
            f"[ACQUISITION ERROR] Missing raw dataset: {filepath}\n"
            f"Fallback: place the backup copy from the shared drive into '{RAW_DATA_DIR}'."
        )

    suffix = filepath.suffix.lower()
    if suffix == ".csv":
        # utf-8-sig removes the hidden BOM character that PSA exports often have
        try:
            return pd.read_csv(filepath, encoding="utf-8-sig", low_memory=False, **kwargs)
        except UnicodeDecodeError:
            return pd.read_csv(filepath, encoding="latin1", low_memory=False, **kwargs)
    elif suffix in {".xlsx", ".xls"}:
        return pd.read_excel(filepath, sheet_name=sheet_name, **kwargs)
    else:
        raise ValueError(f"Unsupported file format '{suffix}' for {filepath.name}")


def load_cpi_data(filename: str | None = None) -> pd.DataFrame:
    """
    Loads the raw PSA Consumer Price Index (2018=100) dataset.
    Expected raw dimensions from initial inspection: ~42,480 rows x 119 cols.
    """
    filepath = RAW_DATA_DIR / filename if filename else _find_file(CPI_PATTERN)
    # dtype=str keeps everything as text, so '..' missing markers stay intact
    # for the Validation and Cleaning steps to audit.
    df_cpi = _read_tabular_file(filepath, dtype=str, keep_default_na=False)
    print(f"[ACQUISITION] Loaded CPI dataset '{filepath.name}' -> Shape: {df_cpi.shape}")
    return df_cpi


def load_wage_data(filename: str = WAGE_FILENAME):
    """
    Loads the raw DOLE-NWPC Minimum Wage dataset (2000-April 2022).
    Includes ALL sector blocks (agricultural and non-agricultural) per instructor.
    Expected raw dimensions from initial inspection: ~69 rows x 269 cols.

    Returns a DataFrame if the file has one sheet (or is a CSV), or a dict
    {sheet_name: DataFrame} if the Excel file has several sheets.
    """
    filepath = RAW_DATA_DIR / filename
    # header=None keeps the multi-row headers for the Cleaning step to parse;
    # sheet_name=None reads every sheet, not just the first.
    result = _read_tabular_file(filepath, sheet_name=None, header=None)

    if isinstance(result, dict):
        if len(result) == 1:
            result = next(iter(result.values()))
        else:
            for name, sheet in result.items():
                print(f"[ACQUISITION] Wage sheet '{name}' -> Shape: {sheet.shape}")
            return result

    print(f"[ACQUISITION] Loaded Minimum Wage dataset '{filepath.name}' -> Shape: {result.shape}")
    return result


def acquire_all_datasets() -> dict:
    """
    Master acquisition entry point called by main.py.
    Returns a dictionary containing both raw datasets.
    """
    print("--- Starting Data Acquisition ---")
    cpi_df = load_cpi_data()
    wage_df = load_wage_data()
    print("--- Data Acquisition Complete ---\n")

    return {
        "cpi_raw": cpi_df,
        "wage_raw": wage_df,
    }


if __name__ == "__main__":
    # Run `python src/acquisition.py` from the project root to test this part
    datasets = acquire_all_datasets()
    print("CPI Preview (first 3 rows):")
    print(datasets["cpi_raw"].head(3), "\n")

    wage = datasets["wage_raw"]
    if isinstance(wage, dict):
        print(f"Wage workbook has {len(wage)} sheets: {list(wage.keys())}")
    else:
        print("Wage Preview (first 5 rows - raw headers intact):")
        print(wage.head(5))
