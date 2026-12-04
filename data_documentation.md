# Data Documentation

## 1. Consumer Price Index (CPI) Dataset

- **Dataset:** Consumer Price Index for All Income Households by Commodity Group (2018=100): January 2018–August 2026
- **Provider:** Philippine Statistics Authority (PSA), OpenSTAT
- **Source:** https://openstat.psa.gov.ph/PXWeb/pxweb/en/DB/DB__2M__PI__CPI__2018NEW/
- **File Format:** CSV
- **Original Coverage:** January 2018 to August 2026
- **Usage Conditions:** Publicly accessible through PSA OpenSTAT, with proper attribution to the Philippine Statistics Authority.
- **Date First Accessed:** October 2, 2026
 
### Relevant Variables

| Variable | Description |
|---|---|
| Geolocation | Geographic area |
| Commodity | Commodity group |
| Year | Reference year |
| Month | Reference month |
| CPI Value | Consumer Price Index (2018=100) |

The study uses the All-Items CPI values for the 17 Philippine regions.

## 2. Minimum Wage Dataset

- **Dataset:** Minimum Wage by Region 2000–April 2022
- **Provider:** Department of Labor and Employment (DOLE) – National Wages and Productivity Commission (NWPC)
- **Source:** https://www.foi.gov.ph/requests/minimum-wage-rates-from-2000-2022/
- **File Format:** XLSX
- **Original Coverage:** 2000 to April 2022
- **Usage Conditions:** Publicly accessible through the Freedom of Information (FOI) portal under Executive Order No. 2, s. 2016, with proper attribution to DOLE-NWPC and the FOI request.
- **Date First Accessed:** October 2, 2026

### Relevant Variables

| Variable | Description |
|---|---|
| Region | Philippine administrative region |
| Year | Reference year |
| Month | Reference month |
| Sector | Minimum wage employment sector |
| Nominal Minimum Wage | Highest nominal daily minimum wage in Philippine pesos |

## 3. Study Coverage

- Study Period: January 2018 to April 2022
- Monthly Periods: 52
- Geographic Coverage: 17 Philippine regions
- CPI Base Year: 2018
- Minimum Wage Sectors:
  - Non-Agriculture
  - Agriculture (Plantation)
  - Agriculture (Non-Plantation)

## 4. Data Preparation and Integration

Both datasets undergo structural, coverage, and data quality validation before cleaning.

The cleaning process filters the required study period, reshapes the datasets, standardizes regional identifiers, and converts relevant values into numerical formats.

The datasets are integrated using standardized regional identifiers and monthly periods.

The integration produces:

- 884 cleaned CPI records
- 2,652 cleaned minimum wage records
- 2,652 usable integrated records

Real minimum wages are calculated using:

Real Minimum Wage = (Nominal Minimum Wage / CPI) × 100

## 5. Responsible Data Use

Both datasets are publicly accessible government data and are used for academic purposes.

The datasets contain aggregated economic information and do not involve personally identifiable information. Proper attribution is provided to PSA and DOLE-NWPC as the original data providers.

The findings are interpreted within the scope and limitations of the datasets.

## 6. Data Limitations

- **Statutory Policy Floor Only:** The study evaluates official RTWPB daily minimum wage orders. It excludes informal workers, contractual workers, and sub-minimum wage earners.
- **General CPI Basket:** The study uses the official All-Items regional CPI (2018=100) rather than the CPI for Bottom 30% Income Households.
- **April 2022 Cutoff:** The study ends in April 2022 to maintain a unified statistical boundary before the mid-2022 post-pandemic wage revisions.
