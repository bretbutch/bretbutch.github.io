#!/usr/bin/env python3
"""Draft map: San Luis Valley groundwater response areas, 2025 well pumping and modeled river depletions.

Inputs (data/slv/):
  response_areas_rgdss.geojson  RGDSS response areas (CDSS RGDSS_MODEL_SHAPEFILES, Div3_Response_Areas, May 2025)
  wells_pumping_2025.csv        CDWR annual well records ("Total (Diversion)"), 2025, with coordinates
  headgates_telemetered.csv     the 29 telemetered headgates on the river schematic's SLV card
  rivers_nldi.geojson           USGS NLDI flowlines
  response_area_summary_2025.csv  pumping by area plus subdistrict-reported consumption and depletions

Writes images/slv/3_response_areas_map.png.
"""
import csv
import json
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon as MplPolygon
from pyproj import Transformer
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data" / "slv"
OUT = ROOT / "images" / "slv" / "3_response_areas_map.png"

ORANGE, RIVER, INK, INK2, EDGE = "#bc7b2f", "#2b5876", "#1a1a1a", "#555555", "#8a959b"
# Sequential blue steps for depletion of the Rio Grande + Conejos (AF, 2025 plan year)
STEPS = [(100, "#e3eef6", "under 100"), (1000, "#b5d2e8", "100–1,000"),
         (3000, "#6aa3cf", "1,000–3,000"), (1e9, "#1d6194", "over 3,000")]
NO_REPORT = "#f4f4f2"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "savefig.dpi": 200,
                     "savefig.facecolor": "white"})
utm = Transformer.from_crs("EPSG:4326", "EPSG:26913", always_xy=True)


def to_utm(coords):
    xs, ys = utm.transform([c[0] for c in coords], [c[1] for c in coords])
    return np.column_stack([xs, ys])


summary = {r["response_area"]: r for r in csv.DictReader(open(D / "response_area_summary_2025.csv"))}
areas = json.load(open(D / "response_areas_rgdss.geojson"))["features"]
rivers = json.load(open(D / "rivers_nldi.geojson"))["features"]
wells = list(csv.DictReader(open(D / "wells_pumping_2025.csv")))
headgates = list(csv.DictReader(open(D / "headgates_telemetered.csv")))

fig = plt.figure(figsize=(13.5, 11.2))
ax = fig.add_axes([0.0, 0.125, 0.64, 0.76])


def river_depletion(name):
    s = summary.get(name.replace(" 1", "").replace(" 2", "") if name.startswith("Rio Grande Alluvium") else name)
    if not s or s["modeled_depletion_total_af"] == "":
        return None
    return float(s["depletion_rio_grande_af"]) + float(s["depletion_conejos_af"])


def fill_for(v):
    if v is None:
        return NO_REPORT
    for lim, col, _ in STEPS:
        if v < lim:
            return col


bounds = []
for f in areas:
    zone = f["properties"]["zone"]
    geom = shape(f["geometry"])
    polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
    col = fill_for(river_depletion(zone))
    for p in polys:
        xy = to_utm(list(p.exterior.coords))
        bounds.append(xy)
        ax.add_patch(MplPolygon(xy, closed=True, facecolor=col, edgecolor=EDGE, lw=0.8, zorder=1))

allxy = np.vstack(bounds)
pad = 4000
xmin, ymin = allxy.min(axis=0) - pad
xmax, ymax = allxy.max(axis=0) + pad

for f in rivers:
    xy = to_utm(f["geometry"]["coordinates"])
    main = f["properties"]["river"] in ("rio_grande", "conejos")
    ax.plot(xy[:, 0], xy[:, 1], color=RIVER, lw=2.0 if main else 1.0, solid_capstyle="round", zorder=3)

# Wells: marker area proportional to 2025 pumping
wx, wy = utm.transform([float(w["lon"]) for w in wells], [float(w["lat"]) for w in wells])
waf = np.array([float(w["pumping_2025_af"]) for w in wells])
SCALE = 0.05  # points^2 per acre-foot
order = np.argsort(-waf)
ax.scatter(np.array(wx)[order], np.array(wy)[order], s=np.clip(waf[order], 0, None) * SCALE + 0.6,
           color=ORANGE, alpha=0.55, edgecolor="white", linewidth=0.25, zorder=4)

