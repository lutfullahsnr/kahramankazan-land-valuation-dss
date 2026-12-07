import branca.colormap as bcm, folium, matplotlib.colors as mc, matplotlib.pyplot as plt, streamlit as st
from streamlit_folium import st_folium
from app.lib import data

df, demo = data.grid(); meta = data.grid_meta()
if demo:
    st.warning("DEMO: gerçek `grid_predictions.gpkg` yok; ilan noktalarından IDW ile üretilmiş örnek harita gösteriliyor.")
st.subheader("Arazi değeri ve fiyat endeksi")
layer = st.sidebar.radio("Katman", ["Tahmin edilen değer (TL/m²)", "Arazi Fiyat Endeksi (ilçe medyanı = 100)"])
show_pts = st.sidebar.checkbox("İlan noktalarını göster", True)
online = st.sidebar.checkbox("Çevrimiçi altlık harita (isteğe bağlı)", False)
col, cmap, cap = (("pred_tl_m2", "viridis", "Tahmin TL/m²") if layer.startswith("Tahmin")
                  else ("price_index", "RdYlGn_r", "Arazi Fiyat Endeksi (ilçe medyanı = 100)"))
uri, bnd, vmin, vmax = data.overlay(df, col, cmap)
m = folium.Map(location=[(bnd[0][0] + bnd[1][0]) / 2, (bnd[0][1] + bnd[1][1]) / 2], zoom_start=10, tiles="OpenStreetMap" if online else None)
folium.raster_layers.ImageOverlay(uri, bounds=bnd, opacity=0.75, name=cap).add_to(m)
b = data.boundary_ll()
if b is not None:
    folium.GeoJson(b.to_json(), style_function=lambda _: {"fill": False, "color": "#333", "weight": 1.5}).add_to(m)
cm = plt.get_cmap(cmap)
bcm.LinearColormap([mc.to_hex(cm(i / 4)) for i in range(5)], vmin=vmin, vmax=vmax, caption=cap).add_to(m)
if show_pts:
    for r in data.points().itertuples():
        folium.CircleMarker([r.lat, r.lon], radius=3, color="#000", weight=1, fill=True, fill_opacity=.8,
                            tooltip=f"{r.unit_tl_m2:,.0f} TL/m² · {r.imar_durumu} · {r.mahalle}").add_to(m)
st_folium(m, height=620, use_container_width=True, returned_objects=[])
c1, c2, c3 = st.columns(3)
c1.metric("Grid hücre sayısı", f"{len(df):,}"); c2.metric("Medyan tahmin", f"{df.pred_tl_m2.median():,.0f} TL/m²")
c3.metric("Model", meta.get("model_version", "DEMO"))
if meta.get("scenario"):
    st.caption(f"Grid senaryosu (sabit ilan öznitelikleri): {meta['scenario']} · hücre: {meta.get('cell_m')} m")
if df["mahalle"].astype(bool).any():
    mt = (df.groupby("mahalle").agg(medyan_tl_m2=("pred_tl_m2", "median"), hucre=("cell_id", "count")).reset_index())
    mt["fiyat_endeksi"] = 100 * mt["medyan_tl_m2"] / df.pred_tl_m2.median()
    st.markdown("#### Mahalle fiyat endeksi (ilçe medyanı = 100)")
    st.dataframe(mt.sort_values("fiyat_endeksi", ascending=False), use_container_width=True, hide_index=True)
st.download_button("Grid tahminlerini indir (CSV)", df.to_csv(index=False).encode("utf-8-sig"), "grid_tahminleri.csv", "text/csv")