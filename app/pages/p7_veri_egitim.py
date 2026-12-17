import datetime as dt, json, numpy as np, pandas as pd, geopandas as gpd, streamlit as st
from src.common import path
from app.lib import data

st.subheader("Yeni veri yükle ve modeli yeniden eğit")
C = data.categories(); TPL = ["lat", "lon", "imar_durumu", "m2", "fiyat_tl", "kaks", "gabari", "tapu_durumu", "kimden", "ilan_tarihi"]
ex = pd.DataFrame([{"lat": 40.2, "lon": 32.7, "imar_durumu": "Tarla", "m2": 5000, "fiyat_tl": 2500000, "kaks": 0, "gabari": 0,
                    "tapu_durumu": "Müstakil", "kimden": "Sahibinden", "ilan_tarihi": "2026-12-01"}])
st.download_button("CSV şablonunu indir", ex.to_csv(index=False).encode("utf-8-sig"), "sablon.csv", "text/csv")
st.caption("Gerekli sütunlar: " + ", ".join(TPL) + ". GeoJSON yüklerseniz konum geometriden alınır. Satıcı adı/telefon/URL YÜKLEMEYİN.")
up = st.file_uploader("CSV veya GeoJSON", type=["csv", "geojson", "json"])
if up is None:
    st.stop()
try:
    if up.name.lower().endswith("csv"):
        df = pd.read_csv(up)
    else:
        g = gpd.read_file(up).to_crs(4326); df = pd.DataFrame(g.drop(columns="geometry")); df["lon"], df["lat"] = g.geometry.x, g.geometry.y
except Exception as e:
    st.error(f"Dosya okunamadı: {e}"); st.stop()
df.columns = [c.strip().lower() for c in df.columns]; errs = []
miss = [c for c in TPL if c not in df.columns and c not in ("kaks", "gabari", "ilan_tarihi")]
if miss:
    st.error("Eksik sütunlar: " + ", ".join(miss)); st.stop()
for c in ("lat", "lon", "m2", "fiyat_tl", "kaks", "gabari"):
    if c in df:
        n = pd.to_numeric(df[c], errors="coerce"); errs += [(i + 2, f"{c} sayı değil: '{df.at[i, c]}'") for i in df.index[n.isna() & df[c].notna()]]; df[c] = n
for c in ("imar_durumu", "tapu_durumu", "kimden"):
    errs += [(i + 2, f"{c} geçersiz: '{df.at[i, c]}' (izinli: {', '.join(C[c])})") for i in df.index[~df[c].isin(C[c])]]
errs += [(i + 2, "m2 > 0 ve fiyat_tl > 0 olmalı / boş") for i in df.index[~((df.m2 > 0) & (df.fiyat_tl > 0))]]
ok_ll = df.lat.between(35, 43) & df.lon.between(25, 45)
errs += [(i + 2, "koordinat Türkiye dışında veya boş (enlem/boylam sırasını kontrol edin)") for i in df.index[~ok_ll]]
x, y = data.TO_UTM.transform(df.lon.fillna(0).values, df.lat.fillna(0).values); df["x"], df["y"] = x, y
errs += [(i + 2, "nokta Kahramankazan sınırı dışında") for i in df.index[ok_ll] if not data.inside(df.at[i, "x"], df.at[i, "y"])]
if errs:
    st.error(f"{len(errs)} hata bulundu, dosyayı düzeltip tekrar yükleyin."); st.dataframe(pd.DataFrame(errs, columns=["satır", "hata"]), hide_index=True); st.stop()
st.success(f"{len(df)} satır doğrulandı."); st.dataframe(df.head(), hide_index=True)
if data.bundle() is None:
    st.info("Yeniden eğitim için önce `models/current.json` gerekli."); st.stop()
if st.button("Modeli güncelle ve yeniden eğit", type="primary"):
    from src.features.featlib import compute_features, mahalle_of
    from src.models import predict_grid, train_evaluate
    with st.spinner("Öznitelikler yerel katmanlardan hesaplanıyor, model yeniden eğitiliyor (birkaç dakika)..."):
        cols = json.loads(path("feature_columns").read_text(encoding="utf-8")); num, cat = cols["numeric"], cols["categorical"]
        F = compute_features(df[["x", "y"]].values, df)
        stamp = dt.datetime.now().strftime("%Y%m%d%H%M")
        new = pd.concat([pd.DataFrame({"point_id": [f"U{stamp}_{i}" for i in range(len(df))], "mahalle": mahalle_of(df[["x", "y"]].values),
                                       "x": df.x.values, "y": df.y.values, "lat": df.lat.values, "lon": df.lon.values,
                                       "unit_tl_m2": (df.fiyat_tl / df.m2).values}), F[num + cat]], axis=1)
        src = path("features_table_user") if path("features_table_user").exists() else path("features_table")
        base = pd.read_parquet(src)
        if not {"lat", "lon"} <= set(base.columns):   # eski sürümle (lat/lon'suz) kaydedilmiş kullanıcı tablosu
            base["lon"], base["lat"] = data.TO_LL.transform(base.x.values, base.y.values)
        keep = ["point_id", "mahalle", "x", "y", "lat", "lon", "unit_tl_m2"] + num + cat
        tbl = pd.concat([base[keep], new[keep]], ignore_index=True)
        met = train_evaluate.run(tbl, cols, n_iter=15, note=f"kullanıcı verisi: +{len(new)} satır")   # CLI varsayılanıyla aynı
        tbl.to_parquet(path("features_table_user"), index=False)
        predict_grid.run()
        st.cache_data.clear(); st.cache_resource.clear()
    st.success(f"Model güncellendi: {met['version']} ({met['created']})")
    cur, pv = met["best_cv"], met.get("previous")
    if pv:
        st.dataframe(pd.DataFrame({"": ["Sürüm", "Tarih", "Model", "R² (TL/m²)", "RMSE (TL/m²)", "n"],
                                   "Önceki": [pv["version"], pv["created"][:16], pv["model"], round(pv["best_cv"]["r2_tl"], 3), round(pv["best_cv"]["rmse_tl"]), pv["n_train"]],
                                   "Yeni": [met["version"], met["created"][:16], met["model"], round(cur["r2_tl"], 3), round(cur["rmse_tl"]), met["n_train"]]}), hide_index=True)
    g, _ = data.grid()
    st.download_button("Yeni grid tahminlerini indir (CSV)", g.to_csv(index=False).encode("utf-8-sig"), "grid_tahminleri_yeni.csv", "text/csv")
    st.info("Güncellenmiş harita ve endeks için 'Değer ve Endeks Haritası' sayfasına gidin.")