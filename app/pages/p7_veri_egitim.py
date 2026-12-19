import datetime as dt, gc, json, numpy as np, pandas as pd, geopandas as gpd, streamlit as st
from src.common import cfg, path
from app.lib import data, ui
from src.features import vectorlib

st.subheader("Yeni veri yükle ve modeli yeniden eğit")
C = data.categories()
tab_l, tab_f = st.tabs(["1) Yeni ilanlar (etiket)", "2) Öznitelik katmanı (park, okul, durak, hastane)"])


def _errors_table(errs):
    st.error(f"{len(errs)} hata bulundu, dosyayı düzeltip tekrar yükleyin.")
    st.dataframe(pd.DataFrame(errs, columns=["satır", "hata"]), hide_index=True)


def _read_points(up, required):
    """CSV (lat, lon, ...) veya GeoJSON (nokta geometrisi) -> DataFrame (lat/lon WGS84). Hata olursa (None, mesaj)."""
    try:
        if up.name.lower().endswith("csv"):
            df = pd.read_csv(up)
        else:
            g = gpd.read_file(up)
            if g.crs is None:
                g = g.set_crs(4326)   # GeoJSON standardı WGS84
            g = g.to_crs(4326)
            bad = [i + 1 for i, t in enumerate(g.geom_type) if t != "Point"]
            if bad:
                return None, f"Yalnızca Point geometrisi kabul edilir; uymayan öğe sıraları: {bad[:20]}"
            df = pd.DataFrame(g.drop(columns="geometry")); df["lon"], df["lat"] = g.geometry.x.values, g.geometry.y.values
    except Exception as e:
        return None, f"Dosya okunamadı: {e}"
    df.columns = [str(c).strip().lower() for c in df.columns]
    miss = [c for c in required if c not in df.columns]
    return (None, "Eksik sütunlar: " + ", ".join(miss)) if miss else (df.reset_index(drop=True), None)


def _check_coords(df, errs, tol):
    for c in ("lat", "lon"):
        n = pd.to_numeric(df[c], errors="coerce"); errs += [(i + 2, f"{c} sayı değil: '{df.at[i, c]}'") for i in df.index[n.isna() & df[c].notna()]]; df[c] = n
    ok_ll = df.lat.between(35, 43) & df.lon.between(25, 45)
    errs += [(i + 2, "koordinat Türkiye dışında veya boş (enlem/boylam sırasını kontrol edin)") for i in df.index[~ok_ll]]
    x, y = data.TO_UTM.transform(df.lon.fillna(0).values, df.lat.fillna(0).values); df["x"], df["y"] = x, y
    errs += [(i + 2, f"nokta Kahramankazan sınırının dışında (tolerans {tol:.0f} m)") for i in df.index[ok_ll] if not data.inside(df.at[i, "x"], df.at[i, "y"], tol)]


# ---------------------------------------------------------------- 1) ilanlar
with tab_l:
    TPL = ["lat", "lon", "imar_durumu", "m2", "fiyat_tl", "kaks", "gabari", "tapu_durumu", "kimden", "ilan_tarihi"]
    ex = pd.DataFrame([{"lat": 40.2, "lon": 32.7, "imar_durumu": "Tarla", "m2": 5000, "fiyat_tl": 2500000, "kaks": 0, "gabari": 0,
                        "tapu_durumu": "Müstakil", "kimden": "Sahibinden", "ilan_tarihi": "2026-12-01"}])
    st.download_button("İlan CSV şablonunu indir", ex.to_csv(index=False).encode("utf-8-sig"), "sablon_ilan.csv", "text/csv")
    st.caption("Gerekli sütunlar: " + ", ".join(TPL) + " (kaks, gabari, ilan_tarihi isteğe bağlı). GeoJSON yüklerseniz konum geometriden alınır. "
               "Satıcı adı/telefon/URL YÜKLEMEYİN.")
    up = st.file_uploader("İlan dosyası (CSV veya GeoJSON)", type=["csv", "geojson", "json"], key="up_listings")
    if up is None:
        st.session_state.pop("new_listings", None)
    else:
        df, msg = _read_points(up, [c for c in TPL if c not in ("kaks", "gabari", "ilan_tarihi")])
        if msg:
            st.error(msg)
        else:
            errs = []
            for c in ("m2", "fiyat_tl", "kaks", "gabari"):
                if c in df:
                    n = pd.to_numeric(df[c], errors="coerce"); errs += [(i + 2, f"{c} sayı değil: '{df.at[i, c]}'") for i in df.index[n.isna() & df[c].notna()]]; df[c] = n
            for c in ("imar_durumu", "tapu_durumu", "kimden"):
                errs += [(i + 2, f"{c} geçersiz: '{df.at[i, c]}' (izinli: {', '.join(C[c])})") for i in df.index[~df[c].isin(C[c])]]
            errs += [(i + 2, "m2 > 0 ve fiyat_tl > 0 olmalı / boş") for i in df.index[~((df.m2 > 0) & (df.fiyat_tl > 0))]]
            _check_coords(df, errs, tol=250)
            if errs:
                _errors_table(errs); st.session_state.pop("new_listings", None)
            else:
                st.success(f"{len(df)} ilan doğrulandı; aşağıdaki 'Yeniden eğit' adımında eğitime eklenecek.")
                st.dataframe(df.head(), hide_index=True); st.session_state["new_listings"] = df

