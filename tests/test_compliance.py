"""BSM419 final projesi şartnamesine uyum testleri.

Yalnızca depodaki dosyaları okur; hiçbir çıktıyı yeniden yazmaz ve ağ erişimi gerektirmez.
Çalıştırma (proje ana dizininde):  python -m pytest -q
"""
import json
import re
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
ADVISOR = "Danışman: Dr. Öğr. Üyesi Sohaib K. M. Abujayyab"

# Şartname: satıcı adı/telefon kaydedilmez; İlan No ve URL yalnızca özel rapor ekinde tutulur.
FORBIDDEN_COLS = {"ilan_no", "ilanno", "url", "link", "ilan_url", "ilan_link", "telefon", "tel", "phone", "satici", "satıcı",
                  "satici_adi", "seller", "ad_soyad", "koord_ham", "site", "toplama_tarihi", "not"}
PHONE = re.compile(r"(\+90[\s-]?5\d{2}|\b0?5\d{2}[\s-]\d{3}[\s-]?\d{2}[\s-]?\d{2}\b)")
LISTING_URL = re.compile(r"https?://[^\s\"']*(sahibinden|hepsiemlak|emlakjet|zingat|arabam|letgo)", re.I)


def _features():
    return json.loads((PROC / "feature_columns.json").read_text(encoding="utf-8"))


