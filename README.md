# DSA4153-Final-Project

# Paycheck vs. Inflation: A Regional Data Analysis of Real Minimum Wage and Purchasing Power in the Philippines (2018–2022)

DSA4153 – Programming for Data Science  
Final Project | Group 4

## Project Overview

This project analyzes the relationship between minimum wage, inflation, and purchasing power across the 17 regions of the Philippines from January 2018 to April 2022.

The application integrates regional minimum wage and Consumer Price Index (CPI) datasets to calculate real minimum wages, examine changes in purchasing power, and compare wage trends across regions and employment sectors.

## Objectives

- Calculate real minimum wages using regional CPI values.
- Examine changes in purchasing power over time.
- Compare wage and inflation trends across Philippine regions.
- Analyze differences among minimum wage sectors.
- Develop a modular, tested, and reproducible data analysis pipeline.

## Research Questions

1. How did the percentage changes in regional minimum wage rates compare with changes in regional Consumer Price Index (CPI) between 2018 and April 2022?
2. How did inflation-adjusted minimum wage rates change across Philippine regions from 2018 to April 2022?
3. How did changes in inflation-adjusted minimum wage rates differ between the National Capital Region (NCR) and selected Philippine regions during the study period?

## Datasets

The project uses two datasets:

1. Consumer Price Index for All Income Households by Commodity Group (2018=100)
   - Format: CSV
   - Original coverage: January 2018 to August 2026

2. Minimum Wage by Region
   - Format: XLSX
   - Original coverage: 2000 to April 2022

The analysis focuses on their common study period:

- Period: January 2018 to April 2022
- Monthly periods: 52
- Regions: 17
- Wage sectors:
  - Non-Agriculture
  - Agriculture (Plantation)
  - Agriculture (Non-Plantation)

## Program Design

The application follows a modular programming approach.

| Module | Responsibility |
|---|---|
| acquisition.py | Loads the CPI and minimum wage datasets. |
| validation.py | Checks data structure, coverage, and quality. |
| cleaning.py | Filters, reshapes, and standardizes the datasets. |
| integration.py | Merges the datasets and calculates real minimum wages. |
| analysis.py | Performs numerical computations and analyzes wage trends. |
| visualization.py | Generates figures for the analysis. |
| inspect_data.py | Supports initial dataset inspection. |
| test_pipeline.py | Verifies pipeline functionality through automated tests. |
| main.py | Coordinates and executes the complete pipeline. |

## Project Structure

```text
DSA4153-Final-Project/
├── Datasets/
├── Outputs/
│   ├── figures/
│   ├── logs/
│   └── tables/
├── src/
│   ├── acquisition.py
│   ├── validation.py
│   ├── cleaning.py
│   ├── integration.py
│   ├── analysis.py
│   ├── visualization.py
│   └── inspect_data.py
├── tests/
│   └── test_pipeline.py
├── main.py
├── analysis.ipynb
├── analysis.html
├── README.md
├── requirements.txt
├── data_documented.md
├── reproduction.txt
├── contributions.txt
├── disclosure.txt
├── test_results.txt
├── debugging.txt
└── performance.txt
```

## Supporting Documentation

| File | Description |
|---|---|
| data_documented.md | Dataset sources and data documentation |
| reproduction.txt | Environment and reproduction record |
| contributions_collaboration_records.txt | Individual contributions and collaboration records |
| disclosure.txt | Assistance disclosure |
| test_results.txt | Automated test results |
| debugging.txt | Documented bug fix |
| performance.txt | Performance comparison |
| analysis.ipynb | Executed analysis notebook |
| analysis.html | Exported analysis notebook |

## Methodology

The application follows six main stages:

1. Data Acquisition
2. Data Validation
3. Data Cleaning
4. Data Integration
5. Data Analysis
6. Data Visualization

The integration stage combines the datasets using regional codes and monthly periods.

Real minimum wage is calculated using the following formula:

Real Minimum Wage = (Nominal Minimum Wage / CPI) × 100

This adjusts nominal wages for changes in price levels using 2018 as the CPI base year.

## Installation

### Environment Requirements

- Python 3.11.13 (tested version)
- Pandas 3.1.1
- NumPy 2.4.6
- Matplotlib 3.11.2
- Openpyxl 3.1.5

Open a terminal in the project directory and run:

```bash
pip install -r requirements.txt
```

## How to Run

1. Clone or download the GitHub repository.
2. Open the project directory.
3. Install the required dependencies.
4. Verify that both datasets are inside the Datasets folder.
5. Execute the following command:

```bash
py main.py
```

The program automatically executes all pipeline stages and saves the generated outputs.

## Data Validation and Integration Results

| Validation Check | Result |
|---|---:|
| Regional coverage | 17/17 |
| Monthly coverage | 52/52 |
| Minimum wage sector coverage | 3/3 |
| Missing target values | 0 |
| Invalid target values | 0 |
| Non-positive target values | 0 |
| Cleaned CPI records | 884 |
| Cleaned minimum wage records | 2,652 |
| Integrated records | 2,652 |
| Unmatched wage records | 0 |
| Usable integrated records | 2,652 |

The validation results apply to the target data required for the study. Missing values outside the target CPI data are not included in these target validation counts.

## Testing

The project uses Python's unittest framework to verify the functionality and correctness of the pipeline.

Run the automated tests using:

```bash
py -m unittest discover -s tests -v
```

All 21 automated tests passed during the group's reported testing.

## Generated Outputs

The application saves its results in the Outputs directory.

### Figures

- fig1_wage_vs_cpi.png
- fig2_real_wage_change.png
- fig3_ncr_vs_selected.png
- fig4_sector_comparison.png

### Tables

- adjustments.csv
- annual.csv
- benchmark.csv
- cleaned_cpi.csv
- cleaned_wage.csv
- integrated_data.csv
- ncr.csv
- summary.csv
- yoy.csv

### Execution Log

- pipeline.log

The execution log records pipeline progress, successful execution, and errors encountered during processing.

## Reproducibility

The project uses a modular structure, documented dependencies, automated tests, and a central execution file to support reproducibility.

All group members reported successful execution using Python in Visual Studio Code, with consistent analytical outputs.

## Limitations

- **Statutory Policy Floor Only:** The study evaluates official RTWPB daily minimum wage orders. It excludes informal workers, contractual workers, and sub-minimum wage earners.
- **General CPI Basket:** The study uses the official All-Items regional CPI (2018=100) rather than the CPI for Bottom 30% Income Households.
- **April 2022 Cutoff:** The study ends in April 2022 to maintain a unified statistical boundary before the mid-2022 post-pandemic wage revisions.

## Responsible Data Use

The project uses aggregated economic data for academic purposes. The analysis does not involve personally identifiable information.

## Group Contributions

| Responsibility | Assigned Member |
|---|---|
| Data Acquisition and Integration | Rianne Rose Mendoza |
| Data Cleaning and Testing | Princess Kassy Mercado |
| Data Validation and Pipeline Execution | Olivia Patricia Jovita Baña |
| Data Analysis and Numerical Computation | Arianne Denise Sumalinog |
| Data Visualization | Keanna Lois Polvoriza |

## Academic Purpose

This project was developed as a final requirement for DSA4153 – Programming for Data Science under the BS Data Science and Analytics program of the University of Santo Tomas.

## Repository Information

- Repository URL: https://github.com/olivia-bana/DSA4153-Final-Project