# ---------------------------------------------------------------- 2) öznitelik katmanı
with tab_f:
    st.caption("Yeni tesis noktalarını (ör. yeni park veya metro istasyonu) yükleyin. Noktalar OSM katmanına EKLENİR "
               "(orijinal OSM dosyası değişmez, ayrı `user_layers.gpkg` içinde tutulur); mesafe ve 1000 m yoğunluk öznitelikleri "
               "tüm ilanlar ve grid için yerelde yeniden hesaplanır.")
    layer = st.selectbox("Katman", list(vectorlib.USER_LAYERS), format_func=lambda k: f"{vectorlib.USER_LAYERS[k]} ({k})")
    fx = pd.DataFrame([{"lat": 40.21, "lon": 32.68, "name": "Yeni park"}])
    st.download_button("Öznitelik CSV şablonunu indir", fx.to_csv(index=False).encode("utf-8-sig"), "sablon_oznitelik.csv", "text/csv")
    st.caption("CSV sütunları: lat, lon, name (isteğe bağlı). GeoJSON: Point geometrisi (WGS84), isteğe bağlı `name` özelliği.")
    tol = float(cfg().get("study_buffer_m", 5000))
    upf = st.file_uploader("Öznitelik dosyası (CSV veya GeoJSON)", type=["csv", "geojson", "json"], key="up_features")
    if upf is not None:
        fdf, msg = _read_points(upf, ["lat", "lon"])
        if msg:
            st.error(msg)
        else:
            errs = []; _check_coords(fdf, errs, tol=tol)
            if errs:
                _errors_table(errs)
            else:
                st.success(f"{len(fdf)} nokta doğrulandı (ilçe sınırı + {tol:.0f} m çalışma tamponu).")
                st.dataframe(fdf.head(), hide_index=True)
                if st.button(f"'{layer}' katmanına ekle", key="add_layer"):
                    g = gpd.GeoDataFrame(fdf, geometry=gpd.points_from_xy(fdf.x, fdf.y), crs=cfg()["crs_proj"])
                    total = vectorlib.add_user_features(layer, g)
                    from src.features import featlib
                    featlib._stacks.cache_clear(); st.cache_data.clear(); st.cache_resource.clear()
                    st.success(f"{len(fdf)} nokta eklendi ('{layer}' katmanındaki kullanıcı noktası: {total}). "
                               "Etkisini görmek için aşağıdan modeli yeniden eğitin.")
    ul = vectorlib.read_user_layers()
    if ul:
        st.markdown("**Mevcut kullanıcı katmanları:** " + ", ".join(f"{k}: {len(v)} nokta" for k, v in ul.items()))
        if st.button("Kullanıcı katmanlarını sıfırla (yalnızca OSM verisi kalır)", key="reset_layers"):
            vectorlib.reset_user_layers()
            from src.features import featlib
            featlib._stacks.cache_clear(); st.cache_data.clear(); st.cache_resource.clear()
            st.success("Kullanıcı katmanları silindi. Modeli yeniden eğitmeyi unutmayın."); st.rerun()

# ---------------------------------------------------------------- 3) yeniden eğitim
st.divider(); st.markdown("#### Modeli güncelle ve yeniden eğit")
b = data.bundle()
if b is None:
    st.info("Yeniden eğitim için önce `models/current.json` gerekli."); ui.stop()
pending = st.session_state.get("new_listings")
ul = vectorlib.read_user_layers()
st.write(f"Bekleyen yeni ilan: **{0 if pending is None else len(pending)}** · kullanıcı öznitelik katmanı: "
         f"**{', '.join(f'{k} ({len(v)})' for k, v in ul.items()) if ul else 'yok'}**")
best = b["metrics"]["model"]
best_params = b["metrics"].get("best_params") or None   # hızlı mod: arama yok, mevcut sürümün hiperparametreleri sabit
mode = st.radio("Eğitim modu", [f"Hızlı (az bellek): yalnızca mevcut en iyi model ({best}), "
                                + ("önceki sürümün hiperparametreleriyle, arama yok" if best_params else "n_iter=5"),
                                "Tam: 6 model karşılaştırması, n_iter=15 (bulutta çok uzun sürebilir / bellek aşabilir)"])