def _current_metrics():
    ver = json.loads((ROOT / "models" / "current.json").read_text(encoding="utf-8"))["version"]
    return ver, json.loads((ROOT / "models" / ver / "metrics.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ 1) veri ve gizlilik
def test_en_az_300_ilan_ve_tum_formatlar_ayni():
    n = {"csv": len(pd.read_csv(PROC / "value_points.csv")),
         "gpkg": len(gpd.read_file(PROC / "value_points.gpkg")),
         "geojson": len(gpd.read_file(PROC / "value_points.geojson")),
         "shp": len(gpd.read_file(PROC / "value_points.shp")),
         "regression_dataset": len(pd.read_csv(PROC / "regression_dataset.csv"))}
    assert min(n.values()) >= 300, n
    assert len(set(n.values())) == 1, f"katmanlardaki ilan sayıları farklı: {n}"


def test_birim_fiyat_formulu():
    vp = pd.read_csv(PROC / "value_points.csv")
    assert (vp["m2"] > 0).all() and (vp["fiyat_tl"] > 0).all()
    np.testing.assert_allclose(vp["unit_tl_m2"], vp["fiyat_tl"] / vp["m2"], rtol=1e-9)
    rd = pd.read_csv(PROC / "regression_dataset.csv").set_index("point_id")
    np.testing.assert_allclose(rd.loc[vp["point_id"], "unit_tl_m2"].values, vp["unit_tl_m2"].values, rtol=1e-9)


def test_point_id_benzersiz_ve_anonim():
    vp = pd.read_csv(PROC / "value_points.csv")
    assert vp["point_id"].is_unique
    assert vp["point_id"].str.fullmatch(r"P\d{3,}").all(), "point_id anonim P### biçiminde olmalı (İlan No değil)"


@pytest.mark.parametrize("f", ["value_points.csv", "value_points.geojson", "value_points.gpkg", "value_points.shp",
                               "regression_dataset.csv", "features_table.parquet", "raster_features.parquet"])
def test_kamuya_acik_dosyalarda_ozel_sutun_yok(f):
    p = PROC / f
    cols = (pd.read_parquet(p).columns if p.suffix == ".parquet" else
            pd.read_csv(p, nrows=1).columns if p.suffix == ".csv" else gpd.read_file(p).columns)
    bad = {c.lower() for c in cols} & FORBIDDEN_COLS
    assert not bad, f"{f}: yayımlanmaması gereken sütun(lar): {bad}"


def _text_files():
    skip = {".git", ".venv", "venv", "__pycache__", "cache", "private"}
    for p in ROOT.rglob("*"):
        if p.is_file() and not (set(p.relative_to(ROOT).parts) & skip) and p.suffix.lower() in {
                ".csv", ".geojson", ".json", ".md", ".py", ".yaml", ".yml", ".cff", ".txt", ".ipynb"}:
            yield p


def test_metin_dosyalarinda_telefon_veya_ilan_url_yok():
    hits = []
    for p in _text_files():
        if p.name == "test_compliance.py":
            continue
        t = p.read_text(encoding="utf-8", errors="ignore")
        for rx in (PHONE, LISTING_URL):
            m = rx.search(t)
            if m:
                hits.append(f"{p.relative_to(ROOT)}: {m.group(0)}")
    assert not hits, hits


def test_ozel_klasorler_gitignore_kapsaminda():
    gi = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "data/private/" in gi
    assert "docs/private/" in gi, "doldurulmuş özel rapor eki (İlan No/URL) docs/private/ altında tutulmalı ve depoya girmemeli"


# ------------------------------------------------------------------ 2) öznitelikler, sözlük, mekânsal özilişki
def test_en_az_15_oznitelik_ve_kategoriler():
    f = _features()
    feats = f["numeric"] + f["categorical"]
    assert len(feats) >= 15, len(feats)
    for need in ("imar_durumu", "tapu_durumu", "kaks", "gabari", "m2_log"):   # şartnamedeki ilan ayrıntıları
        assert need in feats
    assert any(c.startswith("ndvi") for c in feats) and any(c.startswith("dist_") for c in feats)
    assert f.get("dummy_inputs") is False


def test_regression_dataset_semasi():
    cols = set(pd.read_csv(PROC / "regression_dataset.csv", nrows=1).columns)
    # Şartname 'ilan_no' ister; gizlilik nedeniyle anonim 'point_id' kullanılır (İlan No eşlemesi özel ekte).
    assert {"point_id", "latitude", "longitude", "x", "y", "unit_tl_m2"} <= cols
    f = _features()
    assert set(f["numeric"] + f["categorical"]) <= cols


def test_value_points_gpkg_tum_oznitelikleri_iceriyor():
    cols = set(gpd.read_file(PROC / "value_points.gpkg").columns)
    f = _features()
    assert set(f["numeric"] + f["categorical"]) <= cols


def test_veri_sozlugu_kaynak_tarih_cozunurluk():
    t = (PROC / "data_dictionary.md").read_text(encoding="utf-8")
    header = next(l for l in t.splitlines() if l.startswith("| Sütun"))
    for h in ("Birim", "Kaynak", "Çözünürlük", "Tarih"):
        assert h in header, f"sözlük başlığında '{h}' yok"
    rows = {l.split("|")[1].strip(): l for l in t.splitlines() if l.startswith("| ") and not l.startswith("| Sütun")}
    f = _features()
    for c in f["numeric"] + f["categorical"] + ["unit_tl_m2", "point_id"]:
        assert c in rows, f"sözlükte '{c}' satırı yok"
        cells = [x.strip() for x in rows[c].split("|")[1:-1]]
        assert all(cells[1:4]), f"'{c}' satırında boş birim/kaynak/çözünürlük: {cells}"


def test_moran_ve_lisa_ciktilari():
    mo = json.loads((ROOT / "reports" / "tables" / "moran_summary.json").read_text(encoding="utf-8"))
    for k in ("unit_tl_m2", "log_u"):
        assert {"I", "E_I", "p_sim"} <= set(mo[k])
    assert mo["unit_tl_m2"]["p_sim"] < 0.05
    lisa = pd.read_csv(ROOT / "reports" / "tables" / "lisa_clusters.csv")
    assert len(lisa) == len(pd.read_csv(PROC / "value_points.csv"))
    assert sum(mo["lisa_counts"].values()) == len(lisa)
    assert (ROOT / "reports" / "figures" / "lisa_map.png").exists()
    assert (ROOT / "reports" / "figures" / "sentinel2_rgb_kahramankazan.png").exists()


# ------------------------------------------------------------------ 3) modeller
def test_en_az_uc_model_rf_xgb_lgbm_ve_mekansal_cv():
    ver, m = _current_metrics()
    names = {r["model"] for r in m["comparison"]}
    assert {"RandomForest", "XGBoost", "LightGBM"} <= names, names
    for r in m["comparison"]:
        assert np.isfinite(r["r2_tl"]) and np.isfinite(r["rmse_tl"])
    assert "blok" in m["cv"]["type"] and m["cv"]["outer_folds"] >= 3
    assert m["cv"]["n_iter"] > 0 and m["cv"]["inner_folds"] > 0, "hiperparametre araması (iç CV) yapılmış olmalı"
    assert m["best_params"], "en iyi hiperparametreler kaydedilmemiş"
    assert m["dummy_inputs"] is False


def test_shap_ve_karsilastirma_dosyalari():
    ver, m = _current_metrics()
    d = ROOT / "models" / ver
    for f in ("model.joblib", "comparison.csv", "oof_predictions.csv", "shap_importance.csv", "shap_bar.png", "shap_beeswarm.png"):
        assert (d / f).exists(), f"{ver}/{f} yok"
    assert len(pd.read_csv(d / "shap_importance.csv")) > 0


def test_izgara_tahmini_ve_medyan_100_endeksi():
    meta = json.loads((ROOT / "data" / "grid" / "grid_meta.json").read_text(encoding="utf-8"))
    ver, _ = _current_metrics()
    assert meta["model_version"] == ver, "grid tahmini etkin model sürümüyle üretilmemiş"
    g = gpd.read_file(ROOT / "data" / "grid" / "grid_predictions.gpkg", layer="grid")
    assert len(g) == meta["n_cells"] > 0
    assert (g["pred_tl_m2"] > 0).all()
    assert abs(float(np.median(g["price_index"])) - 100) < 1e-6


# ------------------------------------------------------------------ 4) uygulama: kimlik, uyarı, bağımsız arka uç
def test_proje_kimligi_ve_danisman():
    m = yaml.safe_load((ROOT / "config" / "project_meta.yaml").read_text(encoding="utf-8"))
    assert m["title"].startswith("Karar Destek için CBS ve Makine Öğrenmesi Tabanlı Arsa Değerleme Sistemi")
    assert m["advisor"] == ADVISOR.split(": ", 1)[1]
    assert len(m["members"]) >= 1 and all(re.search(r"\d{6,}", x) for x in m["members"]), "her üyede öğrenci numarası olmalı"
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert ADVISOR in readme
    for k in ("app_url", "repo_url", "doi"):
        assert m[k] and m[k] in readme, f"README'de {k} yok"
    assert "zenodo.org/badge" in readme or "zenodo.org/records" in readme or "doi.org/10.5281" in readme


def test_her_sayfada_baslik_uyeler_danisman_uyari():
    main = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
    assert main.index("ui.header()") < main.index("pg.run()"), "başlık her sayfadan önce basılmalı"
    ui = (ROOT / "app" / "lib" / "ui.py").read_text(encoding="utf-8")
    assert "resmî ekspertiz" in ui and "m['advisor']" in ui and "members_html" in ui
    for p in (ROOT / "app" / "pages").glob("*.py"):
        assert "st.stop()" not in p.read_text(encoding="utf-8"), f"{p.name}: st.stop() yerine ui.stop() kullanın (altbilgi)"


RUNTIME = ["app", "src/common.py", "src/features/featlib.py", "src/features/rasterlib.py", "src/features/vectorlib.py", "src/models"]


def test_calisma_aninda_dis_api_cagrisi_yok():
    rx = re.compile(r"^\s*(import|from)\s+(ee|requests|osmnx|googlemaps|urllib|httpx|aiohttp|geopy)\b", re.M)
    hits = []
    for r in RUNTIME:
        for p in ([ROOT / r] if r.endswith(".py") else (ROOT / r).rglob("*.py")):
            t = p.read_text(encoding="utf-8")
            hits += [f"{p.relative_to(ROOT)}: {m.group(0).strip()}" for m in rx.finditer(t)]
            assert "maps.googleapis" not in t and "earthengine.googleapis" not in t
    assert not hits, hits


def test_altlik_harita_varsayilan_kapali():
    for p in (ROOT / "app" / "pages").glob("*.py"):
        t = p.read_text(encoding="utf-8")
        for m in re.finditer(r"folium\.Map\([^\n]*", t):
            assert 'tiles="OpenStreetMap" if' in m.group(0), f"{p.name}: altlık koşulsuz açılıyor"
        for m in re.finditer(r'st\.(?:sidebar\.)?checkbox\("Çevrimiçi altlık[^"]*",\s*(\w+)', t):
            assert m.group(1) == "False", f"{p.name}: altlık varsayılan olarak açık"


def test_makul_fiyat_etiketi_yuzde_15():
    from app.lib.data import label
    assert label(0.84) == "Ucuz" and label(0.86) == "Makul" and label(1.0) == "Makul"
    assert label(1.14) == "Makul" and label(1.16) == "Pahalı"


def test_yerel_tahmin_dis_servis_olmadan():
    """Bir ilan konumu için öznitelikler yerel raster/vektör katmanlarından hesaplanıp tahmin üretilebilmeli."""
    from app.lib import data
    vp = pd.read_csv(PROC / "value_points.csv").iloc[0]
    attrs = {k: vp[k] for k in ("imar_durumu", "m2", "kaks", "gabari", "tapu_durumu", "kimden")}
    r = data.predict_point(float(vp.x), float(vp.y), attrs)
    assert r["demo"] is False
    assert np.isfinite(r["pred"]) and r["lo80"] < r["pred"] < r["hi80"]
