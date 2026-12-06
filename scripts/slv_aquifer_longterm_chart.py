#!/usr/bin/env python3
"""Draft chart: change in San Luis Valley unconfined aquifer storage since 1976, with the 2031 goal.

Reads data/slv/unconfined_storage_monthly_1976_2026.csv: Davis Engineering's monthly change in
unconfined aquifer storage for the Rio Grande Water Conservation District (Subdistrict No. 1 2025
Annual Report, Appendix E), Jan 1976 - Jan 2026, plus the Sept 2026 reading reported by the
Alamosa Citizen (Oct 20, 2026).

The goal line is arithmetic, not an official figure: the Sept 2026 reading plus the 864,011 AF the
Alamosa Citizen says must be recovered by 2031.

Writes images/slv/2_unconfined_storage_since_1976.png.
"""
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "slv" / "unconfined_storage_monthly_1976_2026.csv"
OUT = ROOT / "images" / "slv" / "2_unconfined_storage_since_1976.png"

RECOVERY_NEEDED_AF = 864_011  # Alamosa Citizen, Oct 20, 2026
GOAL_YEAR = 2031

BLUE, ORANGE = "#1d6194", "#bc7b2f"
INK, INK2, GRID = "#1a1a1a", "#555555", "#e4e8ea"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK, "axes.labelcolor": INK,
    "xtick.color": INK, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titleweight": "bold", "savefig.dpi": 200, "savefig.facecolor": "white",
})

d = pd.read_csv(DATA, parse_dates=["date"])
d["yr"] = d.date.dt.year + (d.date.dt.month - 1) / 12
d["maf"] = d.accumulated_change_since_1976_af / 1e6
monthly = d[d.date <= "2026-01-01"]
latest = d.iloc[-1]
goal = (latest.accumulated_change_since_1976_af + RECOVERY_NEEDED_AF) / 1e6

fig, ax = plt.subplots(figsize=(11.5, 6.4))
fig.subplots_adjust(left=0.085, right=0.975, top=0.84, bottom=0.2)

ax.fill_between(monthly.yr, monthly.maf, 0, color=BLUE, alpha=0.10, lw=0, zorder=1)
ax.plot(monthly.yr, monthly.maf, color=BLUE, lw=1.6, zorder=3)
# Feb-Aug 2026 monthly values aren't in hand: dotted from the last monthly value to Sept 2026
ax.plot([monthly.yr.iloc[-1], latest.yr], [monthly.maf.iloc[-1], latest.maf], color=BLUE, lw=1.6,
        ls=(0, (1, 2)), zorder=3)
ax.scatter([latest.yr], [latest.maf], s=46, color=BLUE, edgecolor="white", linewidth=1.2, zorder=4)
ax.axhline(0, color=INK, lw=0.9, zorder=2)

# 2031 goal and the gap to it
ax.plot([latest.yr, GOAL_YEAR + 0.75], [goal, goal], color=ORANGE, lw=2, ls=(0, (5, 3)), zorder=3)
ax.text(GOAL_YEAR + 0.75, goal + 0.035, f"Goal by {GOAL_YEAR}:\nabout −{abs(goal):.2f} million AF",
        ha="right", va="bottom", fontsize=8.8, color=INK)
xb = 2029.6
ax.annotate("", xy=(xb, goal), xytext=(xb, latest.maf),
            arrowprops=dict(arrowstyle="->", color=ORANGE, lw=1.4, shrinkA=0, shrinkB=0))
ax.text(xb - 0.35, (goal + latest.maf) / 2, f"{RECOVERY_NEEDED_AF:,} AF\nto recover",
        ha="right", va="center", fontsize=8.8, color=INK)

# Labels
ax.annotate(f"Sept. 2026: −{abs(latest.accumulated_change_since_1976_af):,.0f} AF,\nrecord low",
            xy=(latest.yr, latest.maf), xytext=(2016.0, -1.56), fontsize=8.8, color=INK, ha="left", va="center",
            arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6, shrinkA=1, shrinkB=5))

peak = monthly.loc[monthly.maf.idxmax()]
ax.annotate(f"Wet mid-1980s: storage above\nthe 1976 level (peak +{peak.accumulated_change_since_1976_af / 1000:,.0f}k AF, "
            f"{peak.date:%b %Y})",
            xy=(peak.yr, peak.maf), xytext=(1989.5, 0.2), fontsize=8.8, color=INK, ha="left", va="center",
            arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6, shrinkA=1, shrinkB=4))

sep = d[d.date.dt.month == 9].set_index(d[d.date.dt.month == 9].date.dt.year).accumulated_change_since_1976_af
drop = (sep[2003] - sep[2001]) / 1000
ax.annotate(f"2002 drought: −{abs(drop):,.0f}k AF\nin two years (Sept. 2001–Sept. 2003)",
            xy=(2002.7, (sep[2001] + sep[2003]) / 2e6), xytext=(1990.0, -0.82), fontsize=8.8, color=INK,
            ha="left", va="center", arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6, shrinkA=1, shrinkB=4))

ax.axvline(2012, color=INK2, lw=0.8, ls=(0, (2, 2)), zorder=1)
ax.text(2012.25, 0.27, "Subdistrict No. 1\nbegins operating, 2012", fontsize=8.6, color=INK2, ha="left", va="top")

ax.set_xlim(1975.5, GOAL_YEAR + 1)
ax.set_ylim(-1.68, 0.32)
ax.set_xticks(range(1976, GOAL_YEAR + 1, 5))
ax.set_ylabel("Change in storage since Jan. 1976 (million acre-feet)", fontsize=9.5)
ax.grid(axis="y", color=GRID, zorder=0)
ax.spines["left"].set_visible(False)
ax.tick_params(axis="y", length=0)

fig.text(0.012, 0.955, "San Luis Valley unconfined aquifer: 50 years of storage change",
         fontsize=13.5, fontweight="bold", ha="left")
fig.text(0.012, 0.915, "The shallow aquifer has not returned to pre-2002 levels. Reaching the 2031 goal would take about "
         "1.6 times the best five-year gain on record.", fontsize=10, color=INK, ha="left")

fig.text(0.012, 0.012, (
    "Source: Davis Engineering for the Rio Grande Water Conservation District, monthly change in unconfined aquifer storage, north-central "
    "San Luis Valley study area\n"
    "(Subdistrict No. 1 2025 Annual Report, Appendix E), Jan. 1976–Jan. 2026. Sept. 2026 as reported by the Alamosa Citizen, Oct. 20, 2026; "
    "Feb.–Aug. 2026 not shown (dotted line).\n"
    f"Goal line: the Sept. 2026 reading plus the {RECOVERY_NEEDED_AF:,} acre-feet the Alamosa Citizen reports must be recovered by "
    f"{GOAL_YEAR}. It is arithmetic from that figure, not an official\n"
    "target level. Best five-year gain on record: about 549,000 acre-feet, Sept. 1981–Sept. 1986."),
    fontsize=7.4, color=INK2, ha="left", va="bottom", linespacing=1.45)

fig.savefig(OUT)
print(f"wrote {OUT}")
