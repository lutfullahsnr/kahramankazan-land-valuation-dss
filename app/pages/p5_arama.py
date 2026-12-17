import folium, pandas as pd, streamlit as st
from streamlit_folium import st_folium
from app.lib import data

ev = data.listing_eval(); C = data.categories()
st.subheader("İlan arama ve filtreleme")
st.caption("Tahminler ilan başına dış-kat (mekânsal CV) tahminidir; DEMO modda yakın ilanların ortalamasıdır. Sınıf: ±%15.")
with st.sidebar:
    bud = st.slider("Azami bütçe (TL)", 0, int(ev.fiyat_tl.max()), int(ev.fiyat_tl.max()), step=50000)
    lo, hi = float(ev.m2.min()), float(ev.m2.max()); m2r = st.slider("Alan (m²)", lo, hi, (lo, hi))
    imar = st.multiselect("İmar durumu", C["imar_durumu"], default=sorted(ev.imar_durumu.unique()))
    sin = st.multiselect("Değer sınıfı", ["Ucuz", "Makul", "Pahalı"], default=["Ucuz", "Makul", "Pahalı"])
f = ev[(ev.fiyat_tl <= bud) & ev.m2.between(*m2r) & ev.imar_durumu.isin(imar) & ev.sinif.isin(sin)].sort_values("oran")
st.write(f"**{len(f)}** ilan listeleniyor (en uygun değerli olanlar üstte: istenen/tahmin oranı en düşük).")
if len(f):
    online = st.checkbox("Çevrimiçi altlık harita (isteğe bağlı)", False, key="p5_online")
    m = folium.Map(location=[f.lat.median(), f.lon.median()], zoom_start=10, tiles="CartoDB positron" if online else None)
    bl = data.boundary_ll()
    if bl is not None:
        folium.GeoJson(bl.to_json(), style_function=lambda _: {"fill": False, "color": "#333", "weight": 2}).add_to(m)
    col = {"Ucuz": "green", "Makul": "blue", "Pahalı": "red"}
    for r in f.itertuples():
        folium.CircleMarker([r.lat, r.lon], radius=5, color=col[r.sinif], fill=True, fill_opacity=.8,
                            tooltip=f"{r.sinif} · {r.unit_tl_m2:,.0f} vs {r.pred:,.0f} TL/m² · {r.imar_durumu} · {r.m2:,.0f} m²").add_to(m)
    st_folium(m, height=450, use_container_width=True, returned_objects=[])
    show = f[["point_id", "mahalle", "imar_durumu", "m2", "fiyat_tl", "unit_tl_m2", "pred", "oran", "sinif"]].rename(columns={"pred": "tahmin_tl_m2"})
    st.dataframe(show.round(2), use_container_width=True, hide_index=True)
    st.download_button("Listeyi indir (CSV)", show.to_csv(index=False).encode("utf-8-sig"), "ilan_aramasi.csv", "text/csv")