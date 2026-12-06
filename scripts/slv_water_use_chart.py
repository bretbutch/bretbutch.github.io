#!/usr/bin/env python3
"""Draft chart: San Luis Valley river diversions, well pumping and unconfined aquifer storage, WY2022-2026.

Reads data/slv/slv_water_use_wy2022_2026.csv, built from:
  - CDWR diversion records ("Total (Diversion)") for the 29 telemetered headgates on the
    river card (Rio Grande below Del Norte, Conejos below Mogote, above Lobatos), Oct-Sep.
  - CDWR annual well records ("Total (Diversion)") for every metered well in Division 3.
  - Davis Engineering / RGWCD change in unconfined aquifer storage (Subdistrict No. 1 2025
    Annual Report, Appendix E), Sept 1 to Sept 1; Sept 2026 from the Alamosa Citizen, Oct 20, 2026.

Writes images/slv/1_diversions_pumping_aquifer.png.
"""
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "slv" / "slv_water_use_wy2022_2026.csv"
OUT = ROOT / "images" / "slv" / "1_diversions_pumping_aquifer.png"

# Headwaters palette (blue/orange pair already checked with the dataviz validator). The light
# orange differs from ORANGE only in lightness, so the two pumping segments stay distinct for
# colorblind readers. Storage change is a neutral gray: direction is carried by the zero line.
BLUE, ORANGE, ORANGE_LIGHT = "#1d6194", "#bc7b2f", "#e7c9a4"
NEUTRAL = "#6b7378"
INK, INK2, GRID = "#1a1a1a", "#555555", "#e4e8ea"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK, "axes.labelcolor": INK,
    "xtick.color": INK, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titleweight": "bold", "savefig.dpi": 200, "savefig.facecolor": "white",
})

d = pd.read_csv(DATA)
yrs = d.water_year.tolist()
x = list(range(len(yrs)))
labels = [f"{y}\n(provisional)" if p == "yes" else str(y) for y, p in zip(yrs, d.provisional.fillna(""))]
kaf = lambda s: s / 1000

fig, (top, bot) = plt.subplots(2, 1, figsize=(11, 8.2), sharex=True,
                               gridspec_kw={"height_ratios": [2.1, 1], "hspace": 0.32})
fig.subplots_adjust(left=0.085, right=0.98, top=0.875, bottom=0.2)

# ---- top: diversions vs. pumping
w, gap = 0.36, 0.02
div = kaf(d.headgate_diversions_af)
p_rg = kaf(d.well_pumping_wd20_22_af)
p_other = kaf(d.well_pumping_all_af - d.well_pumping_wd20_22_af)
xd = [i - w / 2 - gap for i in x]
xp = [i + w / 2 + gap for i in x]
top.bar(xd, div, width=w, color=BLUE, zorder=2)
top.bar(xp, p_rg, width=w, color=ORANGE, zorder=2)
top.bar(xp, p_other, width=w, bottom=p_rg + 3, color=ORANGE_LIGHT, zorder=2)  # 3 KAF gap between segments
for i in x:
    top.text(xd[i], div[i] + 8, f"{div[i]:.0f}", ha="center", va="bottom", fontsize=9, color=INK)
    tot = p_rg[i] + p_other[i]
    top.text(xp[i], tot + 3 + 8, f"{tot:.0f}", ha="center", va="bottom", fontsize=9, color=INK)
top.set_ylim(0, 730)
top.set_ylabel("Thousand acre-feet", fontsize=9.5)
top.grid(axis="y", color=GRID, zorder=0)
top.spines["left"].set_visible(False)
top.tick_params(axis="y", length=0)
top.set_title("Water taken from the river and pumped from wells", fontsize=11, loc="left", pad=8)
top.legend(
    handles=[Patch(color=BLUE, label="River diversions: 29 telemetered headgates, Rio Grande and Conejos"),
             Patch(color=ORANGE, label="Well pumping: Rio Grande, Alamosa–La Jara and Conejos districts (20–22)"),
             Patch(color=ORANGE_LIGHT, label="Well pumping: rest of the valley (districts 24–27, 35)")],
    loc="upper right", ncol=1, frameon=True, framealpha=1, edgecolor="white", fontsize=8.6,
    handlelength=1.2, borderaxespad=0.2)

# ---- bottom: unconfined aquifer storage change
chg = kaf(d.unconfined_storage_change_af)
bot.bar(x, chg, width=0.5, color=NEUTRAL, zorder=2)
bot.axhline(0, color=INK, lw=0.9, zorder=3)
for i, v in enumerate(chg):
    bot.text(i, v + (4 if v >= 0 else -4), f"{v:+.0f}".replace("-", "−"), ha="center",
             va="bottom" if v >= 0 else "top", fontsize=9, color=INK)
bot.set_ylim(-100, 75)
bot.set_ylabel("Thousand acre-feet", fontsize=9.5)
bot.grid(axis="y", color=GRID, zorder=0)
bot.spines["left"].set_visible(False)
bot.tick_params(axis="y", length=0)
bot.set_title("Change in unconfined aquifer storage, Sept. 1 to Sept. 1", fontsize=11, loc="left", pad=8)
last = d.unconfined_storage_since_1976_af.iloc[-1] / 1e6
bot.text(1.0, 1.04, f"Total since 1976: −{abs(last):.2f} million acre-feet (record low, Sept. 2026)",
         transform=bot.transAxes, ha="right", va="bottom", fontsize=8.8, color=INK2)
bot.set_xticks(x)
bot.set_xticklabels(labels, fontsize=10)
bot.set_xlabel("Water year", fontsize=9.5)

fig.text(0.012, 0.965, "San Luis Valley: river diversions, well pumping and the shallow aquifer, 2022–2026",
         fontsize=13.5, fontweight="bold", ha="left")
fig.text(0.012, 0.935, "Diversions swing with river flow; pumping holds near 375–450 thousand acre-feet a year. "
         "The shallow aquifer gained only in wet 2023.", fontsize=10, color=INK, ha="left")

fig.text(0.012, 0.012, (
    "Sources: Colorado Division of Water Resources diversion and well records (HydroBase); unconfined storage from Davis Engineering "
    "for the Rio Grande Water Conservation District\n"
    "(Subdistrict No. 1 2025 Annual Report; Sept. 2026 as reported by the Alamosa Citizen, Oct. 20, 2026). "
    "2026 records are provisional and include one district 25 well reporting 10,820 acre-feet.\n"
    "The three measures cover different areas and slightly different years: diversions are mainstem headgates only, Oct–Sep "
    "(tributaries, ditches above Del Norte and\n"
    "daily-only headgates excluded); pumping is every metered well in Division 3, by CDWR's annual well record; "
    "storage covers the north-central valley study area.\n"
    "They are not a water budget. Storage also rises and falls with canal recharge, rain, natural inflow and Closed Basin "
    "Project pumping."),
    fontsize=7.4, color=INK2, ha="left", va="bottom", linespacing=1.45)

fig.savefig(OUT)
print(f"wrote {OUT}")
