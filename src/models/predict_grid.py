"""Üye B | Tüm ilçe grid tahmini (varsayılan 250 m) -> data/grid/grid_predictions.gpkg (katmanlar: grid, mahalle_index) + grid_meta.json
Grid için ilan öznitelikleri SABİT senaryodur (en sık imar türü, o türün medyan m²/KAKS/gabari'si)."""
import argparse, datetime as dt, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import geopandas as gpd, numpy as np, pandas as pd, shapely
from src.common import cfg, path
from src.features.featlib import compute_features, mahalle_of, vector_stack
from src.models.registry import load_current


def _f(v):
    return None if pd.isna(v) else float(v)


def run(cell_m=None, imar=None):
    cell, crs = float(cell_m or cfg()["grid_cell_m"]), cfg()["crs_proj"]
    b = load_current()
    if b is None:
        sys.exit("models/current.json yok; önce train_evaluate.py çalıştırın.")
    vs = vector_stack()
    if "ilce_siniri" not in vs.g:
        sys.exit("osm.gpkg içinde ilce_siniri katmanı yok.")
    poly = vs.g["ilce_siniri"].geometry.union_all(); xmin, ymin, xmax, ymax = poly.bounds
    gx, gy = [v.ravel() for v in np.meshgrid(np.arange(np.floor(xmin / cell) * cell + cell / 2, xmax, cell),
                                              np.arange(np.floor(ymin / cell) * cell + cell / 2, ymax, cell))]
    ok = shapely.contains_xy(poly, gx, gy); gx, gy = gx[ok], gy[ok]; n = len(gx)
    pts = gpd.read_file(path("value_points_gpkg")); imar = imar or pts["imar_durumu"].mode()[0]
    sub = pts[pts["imar_durumu"] == imar]; md = lambda s: s.mode().iloc[0]
    scen = {"imar_durumu": imar, "m2": float(sub["m2"].median()), "kaks": _f(sub["kaks"].median()), "gabari": _f(sub["gabari"].median()),
            "tapu_durumu": md(pts["tapu_durumu"]), "kimden": md(pts["kimden"])}
    attrs = pd.DataFrame({k: [v] * n for k, v in scen.items()})
    print(f"{n} hücre ({cell:.0f} m) hesaplanıyor... senaryo: {scen}")
    F = compute_features(np.c_[gx, gy], attrs)
    lp = b["model"].predict(F[b["features"]["all"]]); c = b["metrics"]["conformal"]
    smear = float(b["metrics"].get("smear_factor", b["metrics"].get("smear", 1.0)))
    pred = np.exp(lp) * smear
    cells = gpd.GeoDataFrame({"cell_id": np.arange(n), "x": gx, "y": gy, "pred_tl_m2": pred,
                              "lo80": np.exp(lp - c["q80"]) * smear, "hi80": np.exp(lp + c["q80"]) * smear,
                              "lo90": np.exp(lp - c["q90"]) * smear, "hi90": np.exp(lp + c["q90"]) * smear,
                              "price_index": 100 * pred / np.median(pred), "mahalle": mahalle_of(np.c_[gx, gy])},
                             geometry=shapely.box(gx - cell / 2, gy - cell / 2, gx + cell / 2, gy + cell / 2), crs=crs)
    med = float(np.median(pred))
    mi = cells.groupby("mahalle")["pred_tl_m2"].agg(median_tl_m2="median", n_cells="count").reset_index()
    mi["price_index"] = 100 * mi["median_tl_m2"] / med
    mg = (vs.g["mahalle_siniri"][["name", "geometry"]].rename(columns={"name": "mahalle"}).merge(mi, on="mahalle", how="left")
          if "mahalle_siniri" in vs.g else gpd.GeoDataFrame(mi))
    out = path("grid_gpkg", mkdir=True)
    if out.exists(): out.unlink()
    cells.to_file(out, layer="grid", driver="GPKG")
    if isinstance(mg, gpd.GeoDataFrame) and "geometry" in mg: mg.to_file(out, layer="mahalle_index", driver="GPKG")
    path("grid_meta").write_text(json.dumps({"model_version": b["metrics"]["version"], "created": dt.datetime.now().isoformat(timespec="seconds"),
                                             "cell_m": cell, "n_cells": n, "median_tl_m2": med, "smear_factor": smear,
                                             "scenario": scen, "dummy_inputs": b["metrics"].get("dummy_inputs")},
                                            indent=2, ensure_ascii=False), encoding="utf-8")
    print("TAMAM ->", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--cell", type=float, default=None); ap.add_argument("--imar", default=None)
    a = ap.parse_args(); run(a.cell, a.imar)