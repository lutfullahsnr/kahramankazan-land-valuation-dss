"""Rapor için fiyat endeksi haritası (reports/figures/fiyat_endeksi_haritasi.png).

Yalnızca depodaki data/grid/grid_predictions.gpkg ve data/raw_layers/vectors/osm.gpkg'yi okur; ağ erişimi yoktur.
Kullanım: python src/models/plot_index_map.py   (predict_grid.py sonrasında)
"""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import geopandas as gpd
import numpy as np

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]; out = root / "reports/figures/fiyat_endeksi_haritasi.png"
gp = root / "data/grid/grid_predictions.gpkg"
g = gpd.read_file(gp, layer="grid"); m = gpd.read_file(gp, layer="mahalle_index")
osm = root / "data/raw_layers/vectors/osm.gpkg"
ilce = gpd.read_file(osm, layer="ilce_siniri").to_crs(g.crs)
d750 = gpd.clip(gpd.read_file(osm, layer="d750").to_crs(g.crs), ilce)
mer = gpd.read_file(osm, layer="ilce_merkezi").to_crs(g.crs)
m = m.to_crs(g.crs)

# Uygulamadaki sınıflar; medyan=100 nötr gri, iki kol eşit basamaklı (mavi düşük, kırmızı yüksek)
bins = [-np.inf, 50, 80, 120, 200, np.inf]
labels = ["< 50", "50–80", "80–120 (medyan çevresi)", "120–200", "≥ 200"]
colors = ["#257de0", "#9cc3ef", "#efefef", "#f4a3a3", "#ec4647"]
g["cls"] = np.digitize(g["price_index"], bins[1:-1])
INK, INK2 = "#191919", "#666666"

fig, ax = plt.subplots(figsize=(9, 9.6), dpi=200)
for i, c in enumerate(colors):
    sub = g[g.cls == i]
    if len(sub): sub.plot(ax=ax, color=c, linewidth=0)
m.boundary.plot(ax=ax, color="#9c9c9c", linewidth=0.4)
ilce.boundary.plot(ax=ax, color=INK, linewidth=1.0)
d750.plot(ax=ax, color=INK, linewidth=1.6, linestyle=(0, (4, 2)))
mer.plot(ax=ax, color=INK, marker="*", markersize=110, zorder=5, edgecolor="white", linewidth=0.8)

# Seçici doğrudan etiketler: rapordaki en yüksek/en düşük 5 mahalle
ms = m.dropna(subset=["mahalle"]).sort_values("price_index")
lab = list(ms.head(5).mahalle) + list(ms.tail(5).mahalle)
OFF = {"Yayalar": (-1800, 900), "Yakupderviş": (1200, -900), "Atatürk": (-2200, 0), "Satıkadın": (1600, 500)}
for _, r in ms[ms.mahalle.isin(lab)].iterrows():
    p = r.geometry.representative_point()
    dx, dy = OFF.get(r.mahalle, (0, 0))
    ax.annotate(f"{r.mahalle} ({r.price_index:.0f})", (p.x + dx, p.y + dy), fontsize=7, color=INK, ha="center",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))

n = [int((g.cls == i).sum()) for i in range(5)]
h = [Patch(facecolor=c, edgecolor="#9c9c9c", linewidth=0.5, label=f"{l}  ({k:,} hücre)".replace(",", "."))
     for c, l, k in zip(colors, labels, n)]
h += [plt.Line2D([], [], color=INK, linewidth=1.6, linestyle=(0, (4, 2)), label="D750"),
      plt.Line2D([], [], color=INK, marker="*", linestyle="", markersize=10, label="İlçe merkezi (OSM)")]
leg = ax.legend(handles=h, loc="lower right", fontsize=8, title="Fiyat endeksi (ilçe medyanı = 100)",
                title_fontsize=8.5, frameon=True, framealpha=0.95, edgecolor="#cccccc")
for t in leg.get_texts(): t.set_color(INK)

x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim(); W, H = x1 - x0, y1 - y0
sx, sy = x0 + W * 0.03, y0 + H * 0.05
ax.plot([sx, sx + 5000], [sy, sy], color=INK, linewidth=2)
ax.text(sx + 2500, sy + H * 0.012, "5 km", ha="center", fontsize=8, color=INK)
ax.annotate("K", xy=(sx + 1000, y0 + H * 0.24), xytext=(sx + 1000, y0 + H * 0.16),
            ha="center", va="top", fontsize=10, color=INK, arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.2))
ax.set_axis_off()
ax.set_title("Kahramankazan arazi fiyat endeksi, 250 m ızgara (model v013)", fontsize=11, color=INK, loc="left")
fig.text(0.02, 0.015, f"Tarla senaryosu (4.318,5 m², KAKS 0); 9.836 hücre; medyan tahmin 1.337,6 TL/m² = 100. "
         "Kaynak: data/grid/grid_predictions.gpkg, OSM.\nİlan (istenen) fiyatlarına dayalı göreli konum değeridir; resmî ekspertiz değildir.",
         fontsize=7, color=INK2)
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(out, facecolor="white"); print(out, n)
