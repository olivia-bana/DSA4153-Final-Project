import numpy as np
import pandas as pd


# 1. LOAD DATASETS

cpi_path = "Datasets/Consumer Price Index for All Income Households by Commodity Group (2018=100)- January 2018 - August 2026.csv"

wage_path = (
    "Datasets/Minimum_Wage_by_Region_2000-April_2022.xlsx"
)

# Load CPI
# Skip row 0 because the file contains a title/banner row
cpi_df = pd.read_csv(cpi_path, skiprows=1)

# Load Minimum Wage
# Use header=None because the wage dataset has multiple header rows
wage_df = pd.read_csv(wage_path, header=None)


# 2. CPI DATASET INSPECTION
print("                                                                 ")
print("                  DATASET 1: CONSUMER PRICE INDEX                ")
print("                                                                 ")

# A. Basic Dimensions and Data Types
print(f"Shape: {cpi_df.shape[0]} rows x {cpi_df.shape[1]} columns")

print(f"Duplicate Rows: {cpi_df.duplicated().sum()}")

print("\nData Types Distribution across columns:")
print(cpi_df.dtypes.value_counts())


# B. Column Inspection
print("\nColumns in CPI Dataset:")
print(cpi_df.columns.tolist())


# C. Unique Values for Categorical Columns
print(
    "\nUnique Regions/Geolocations Count:",
    cpi_df["Geolocation"].nunique()
)

print(
    "Sample Regions:",
    cpi_df["Geolocation"].dropna().unique()[:5]
)

print(
    "\nUnique Commodity Groups Count:",
    cpi_df["Commodity Description"].nunique()
)

print(
    "Sample Commodity Groups:",
    cpi_df["Commodity Description"].dropna().unique()[:5]
)


# D. Time Frame Inspection
date_cols = [
    col
    for col in cpi_df.columns
    if col not in ["Geolocation", "Commodity Description"]
]

print(f"\nTimeframe Spans: {date_cols[0]} to {date_cols[-1]}")
print(f"Total Monthly Columns: {len(date_cols)}")


# E. Hidden Missing Value Inspection
# The CPI dataset uses ".." to represent missing/non-reported values.

sample_month = "2018 Jan"

dot_count = (
    cpi_df[sample_month]
    .astype(str)
    .str.strip()
    .eq("..")
    .sum()
)

print(
    f"\nHidden Missing Values ('..') in '{sample_month}': "
    f"{dot_count} out of {len(cpi_df)} rows"
)


# F. NumPy Numerical Inspection
# Convert ".." to NaN and then convert the column to numeric.

cpi_sample = pd.to_numeric(
    cpi_df[sample_month].replace("..", np.nan),
    errors="coerce"
)

print("\nBasic NumPy Summary for 2018 Jan CPI:")

print("Mean:", np.nanmean(cpi_sample))
print("Minimum:", np.nanmin(cpi_sample))
print("Maximum:", np.nanmax(cpi_sample))


# G. Location Hierarchy and Entity Row Counts

# Remove leading dots used to indicate geographical hierarchy
cpi_df["Clean_Geolocation"] = (
    cpi_df["Geolocation"]
    .astype(str)
    .str.lstrip(".")
    .str.strip()
)


def get_admin_level(geo_str):
    if not isinstance(geo_str, str):
        return "Unknown"

    if geo_str.startswith("...."):
        return "Province / City"

    elif geo_str.startswith(".."):
        return "Region"

    else:
        return "National"


cpi_df["Admin_Level"] = cpi_df["Geolocation"].apply(get_admin_level)


print("\nLocation Breakdown by Administrative Level:")

unique_locations = (
    cpi_df.groupby("Admin_Level")["Clean_Geolocation"]
    .nunique()
    .reset_index()
)

unique_locations.columns = [
    "Administrative Level",
    "Count of Unique Entities"
]

print(unique_locations.to_string(index=False))


# H. Sample Row Counts per Cleaned Location

print("\nSample Row Counts per Cleaned Location:")

locations_to_check = [
    "PHILIPPINES",
    "National Capital Region (NCR)",
    "Ifugao",
    "Abra"
]

available_locations = [
    location
    for location in locations_to_check
    if location in cpi_df["Clean_Geolocation"].values
]

print(
    cpi_df["Clean_Geolocation"]
    .value_counts()
    .loc[available_locations]
    .to_frame(name="Row Count")
)



# 3. MINIMUM WAGE DATASET INSPECTION

print("                                                                 ")
print("                  DATASET 2: MINIMUM WAGE                        ")
print("                                                                 ")


# A. Basic Dimensions

print(
    f"Shape: {wage_df.shape[0]} rows x {wage_df.shape[1]} columns"
)

print(
    f"Duplicate Rows: {wage_df.duplicated().sum()}"
)


# B. Column/Data Structure Inspection

print("\nColumn Data Types:")
print(wage_df.dtypes.head(10))


# C. Multi-row Header Structure Inspection

print("\nTop 6 Rows Inspection (Header Structure Check):")

print(
    wage_df.iloc[:6, :6].to_string(index=False, header=False)
)


# D. Non-Empty Cells Count per Column

print("\nNon-Null Value Count (First 10 Columns):")

print(
    wage_df.iloc[:, :10]
    .notna()
    .sum()
)


# E. Missing Values Inspection

print("\nMissing Values (First 10 Columns):")

print(
    wage_df.iloc[:, :10]
    .isna()
    .sum()
)


# F. Unique Categories in Column 0

col0_unique = wage_df[0].dropna().unique()

print(
    "\nUnique Entities in Column 0 Count:",
    len(col0_unique)
)

print(
    "Entities Found in Column 0:",
    col0_unique[:10]
)



# 4. INITIAL DATA QUALITY SUMMARY


print("                                                                 ")
print("                    INITIAL DATA QUALITY SUMMARY                 ")
print("                                                                ")

print("\nCPI Dataset:")
print("- Rows:", cpi_df.shape[0])
print("- Columns:", cpi_df.shape[1])
print("- Duplicate rows:", cpi_df.duplicated().sum())
print("- Monthly variables:", len(date_cols))
print("- Missing-value indicator checked:", "'..'")
print("- Geographic information:", "Available")
print("- Commodity information:", "Available")


print("\nMinimum Wage Dataset:")
print("- Rows:", wage_df.shape[0])
print("- Columns:", wage_df.shape[1])
print("- Duplicate rows:", wage_df.duplicated().sum())
print("- Multi-row headers:", "Present")
print("- Missing values:", "Present/inspected")
print("- Regional information:", "Available")
