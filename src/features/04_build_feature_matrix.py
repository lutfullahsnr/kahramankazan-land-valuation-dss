"""Üye B | K1 + K2b + K3 -> features_table.parquet, feature_columns.json, regression_dataset.csv, data_dictionary.md"""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import geopandas as gpd, numpy as np, pandas as pd
from src.common import cfg, path, rasters_are_dummy
from src.features.featlib import ATTR_CAT, ATTR_NUM, attr_frame, compute_features
from src.features.vectorlib import VectorStack

DOC = {
    "m2_log": ("ln(m²)", "İlan"), "kaks": ("Emsal/KAKS (tarla, bağ-bahçe: 0)", "İlan"), "gabari": ("Gabari (m)", "İlan"),
    "kaks_eksik": ("KAKS bilgisi yok bayrağı (0/1)", "İlan"), "imar_durumu": ("İmar durumu (kategorik)", "İlan"),
    "tapu_durumu": ("Tapu durumu (kategorik)", "İlan"), "kimden": ("İlan sahibi türü (kategorik)", "İlan"),
    "ndvi_": ("NDVI, r m buffer ortalaması", "Sentinel-2 SR, GEE, 10 m->30 m"),
    "ndbi_": ("NDBI, r m buffer ortalaması", "Sentinel-2 SR, GEE, 20 m->30 m"),
    "mndwi_": ("MNDWI, r m buffer ortalaması", "Sentinel-2 SR, GEE, 20 m->30 m"),
    "viirs_ntl_": ("Gece ışığı avg_rad, r m buffer", "VIIRS DNB aylık, GEE, ~463 m"),
    "slope_": ("Eğim (derece), r m buffer", "SRTM 30 m, GEE"), "builtup_": ("Yapılaşmış alan oranı (0-1), r m buffer", "ESA WorldCover 2021"),
    "elev_pt": ("Yükseklik (m), nokta", "SRTM 30 m"), "elev_mean_1000": ("Yükseklik (m), 1000 m buffer ort.", "SRTM 30 m"),
    "lc_": ("500 m buffer içinde arazi örtüsü payı (0-1)", "ESA WorldCover 2021"),
    "dist_": ("En yakın nesneye mesafe (m, EPSG:32636)", "OSM"), "n_": ("1000 m içindeki nesne sayısı", "OSM"),
}


def describe(c):
    for k in sorted(DOC, key=len, reverse=True):
        if c == k or (k.endswith("_") and c.startswith(k)):
            return DOC[k]
    return ("", "")


def main(corr_thr, nan_thr):
    crs = cfg()["crs_proj"]
    pts = gpd.read_file(path("value_points_gpkg")).to_crs(crs).reset_index(drop=True)
    xy = np.c_[pts.geometry.x, pts.geometry.y]
    ras = pd.read_parquet(path("raster_features"))
    vec = VectorStack().features(xy); vec.insert(0, "point_id", pts["point_id"].values)
    base = pts[["point_id", "mahalle", "lat", "lon", "x", "y", "unit_tl_m2"]].copy()
    tbl = (base.merge(ras, on="point_id", how="left", validate="1:1")
           .merge(vec, on="point_id", how="left", validate="1:1"))
    tbl = pd.concat([tbl, attr_frame(pts)], axis=1)
    cand = [c for c in ras.columns if c != "point_id"] + [c for c in vec.columns if c != "point_id"]
    drop = {}
    for c in cand:
        if tbl[c].isna().mean() > nan_thr: drop[c] = f"NaN>{int(nan_thr * 100)}%"
        elif tbl[c].nunique() <= 1: drop[c] = "sabit"
    keep = [c for c in cand if c not in drop]
    cor = tbl[keep].corr().abs()
    for i, c in enumerate(keep):
        if c in drop: continue
        for d in keep[i + 1:]:
            if d not in drop and cor.loc[c, d] > corr_thr: drop[d] = f"|r|>{corr_thr} ({c})"
    keep = [c for c in cand if c not in drop]
    cols = {"numeric": keep + ATTR_NUM, "categorical": ATTR_CAT, "dropped": drop, "dummy_inputs": rasters_are_dummy()}
    # eğitim/uygulama tutarlılık testi: aynı noktalar canlı fonksiyondan da aynı çıkmalı
    chk = compute_features(xy[:15], pts.iloc[:15]); both = [c for c in keep if c in chk.columns]
    diff = float(np.nanmax(np.abs(chk[both].values.astype(float) - tbl.loc[:14, both].values.astype(float))))
    print(f"Tutarlılık testi max fark: {diff:.2e}")
    assert diff < 1e-3, "raster_features.parquet ile canlı hesap uyuşmuyor (A'nın rasterlarını/buffer'larını kontrol edin)"
    tbl.to_parquet(path("features_table", mkdir=True), index=False)
    path("feature_columns").write_text(json.dumps(cols, indent=2, ensure_ascii=False), encoding="utf-8")
    tbl[["point_id", "lat", "lon", "x", "y", "unit_tl_m2"] + cols["numeric"] + ATTR_CAT].to_csv(
        path("features_table").parent / "regression_dataset.csv", index=False)
    lines = ["# Veri Sözlüğü", "", "| Sütun | Birim/Tip | Kaynak |", "|---|---|---|",
             "| point_id | metin | Proje (anonim kimlik) |", "| lat, lon | derece (EPSG:4326) | İlan konumu (elle) |",
             "| x, y | m (EPSG:32636) | lat/lon'dan türetildi |", "| unit_tl_m2 | TL/m² (hedef) | fiyat_tl / m2 |"]
    for c in cols["numeric"] + ATTR_CAT:
        d, s = describe(c); lines.append(f"| {c} | {d} | {s} |")
    lines += ["", f"Elenen öznitelikler ({len(drop)}): " + ", ".join(f"`{k}` ({v})" for k, v in drop.items())]
    (path("features_table").parent / "data_dictionary.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"{len(tbl)} satır, {len(cols['numeric'])} sayısal + {len(ATTR_CAT)} kategorik öznitelik; elenen: {len(drop)}")
    if rasters_are_dummy(): print("UYARI: SAHTE raster girdileri!")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--corr", type=float, default=0.97); ap.add_argument("--nan", type=float, default=0.2)
    a = ap.parse_args(); main(a.corr, a.nan)