quick = mode.startswith("Hızlı")
st.caption("Hızlı mod: aynı mekânsal blok CV ile 5 kat + 1 son fit (hiperparametre araması yok, tek iş parçacığı, SHAP hafif). "
           "Hiperparametreler tüm veride önceden seçildiği için CV skoru tam moddakinden biraz iyimser olabilir. "
           "Model karşılaştırma tablosu için tam mod (veya CLI) kullanılmalıdır.")
if st.button("Modeli güncelle ve yeniden eğit", type="primary", disabled=pending is None and not ul):
    from src.features import featlib
    from src.features.featlib import compute_features, mahalle_of
    from src.models import predict_grid, train_evaluate
    featlib._stacks.cache_clear()   # kullanıcı katmanları dahil güncel vektör katmanları
    with st.spinner("Öznitelikler yerel katmanlardan hesaplanıyor, model yeniden eğitiliyor..."):
        cols = json.loads(path("feature_columns").read_text(encoding="utf-8")); num, cat = cols["numeric"], cols["categorical"]
        src = path("features_table_user") if path("features_table_user").exists() else path("features_table")
        base = pd.read_parquet(src)
        if not {"lat", "lon"} <= set(base.columns):   # eski sürümle (lat/lon'suz) kaydedilmiş kullanıcı tablosu
            base["lon"], base["lat"] = data.TO_LL.transform(base.x.values, base.y.values)
        vec = featlib.vector_stack().features(base[["x", "y"]].values)   # öznitelik katmanı değiştiyse mevcut ilanlar için de yenile
        for c in vec.columns:
            if c in base.columns:
                base[c] = vec[c].values
        keep = ["point_id", "mahalle", "x", "y", "lat", "lon", "unit_tl_m2"] + num + cat
        parts = [base[keep]]
        if pending is not None:
            F = compute_features(pending[["x", "y"]].values, pending)
            stamp = dt.datetime.now().strftime("%Y%m%d%H%M")
            new = pd.concat([pd.DataFrame({"point_id": [f"U{stamp}_{i}" for i in range(len(pending))],
                                           "mahalle": mahalle_of(pending[["x", "y"]].values),
                                           "x": pending.x.values, "y": pending.y.values, "lat": pending.lat.values, "lon": pending.lon.values,
                                           "unit_tl_m2": (pending.fiyat_tl / pending.m2).values}), F[num + cat]], axis=1)
            parts.append(new[keep]); del F, new
        tbl = pd.concat(parts, ignore_index=True)
        del parts, base, vec; gc.collect()   # büyük ara tabloları eğitime girmeden bırak
        tbl.to_parquet(path("features_table_user"), index=False)
        note = "; ".join(x for x in [f"kullanıcı ilanı: +{len(pending)}" if pending is not None else "",
                                     "kullanıcı katmanı: " + ", ".join(f"{k}+{len(v)}" for k, v in ul.items()) if ul else "",
                                     "hızlı mod" if quick else "tam mod"] if x)
        st.cache_data.clear(); st.cache_resource.clear(); gc.collect()   # eski model paketi ve grid önbelleğini boşalt
        if quick:
            met = train_evaluate.run(tbl, cols, n_iter=5, only=[best], note=note, n_jobs=1, fixed_params=best_params, light=True)
        else:
            met = train_evaluate.run(tbl, cols, n_iter=15, note=note, n_jobs=1)   # uygulamada tek iş parçacığı (paralel kopya yok)
        del tbl; gc.collect()
        predict_grid.run(); gc.collect()
        st.cache_data.clear(); st.cache_resource.clear(); st.session_state.pop("new_listings", None)
    st.success(f"Model güncellendi: {met['version']} ({met['created']}) · {note}")
    cur, pv = met["best_cv"], met.get("previous")
    if pv:
        st.dataframe(pd.DataFrame({"": ["Sürüm", "Tarih", "Model", "R² (TL/m²)", "R² (log)", "RMSE (TL/m²)", "n"],
                                   "Önceki": [pv["version"], pv["created"][:16], pv["model"], round(pv["best_cv"]["r2_tl"], 3),
                                              round(pv["best_cv"].get("r2_log", float("nan")), 3), round(pv["best_cv"]["rmse_tl"]), pv["n_train"]],
                                   "Yeni": [met["version"], met["created"][:16], met["model"], round(cur["r2_tl"], 3),
                                            round(cur["r2_log"], 3), round(cur["rmse_tl"]), met["n_train"]]}).astype(str), hide_index=True)
    g, _ = data.grid()
    st.download_button("Yeni grid tahminlerini indir (CSV)", g.to_csv(index=False).encode("utf-8-sig"), "grid_tahminleri_yeni.csv", "text/csv")
    st.info("Güncellenmiş harita ve endeks için 'Değer ve Endeks Haritası' sayfasına gidin. "
            "Not: barındırılan sunucuda yüklenen veriler ve yeni sürümler uygulama yeniden başlatılınca kaybolur.")
