"""Üye B | K1 + K2b + K3 -> features_table.parquet, feature_columns.json, regression_dataset.csv, data_dictionary.md
ve öznitelik eklenmiş value_points.gpkg (01_clean_anonymize.py tekrar çalışırsa bu betik de yeniden çalıştırılmalı)."""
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


S2_RGB_NOTE = ("Çalışma alanı görseli: `reports/figures/sentinel2_rgb_kahramankazan.png` — Sentinel-2 True Color (B4-B3-B2) RGB, "
               "Google Earth Engine; görüntü tarihi **2026-09-12**. Yalnızca görselleştirme içindir, model özniteliği değildir.")

# Shapefile (<= 10 karakter) kısaltmaları: önce tam eşleşmeler (01_clean_anonymize.py ile aynı), sonra sırayla önek/sonek kuralları
SHP_EXACT = {"ilan_tarihi": "ilan_trh", "imar_durumu": "imar", "tapu_durumu": "tapu", "unit_tl_m2": "unit_tlm2",
             "kaks_eksik": "kaks_eks", "dist_ilce_merkezi": "d_merkez", "koordinat_yontemi": "koord_yon",
             "koordinat_kalitesi": "koord_kal", "kaks_kaynagi": "kaks_kay"}
SHP_RULES = [("dist_", "d_"), ("viirs_ntl_", "ntl_"), ("builtup_", "bu_"), ("lc_green", "lcgrn"), ("lc_", "lc"), ("_1000", "_1k")]


def shp_names(cols):
    out, used = {}, set()
    for c in cols:
        s = SHP_EXACT.get(c)
        if s is None:
            s = c
            for a, b in SHP_RULES:
                s = s.replace(a, b)
        s = s[:10]
        k = 1
        while s in used:   # kısaltma çakışırsa sonuna sayı ekle
            s = f"{s[:8]}{k:02d}"; k += 1
        used.add(s); out[c] = s
    return out


# Sözlükteki "Tarih" sütunu: öznitelik öneki -> rasters_manifest.json katmanı (tarih aralığı manifestten okunur)
RASTER_OF = {"ndvi_": "ndvi", "ndbi_": "ndbi", "mndwi_": "mndwi", "viirs_ntl_": "viirs_ntl", "slope_": "slope",
             "builtup_": "builtup", "elev_": "dem", "lc_": "landcover"}


def _match(c, keys):
    for k in sorted(keys, key=len, reverse=True):
        if c == k or (k.endswith("_") and c.startswith(k)):
            return k
    return None


def describe(c):
    k = _match(c, DOC)
    return DOC[k] if k else ("", "")


def raster_resolutions():
    """Sözlükteki "Çözünürlük" sütunu: rasters_manifest.json'daki özgün ve hedef çözünürlük (m)."""
    if not path("rasters_manifest").exists():
        return {}
    out = {}
    for n, v in json.loads(path("rasters_manifest").read_text(encoding="utf-8")).get("layers", {}).items():
        nat, tgt = v.get("native_resolution_m"), v.get("target_resolution_m")
        out[n] = (f"{nat} m (yerel raster: {tgt} m)" if nat and tgt and nat != tgt else f"{nat or tgt} m") if (nat or tgt) else ""
    return out


def resolution_of(c, res):
    k = _match(c, RASTER_OF)
    if k:
        return res.get(RASTER_OF[k], "")
    if c.startswith(("dist_", "n_")):
        return "vektör (OSM nokta/çizgi/poligon)"
    return "nokta (ilan konumu)"


def source_dates(pts):
    """Tarih bilgileri: raster katmanları ve OSM indirme tarihi manifestlerden, ilan tarihleri value_points'ten."""
    ras, vec = {}, ""
    if path("rasters_manifest").exists():
        ras = {n: v.get("date_range", "") for n, v in json.loads(path("rasters_manifest").read_text(encoding="utf-8")).get("layers", {}).items()}
    if path("vectors_manifest").exists():
        vec = json.loads(path("vectors_manifest").read_text(encoding="utf-8")).get("downloaded", "")
    d = pd.to_datetime(pts["ilan_tarihi"], errors="coerce") if "ilan_tarihi" in pts else pd.Series(dtype="datetime64[ns]")
    ilan = f"ilan tarihleri {d.min():%Y-%m-%d} .. {d.max():%Y-%m-%d}" if d.notna().any() else ""
    return ras, (f"OSM indirme {vec}" if vec else ""), ilan


def date_of(c, dates):
    ras, vec, ilan = dates
    k = _match(c, RASTER_OF)
    if k:
        return ras.get(RASTER_OF[k], "")
    if c.startswith(("dist_", "n_")):
        return vec
    return ilan


