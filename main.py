"""Execute the Paycheck vs. Inflation data analysis pipeline."""
import logging
from pathlib import Path

import pandas as pd

from src.acquisition import acquire_all_datasets
from src.validation import validate_all_datasets
from src.cleaning import clean_cpi_data, clean_wage_data
from src.integration import integrate_datasets
from src.analysis import run_analysis, SELECTED_REGIONS
from src.visualization import generate_all_figures

OUTPUT_DIR = Path(__file__).resolve().parent / "Outputs"
logger = logging.getLogger(__name__)


def run_pipeline(datasets=None, make_plots=True, save=True):
    logger.info("Starting pipeline.")
    if datasets is None:
        datasets = acquire_all_datasets()
    validated = validate_all_datasets(datasets)

    logger.info("Cleaning datasets.")
    cpi, cpi_report = clean_cpi_data(validated["cpi_raw"])
    wage, wage_report = clean_wage_data(validated["wage_raw"])

    logger.info("Integrating datasets.")
    merged, integration_report = integrate_datasets(cpi, wage)
    logger.info("Integrated rows: %s", len(merged))

    logger.info("Running analysis.")
    analysis = run_analysis(merged, selected=SELECTED_REGIONS)
    failed = [name for name, passed in analysis["checks"].items() if not passed]
    if failed:
        raise ValueError(f"Analysis verification failed: {failed}")

    figures = []
    if make_plots:
        figures = generate_all_figures(
            analysis["summary"], merged, SELECTED_REGIONS,
            out_dir=OUTPUT_DIR / "figures")

    if save:
        tables = OUTPUT_DIR / "tables"
        tables.mkdir(parents=True, exist_ok=True)
        cpi.to_csv(tables / "cleaned_cpi.csv", index=False)
        wage.to_csv(tables / "cleaned_wage.csv", index=False)
        merged.to_csv(tables / "integrated_data.csv", index=False)
        for name, value in analysis.items():
            if isinstance(value, pd.DataFrame):
                value.to_csv(tables / f"{name}.csv", index=False)
            elif isinstance(value, dict):
                for key, item in value.items():
                    if isinstance(item, (pd.DataFrame, pd.Series)):
                        item.to_csv(tables / f"{name}_{key}.csv")
        logger.info("Tables saved to %s", tables)

    logger.info("Pipeline completed successfully.")
    return {"cpi": cpi, "wage": wage, "merged": merged,
            "cpi_report": cpi_report, "wage_report": wage_report,
            "integration_report": integration_report,
            "analysis": analysis, "figures": figures}


def main():
    logs = OUTPUT_DIR / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.FileHandler(logs / "pipeline.log", mode="w", encoding="utf-8"),
                  logging.StreamHandler()])
    try:
        run_pipeline()
    except Exception:
        logger.exception("Pipeline execution failed.")
        raise


if __name__ == "__main__":
    main()