hx, hy = utm.transform([float(h["lon"]) for h in headgates], [float(h["lat"]) for h in headgates])
ax.scatter(hx, hy, marker="^", s=30, color=INK, edgecolor="white", linewidth=0.6, zorder=5)

# Area labels (hand-placed, lon/lat) with pumping and river depletion
LABELS = {
    "Subdistrict 1 RA": ("Closed Basin\n(Subdistrict 1)", -106.03, 37.83),
    "Alamosa / La Jara": ("Alamosa–La Jara\n(Subdistrict 6)", -106.13, 37.33),
    "Saguache": ("Saguache\n(Subdistrict 5)", -106.20, 38.08),
    "Conejos": ("Conejos\n(Subdistrict 3)", -105.96, 37.13),
    "Rio Grande Alluvium": ("Rio Grande alluvium\n(Subdistrict 2)", -106.55, 37.58),
    "San Luis": ("San Luis Creek\n(Subdistrict 4)", -105.83, 38.03),
    "Trinchera": ("Trinchera", -105.40, 37.40),
    "Costilla": ("Costilla", -105.47, 37.13),
    "Closed Basin Project": ("Closed Basin\nProject", -105.78, 37.66),
}
for key, (title, lon, lat) in LABELS.items():
    s = summary[key]
    x, y = utm.transform(lon, lat)
    lines = f"pumped {float(s['metered_pumping_cdwr_af']) / 1000:,.1f}k AF"
    if s["modeled_depletion_total_af"] != "":
        dep = float(s["depletion_rio_grande_af"]) + float(s["depletion_conejos_af"])
        lines += f"\nriver depletion {dep / 1000:,.1f}k AF" if abs(dep) >= 50 else "\nriver depletion ≈ 0"
    elif key == "Closed Basin Project":
        lines = "pumps water to the\nRio Grande"
    else:
        lines += "\ndepletion not reported"
    ax.text(x, y, title, ha="center", va="bottom", fontsize=8.6, fontweight="bold", color=INK, zorder=6,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.75))
    ax.text(x, y - 600, lines, ha="center", va="top", fontsize=7.8, color=INK, zorder=6,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.75))

for name, lon, lat in [("Rio Grande", -106.47, 37.705), ("Conejos River", -106.12, 37.07),
                       ("Del Norte", -106.36, 37.68), ("Lobatos", -105.76, 37.08), ("Alamosa", -105.87, 37.47)]:
    x, y = utm.transform(lon, lat)
    if name in ("Rio Grande", "Conejos River"):
        ax.text(x, y, name, fontsize=8.6, color=RIVER, style="italic", ha="center", zorder=6)

ax.set_xlim(xmin, xmax)
ax.set_ylim(ymin, ymax)
ax.set_aspect("equal")
ax.axis("off")

# Scale bar (20 km)
sx, sy = xmin + 6000, ymin + 6000
ax.plot([sx, sx + 20000], [sy, sy], color=INK, lw=2)
ax.text(sx + 10000, sy + 1200, "20 km", ha="center", va="bottom", fontsize=8.5, color=INK)

fill_handles = [Patch(facecolor=c, edgecolor=EDGE, label=f"{lab} AF") for _, c, lab in STEPS]
fill_handles.append(Patch(facecolor=NO_REPORT, edgecolor=EDGE, label="not reported"))
fig.legend(handles=fill_handles, title="Modeled depletion of the Rio Grande\nand Conejos, 2025 plan year",
           loc="upper left", bbox_to_anchor=(0.665, 0.86), frameon=False, fontsize=9.2, title_fontsize=9.6,
           alignment="left")
size_handles = [Line2D([], [], ls="", marker="o", markersize=np.sqrt(v * SCALE + 0.6), color=ORANGE, alpha=0.55,
                       markeredgecolor="white", label=f"{v:,} AF") for v in (100, 500, 2000)]
other = [Line2D([], [], color=RIVER, lw=2, label="Rio Grande, Conejos"),
         Line2D([], [], color=RIVER, lw=1, label="Tributaries"),
         Line2D([], [], ls="", marker="^", color=INK, markersize=6, label="Telemetered headgates (29)")]