def write_dictionary(pts, cols, drop, shp_map):
    """data_dictionary.md: her sütunun adı, birimi/tipi, kaynağı, çözünürlüğü ve tarihi."""
    dates, res = source_dates(pts), raster_resolutions()
    ilan_res = "nokta (ilan konumu)"
    lines = ["# Veri Sözlüğü", "", "| Sütun | Birim/Tip | Kaynak | Çözünürlük | Tarih |", "|---|---|---|---|---|",
             f"| point_id | metin | Proje (anonim kimlik; İlan No/URL yalnızca özel rapor ekinde) | - | {dates[2]} |",
             f"| ilan_tarihi | tarih (YYYY-AA-GG); yalnızca value_points | İlan | - | {dates[2]} |",
             f"| mahalle | Mahalle adı (kategorik); model özniteliği ve mekânsal CV blok birimi | İlan | {ilan_res} | {dates[2]} |",
             f"| m2 | Parsel alanı (m²); yalnızca value_points (modelde m2_log) | İlan | {ilan_res} | {dates[2]} |",
             f"| fiyat_tl | İstenen toplam fiyat (TL); yalnızca value_points | İlan | {ilan_res} | {dates[2]} |",
             f"| latitude, longitude (value_points: lat, lon) | derece (EPSG:4326) | İlan konumu (elle) | nokta (parsel merkezi, elle) | {dates[2]} |",
             "| x, y | m (EPSG:32636) | latitude/longitude'dan türetildi | nokta | - |",
             f"| unit_tl_m2 | TL/m² (hedef) | fiyat_tl / m2 | {ilan_res} | {dates[2]} |"]
    for c in cols["numeric"] + ATTR_CAT:
        d, s = describe(c); lines.append(f"| {c} | {d} | {s} | {resolution_of(c, res)} | {date_of(c, dates)} |")
    lines += ["", "Çözünürlük: raster öznitelikleri için kaynak verinin özgün çözünürlüğü ve depodaki yerel rasterın çözünürlüğü "
              "(`rasters_manifest.json`); OSM öznitelikleri vektör geometrilerden hesaplanır."]
    lines += ["", f"Elenen öznitelikler ({len(drop)}): " + ", ".join(f"`{k}` ({v})" for k, v in drop.items())]
    lines += ["", "## value_points.shp sütun adları", "",
              "Shapefile biçimi sütun adlarını 10 karakterle sınırladığı için `value_points.shp` içinde şu kısaltmalar kullanılır "
              "(`value_points.gpkg` tam adları kullanır):", "", "| Tam ad | Shapefile adı |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in shp_map.items() if k != v]
    lines += ["", S2_RGB_NOTE]
    (path("features_table").parent / "data_dictionary.md").write_text("\n".join(lines), encoding="utf-8")


def dict_only():
    """Yalnızca data_dictionary.md'yi mevcut feature_columns.json ve value_points.gpkg'den yeniden üretir (diğer çıktılara dokunmaz)."""
    pts = gpd.read_file(path("value_points_gpkg"))
    cols = json.loads(path("feature_columns").read_text(encoding="utf-8"))
    write_dictionary(pts, cols, cols.get("dropped", {}), shp_names([c for c in pts.columns if c != "geometry"]))
    print("data_dictionary.md güncellendi (--dict-only)")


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
    # Şartname adlandırması: latitude/longitude. point_id = anonim ilan kimliği (İlan No yalnızca özel rapor ekinde).
    # mahalle: feature_columns.json'da yok ama model kategorik öznitelik olarak kullanıyor (models/*/feature_list.json).
    tbl[["point_id", "lat", "lon", "x", "y", "unit_tl_m2"] + cols["numeric"] + ATTR_CAT + ["mahalle"]].rename(
        columns={"lat": "latitude", "lon": "longitude"}).to_csv(path("features_table").parent / "regression_dataset.csv", index=False)
    # value_points.gpkg: kamuya açık ilan sütunları + tüm model öznitelikleri (şartname: "tüm öznitelikleri içeren noktalar").
    # Önceki çalıştırmadan kalan öznitelik sütunları atılıp yeniden yazılır (betik tekrar çalıştırılabilir).
    feat_all = set(cand) | set(ATTR_NUM)
    pub = [c for c in pts.columns if c not in feat_all and c != "geometry"]
    add = [c for c in cols["numeric"] + ATTR_CAT if c not in pub]
    vp = pts[pub + ["geometry"]].merge(tbl[["point_id"] + add], on="point_id", how="left", validate="1:1")
    vp = gpd.GeoDataFrame(vp, geometry="geometry", crs=crs)
    vp.to_file(path("value_points_gpkg"), layer="value_points", driver="GPKG")
    # value_points.shp: aynı içerik; Shapefile sütun adları en çok 10 karakter -> kısaltma tablosu sözlüğe yazılır
    shp_map = shp_names([c for c in vp.columns if c != "geometry"])
    vp.rename(columns=shp_map).to_file(path("value_points_gpkg").with_suffix(".shp"), driver="ESRI Shapefile", encoding="utf-8")
    print(f"value_points.gpkg + .shp güncellendi: {len(pub)} ilan sütunu + {len(add)} öznitelik")
    write_dictionary(pts, cols, drop, shp_map)
    print(f"{len(tbl)} satır, {len(cols['numeric'])} sayısal + {len(ATTR_CAT)} kategorik öznitelik; elenen: {len(drop)}")
    if rasters_are_dummy(): print("UYARI: SAHTE raster girdileri!")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--corr", type=float, default=0.97); ap.add_argument("--nan", type=float, default=0.2)
    ap.add_argument("--dict-only", action="store_true", help="yalnızca data_dictionary.md'yi yeniden üret")
    a = ap.parse_args()
    dict_only() if a.dict_only else main(a.corr, a.nan)