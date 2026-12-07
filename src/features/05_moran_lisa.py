"""Üye A | Global Moran's I + LISA küme haritası (unit_tl_m2 ve ln(unit_tl_m2))"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import geopandas as gpd, matplotlib, numpy as np
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from esda.moran import Moran, Moran_Local
from libpysal.weights import KNN
from src.common import ROOT, cfg, path

pts = gpd.read_file(path("value_points_gpkg")).to_crs(cfg()["crs_proj"])
pts["log_u"] = np.log(pts["unit_tl_m2"])
w = KNN.from_dataframe(pts, k=8); w.transform = "r"
out = {}
for col in ("unit_tl_m2", "log_u"):
    mi = Moran(pts[col].values, w, permutations=999)
    out[col] = {"I": float(mi.I), "E_I": float(mi.EI), "z_sim": float(mi.z_sim), "p_sim": float(mi.p_sim)}
lisa = Moran_Local(pts["log_u"].values, w, permutations=999, seed=42)
lab = np.where(lisa.p_sim < 0.05, np.array(["", "HH", "LH", "LL", "HL"])[lisa.q], "Anlamsız")
pts["lisa"] = lab
out["lisa_counts"] = {k: int(v) for k, v in pts["lisa"].value_counts().items()}
tdir, fdir = ROOT / "reports/tables", ROOT / "reports/figures"
tdir.mkdir(parents=True, exist_ok=True); fdir.mkdir(parents=True, exist_ok=True)
(tdir / "moran_summary.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
pts[["point_id", "lisa"]].to_csv(tdir / "lisa_clusters.csv", index=False)

colors = {"HH": "#d7191c", "LL": "#2c7bb6", "HL": "#fdae61", "LH": "#abd9e9", "Anlamsız": "#cccccc"}
fig, ax = plt.subplots(figsize=(8, 8))
if path("vectors_gpkg").exists():
    try:
        gpd.read_file(path("vectors_gpkg"), layer="ilce_siniri").to_crs(cfg()["crs_proj"]).boundary.plot(ax=ax, color="k", lw=.7)
    except Exception:
        pass
for k, col in colors.items():
    s = pts[pts["lisa"] == k]
    ax.scatter(s.geometry.x, s.geometry.y, s=18, c=col, label=f"{k} ({len(s)})", edgecolors="k", linewidths=.2)
ax.set_title(f"LISA (ln TL/m²) | Moran's I = {out['log_u']['I']:.3f}, p = {out['log_u']['p_sim']:.3f}")
ax.legend(); ax.set_aspect("equal"); plt.tight_layout(); plt.savefig(fdir / "lisa_map.png", dpi=150)
print(json.dumps(out, indent=2, ensure_ascii=False))