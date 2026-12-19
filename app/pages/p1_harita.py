import branca.colormap as bcm, folium, matplotlib.colors as mc, matplotlib.pyplot as plt, numpy as np, pandas as pd, streamlit as st
from streamlit_folium import st_folium
from app.lib import data, ui

# Değer sınıfı: fiyat endeksi bantları (ilçe medyanı = 100). v012 grid'inde her bant hücrelerin ~%20'sini kapsar.
CLASS_BINS = [-np.inf, 50, 80, 120, 200, np.inf]
CLASS_LABELS = ["Çok düşük (<50)", "Düşük (50–80)", "Orta (80–120)", "Yüksek (120–200)", "Çok yüksek (≥200)"]

df, demo = data.grid(); meta = data.grid_meta()
df = df.copy()
df["deger_sinifi"] = pd.cut(df["price_index"], CLASS_BINS, labels=CLASS_LABELS, right=False).astype(str)
if demo:
    st.warning("DEMO: gerçek `grid_predictions.gpkg` yok; ilan noktalarından IDW ile üretilmiş örnek harita gösteriliyor.")
st.subheader("Arazi değeri ve fiyat endeksi")
layer = st.sidebar.radio("Katman", ["Tahmin edilen değer (TL/m²)", "Arazi Fiyat Endeksi (ilçe medyanı = 100)"])
classes = st.sidebar.multiselect("Değer sınıfı (fiyat endeksine göre)", CLASS_LABELS, default=CLASS_LABELS)
show_pts = st.sidebar.checkbox("İlan noktalarını göster", True)
online = st.sidebar.checkbox("Çevrimiçi altlık harita (isteğe bağlı)", False)
col, cmap, cap = (("pred_tl_m2", "viridis", "Tahmin TL/m²") if layer.startswith("Tahmin")
                  else ("price_index", "RdYlGn_r", "Arazi Fiyat Endeksi (ilçe medyanı = 100)"))
sel = df["deger_sinifi"].isin(classes)
if not sel.any():
    st.info("En az bir değer sınıfı seçin."); ui.stop()
view = df.copy(); view.loc[~sel, col] = np.nan   # seçilmeyen hücreler şeffaf; ızgara geometrisi değişmez
uri, bnd, vmin, vmax = data.overlay(view, col, cmap)
m = folium.Map(location=[(bnd[0][0] + bnd[1][0]) / 2, (bnd[0][1] + bnd[1][1]) / 2], zoom_start=10, tiles="OpenStreetMap" if online else None)
folium.raster_layers.ImageOverlay(uri, bounds=bnd, opacity=0.75, name=cap).add_to(m)
b = data.boundary_ll()
if b is not None:
    gj = folium.GeoJson(b.to_json(), style_function=lambda _: {"fill": False, "color": "#333", "weight": 1.5}).add_to(m)
    m.fit_bounds(gj.get_bounds())   # ilçe sınırı kadraja tam otursun
else:
    m.fit_bounds(bnd)
cm = plt.get_cmap(cmap)
bcm.LinearColormap([mc.to_hex(cm(i / 4)) for i in range(5)], vmin=vmin, vmax=vmax, caption=cap).add_to(m)
if show_pts:
    for r in data.points().itertuples():
        folium.CircleMarker([r.lat, r.lon], radius=2.5, color="#000", weight=0.5, fill=True, fill_opacity=0.6,
                            tooltip=f"{r.unit_tl_m2:,.0f} TL/m² · {r.imar_durumu} · {r.mahalle}").add_to(m)
st_folium(m, height=620, use_container_width=True, returned_objects=[])
fs = df[sel]
c1, c2, c3 = st.columns(3)
c1.metric("Gösterilen grid hücresi", f"{len(fs):,} / {len(df):,}"); c2.metric("Medyan tahmin (seçim)", f"{fs.pred_tl_m2.median():,.0f} TL/m²")
c3.metric("Model", meta.get("model_version", "DEMO"))
st.dataframe(df["deger_sinifi"].value_counts().reindex(CLASS_LABELS, fill_value=0).rename_axis("Değer sınıfı").reset_index(name="hücre"),
             hide_index=True)
st.caption("Değer sınıfları fiyat endeksi bantlarıdır (ilçe medyanı = 100); endeks tüm ilçe grid'inin medyanına göre hesaplanır.")
if meta.get("scenario"):
    st.caption(f"Grid senaryosu (sabit ilan öznitelikleri): {meta['scenario']} · hücre: {meta.get('cell_m')} m")
named = df[df["mahalle"].astype(bool)]   # OSM mahalle poligonuna düşmeyen hücreler tabloya alınmaz
if len(named):
    mt = (named.groupby("mahalle").agg(medyan_tl_m2=("pred_tl_m2", "median"), hucre=("cell_id", "count")).reset_index())
    mt["fiyat_endeksi"] = 100 * mt["medyan_tl_m2"] / df.pred_tl_m2.median()
    st.markdown("#### Mahalle fiyat endeksi (ilçe medyanı = 100)")
    st.dataframe(mt.sort_values("fiyat_endeksi", ascending=False), use_container_width=True, hide_index=True)
st.download_button("Seçili grid tahminlerini indir (CSV)", fs.to_csv(index=False).encode("utf-8-sig"), "grid_tahminleri.csv", "text/csv")