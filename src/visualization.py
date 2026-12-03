"""
visualization.py
Primary Programmer: Keanna Lois Polvoriza
Reviewer: Princess Kassy Mercado


Creates the project's charts with Matplotlib and saves them as PNG files.


Figure 1  Wage growth vs CPI growth by region          (Q1)
Figure 2  Real wage change by region                   (Q2)
Figure 3  NCR vs selected regions, real wage over time (Q3)
Figure 4  Real wage change by sector                   (instructor: include agriculture)
"""


from pathlib import Path


import matplotlib.pyplot as plt
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIG_DIR = PROJECT_ROOT / "Outputs" / "figures"


MAIN_SECTOR = "NON - AGRICULTURE"
NCR = "NCR"


GOOD, BAD, WAGE_COLOR, CPI_COLOR = "#2e7d32", "#c0392b", "#1f77b4", "#e67e22"




def _save(fig, name: str, out_dir: Path, show: bool) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    if show:
        plt.show()
    plt.close(fig)
    return path




def plot_wage_vs_cpi(summary, out_dir=FIG_DIR, show=False, sector=MAIN_SECTOR):
    """Figure 1: grouped bars of nominal wage growth vs CPI growth."""
    d = summary[summary["sector"] == sector].sort_values("wage_pct", ascending=False)
    if d.empty:
        return None
    x = np.arange(len(d))
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.bar(x - 0.2, d["wage_pct"], 0.4, label="Nominal minimum wage", color=WAGE_COLOR)
    ax.bar(x + 0.2, d["cpi_pct"], 0.4, label="CPI (inflation)", color=CPI_COLOR)
    ax.set_xticks(x, d["region_code"])
    ax.set_ylabel("Cumulative change (%)")
    ax.set_title(f"Minimum wage growth vs CPI growth by region ({sector.title()}), "
                 "Jan 2018 - Apr 2022")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    return _save(fig, "fig1_wage_vs_cpi", out_dir, show)




def plot_real_change(summary, out_dir=FIG_DIR, show=False, sector=MAIN_SECTOR):
    """Figure 2: real wage change per region, green = gained, red = lost purchasing power."""
    d = summary[summary["sector"] == sector].sort_values("real_pct")
    if d.empty:
        return None
    colors = [GOOD if v >= 0 else BAD for v in d["real_pct"]]
    fig, ax = plt.subplots(figsize=(8, 6))
    bars = ax.barh(d["region_code"], d["real_pct"], color=colors)
    for bar, code in zip(bars, d["region_code"]):
        if code == NCR:
            bar.set_edgecolor("black")
            bar.set_linewidth(2)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_xlabel("Change in real minimum wage (%)")
    ax.set_title(f"Real minimum wage change by region ({sector.title()})\n"
                 "NCR outlined; red = lost purchasing power")
    ax.grid(axis="x", alpha=0.3)
    return _save(fig, "fig2_real_wage_change", out_dir, show)




def plot_ncr_vs_selected(merged, selected, out_dir=FIG_DIR, show=False, sector=MAIN_SECTOR):
    """Figure 3: real wage indexed to 100 at each region's first month."""
    codes = [NCR] + [c for c in selected if c != NCR]
    d = merged[(merged["sector"] == sector) & merged["region_code"].isin(codes)]
    d = d.dropna(subset=["real_wage"]).sort_values("period")
    if d.empty:
        return None
    fig, ax = plt.subplots(figsize=(10, 5))
    for code, g in d.groupby("region_code"):
        index = g["real_wage"] / g["real_wage"].iloc[0] * 100
        ax.plot(g["period"].dt.to_timestamp(), index, label=code,
                linewidth=3 if code == NCR else 1.6)
    ax.axhline(100, color="gray", linestyle="--", linewidth=0.8)
    ax.set_ylabel("Real wage index (first month = 100)")
    ax.set_title(f"Real minimum wage: NCR vs selected regions ({sector.title()})")
    ax.legend(title="Region")
    ax.grid(alpha=0.3)
    return _save(fig, "fig3_ncr_vs_selected", out_dir, show)




def plot_sector_comparison(summary, out_dir=FIG_DIR, show=False):
    """Figure 4: real wage change by region, one bar per sector."""
    pivot = summary.pivot(index="region_code", columns="sector", values="real_pct")
    if pivot.empty:
        return None
    pivot = pivot.sort_values(pivot.columns[0], ascending=False)
    x = np.arange(len(pivot))
    width = 0.8 / len(pivot.columns)
    fig, ax = plt.subplots(figsize=(12, 5))
    for i, sector in enumerate(pivot.columns):
        ax.bar(x + i * width, pivot[sector], width, label=sector.title())
    ax.set_xticks(x + width * (len(pivot.columns) - 1) / 2, pivot.index)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_ylabel("Change in real minimum wage (%)")
    ax.set_title("Real minimum wage change by region and sector, Jan 2018 - Apr 2022")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    return _save(fig, "fig4_sector_comparison", out_dir, show)




def generate_all_figures(summary, merged, selected, out_dir=FIG_DIR, show=False) -> list:
    """Create every figure and return the list of saved file paths."""
    print("\n--- CREATING VISUALIZATIONS ---")
    paths = [
        plot_wage_vs_cpi(summary, out_dir, show),
        plot_real_change(summary, out_dir, show),
        plot_ncr_vs_selected(merged, selected, out_dir, show),
        plot_sector_comparison(summary, out_dir, show),
    ]
    paths = [p for p in paths if p is not None]
    for p in paths:
        print(f"[VISUALIZATION] Saved {p}")
    print("--- VISUALIZATIONS COMPLETE ---\n")
    return paths