fig.legend(handles=size_handles + other, title="Metered well pumping, 2025", loc="upper left",
           bbox_to_anchor=(0.665, 0.62), frameon=False, fontsize=9.2, title_fontsize=9.6, alignment="left",
           labelspacing=1.0)

# Table in the right column: 2025 pumping, net consumption and river depletion by response area
TABLE = [("Closed Basin (1)", "Subdistrict 1 RA"), ("Alamosa–La Jara (6)", "Alamosa / La Jara"),
         ("Saguache (5)", "Saguache"), ("Conejos (3)", "Conejos"), ("Rio Grande alluvium (2)", "Rio Grande Alluvium"),
         ("San Luis Creek (4)", "San Luis")]
tx, ty, dy = 0.665, 0.365, 0.026
cols = [(tx, "left"), (tx + 0.16, "right"), (tx + 0.215, "right"), (tx + 0.27, "right"), (tx + 0.315, "right")]
fig.text(tx, ty + 0.05, "2025, thousand acre-feet", fontsize=9.6, color=INK, ha="left", fontweight="bold")
for (x, ha), head in zip(cols, ["Response area\n(subdistrict)", "Pumped", "Net\nconsumed", "River\ndepletion", "Share"]):
    fig.text(x, ty + 0.012, head, fontsize=8.4, color=INK2, ha=ha, va="bottom", linespacing=1.2)
fig.add_artist(Line2D([tx, tx + 0.315],[ty + 0.008, ty + 0.008], color=INK2, lw=0.6, transform=fig.transFigure))
for i, (label, key) in enumerate(TABLE):
    s = summary[key]
    dep = float(s["depletion_rio_grande_af"]) + float(s["depletion_conejos_af"])
    cu = float(s["net_gw_consumptive_use_af"])
    vals = [label, f"{float(s['metered_pumping_cdwr_af']) / 1000:,.1f}", f"{cu / 1000:,.1f}",
            f"{max(dep, 0) / 1000:,.1f}", f"{max(dep, 0) / cu:.0%}"]
    for (x, ha), v in zip(cols, vals):
        fig.text(x, ty - (i + 0.85) * dy, v, fontsize=8.8, color=INK, ha=ha, va="center")
fig.text(tx, ty - 7.1 * dy, (
    "Pumped: all metered wells in the area (CDWR).\n"
    "Net consumed: subdistrict wells' consumptive use minus\nrecharge credit (subdistrict reports).\n"
    "River depletion: Rio Grande + Conejos, modeled.\n"
    "Share: river depletion ÷ net consumed."), fontsize=7.8, color=INK2, ha="left", va="top", linespacing=1.4)

fig.text(0.012, 0.965, "San Luis Valley: where wells pump, and which pumping reaches the river",
         fontsize=13.5, fontweight="bold", ha="left")
fig.text(0.012, 0.938, "Dots are metered wells sized by 2025 pumping. Shading is the state groundwater model's estimate of how much "
         "that pumping\ndepletes the Rio Grande and Conejos. The Closed Basin pumps the most but barely touches the river.",
         fontsize=9.6, color=INK, ha="left", va="top", linespacing=1.4)
fig.text(0.012, 0.012, (
    "Sources: response areas from the Rio Grande Decision Support System groundwater model (CDSS, Div3_Response_Areas, May 2025); "
    "well pumping from Colorado\nDivision of Water Resources annual well records, 2025 (about 4,300 metered wells); "
    "modeled net stream depletions and net groundwater consumptive use from the\n2025 annual reports of RGWCD Subdistricts 1–6 "
    "(plan year May 2025–April 2026). Depletions are model estimates for the subdistrict's own wells, not measurements;\n"
    "pumping counts every metered well inside each area, so it can differ from a subdistrict's reported total. "
    "Rivers: USGS NLDI flowlines.\nTrinchera, Costilla and Blanca Wildlife Area depletions were not found in a published report. "
    "Negative depletions (river gains) are counted as reported."),
    fontsize=7.2, color=INK2, ha="left", va="bottom", linespacing=1.45)

fig.savefig(OUT)
print(f"wrote {OUT}")
