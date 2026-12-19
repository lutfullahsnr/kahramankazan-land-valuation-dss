import folium, pandas as pd, streamlit as st
from streamlit_folium import st_folium
from app.lib import data, ui

pts, C = data.points(), data.categories()
st.subheader("Parsel değerleme ve makul fiyat kontrolü")
mode = st.radio("Konum", ["Haritadan tıkla", "İlan noktası seç", "Koordinat gir"], horizontal=True)
d = {"imar_durumu": C["imar_durumu"][0], "m2": 1000.0, "kaks": 0.0, "gabari": 0.0, "tapu_durumu": C["tapu_durumu"][0],
     "kimden": C["kimden"][0], "fiyat_tl": 0.0}
loc = None
if mode == "İlan noktası seç":
    r = pts[pts.point_id == st.selectbox("İlan", pts.point_id)].iloc[0]
    loc = (float(r.lat), float(r.lon)); d.update({k: r[k] for k in d if pd.notna(r[k])})
    det = [c for c in ("point_id", "ilan_tarihi", "mahalle", "imar_durumu", "m2", "fiyat_tl", "unit_tl_m2", "kaks", "gabari",
                       "tapu_durumu", "kimden") if c in r.index]
    st.markdown("**İlan ayrıntıları** (anonim; İlan No/URL yayımlanmaz)")
    st.dataframe(r[det].to_frame("değer").T.astype(str), hide_index=True)
elif mode == "Koordinat gir":
    loc = (st.number_input("Enlem", value=float(pts.lat.median()), format="%.5f"),
           st.number_input("Boylam", value=float(pts.lon.median()), format="%.5f"))
else:
    m = folium.Map(location=[pts.lat.median(), pts.lon.median()], zoom_start=11, tiles="OpenStreetMap" if st.checkbox("Çevrimiçi altlık harita (isteğe bağlı)", False, key="p2_online") else None)
    b = data.boundary_ll()
    if b is not None:
        folium.GeoJson(b.to_json(), style_function=lambda _: {"fill": False, "color": "#333"}).add_to(m)
    for r in pts.itertuples():
        folium.CircleMarker([r.lat, r.lon], radius=2, color="#888").add_to(m)
    out = st_folium(m, height=420, use_container_width=True, returned_objects=["last_clicked"], key="m2")
    if out and out.get("last_clicked"):
        st.session_state["loc2"] = (out["last_clicked"]["lat"], out["last_clicked"]["lng"])
    loc = st.session_state.get("loc2")
if loc is None:
    st.info("Haritada bir noktaya tıklayın."); ui.stop()
st.write(f"Seçilen konum: **{loc[0]:.5f}, {loc[1]:.5f}**")
c = st.columns(4)
d["imar_durumu"] = c[0].selectbox("İmar", C["imar_durumu"], C["imar_durumu"].index(d["imar_durumu"]))
d["m2"] = c[1].number_input("Alan (m²)", 1.0, 1e7, float(d["m2"]))
d["kaks"] = c[2].number_input("KAKS/Emsal", 0.0, 5.0, float(d["kaks"]))
d["gabari"] = c[3].number_input("Gabari (m)", 0.0, 100.0, float(d["gabari"]))
c = st.columns(3)
d["tapu_durumu"] = c[0].selectbox("Tapu", C["tapu_durumu"], C["tapu_durumu"].index(d["tapu_durumu"]))
d["kimden"] = c[1].selectbox("Kimden", C["kimden"], C["kimden"].index(d["kimden"]))
d["fiyat_tl"] = c[2].number_input("İstenen toplam fiyat (TL)", 0.0, 1e12, float(d["fiyat_tl"]), step=10000.0)
x, y = data.TO_UTM.transform(loc[1], loc[0])
if not data.inside(x, y):
    st.error("Seçilen nokta Kahramankazan sınırı dışında; model yalnızca ilçe içinde geçerlidir."); ui.stop()
res = data.predict_point(x, y, d)
if res["demo"]:
    st.warning("DEMO tahmin (model yok): yakın ilanların IDW ortalaması.")
ask = d["fiyat_tl"] / d["m2"]; ratio = ask / res["pred"] if ask > 0 else None
a, b2, c3 = st.columns(3)
a.metric("Tahmin (TL/m²)", f"{res['pred']:,.0f}"); a.caption(f"%80 aralık: {res['lo80']:,.0f} – {res['hi80']:,.0f} · %90: {res['lo90']:,.0f} – {res['hi90']:,.0f}")
b2.metric("İstenen (TL/m²)", f"{ask:,.0f}" if ask else "-")
if ratio:
    lab = data.label(ratio); c3.metric("Fark", f"%{(ratio - 1) * 100:+.0f}")
    {"Ucuz": st.success, "Makul": st.info, "Pahalı": st.error}[lab](f"**{lab}** (±%15 eşiği). Tahmin edilen toplam değer: {res['pred'] * d['m2']:,.0f} TL "
                                                                    f"(%80 aralık {res['lo80'] * d['m2']:,.0f} – {res['hi80'] * d['m2']:,.0f}).")
    if not res["lo80"] <= ask <= res["hi80"]:
        st.caption("İstenen fiyat modelin %80 güven aralığının dışında.")
row = {**d, "lat": loc[0], "lon": loc[1], "tahmin_tl_m2": res["pred"], "lo80": res["lo80"], "hi80": res["hi80"], "istenen_tl_m2": ask, "sinif": data.label(ratio) if ratio else ""}
st.download_button("Sonucu indir (CSV)", pd.DataFrame([row]).to_csv(index=False).encode("utf-8-sig"), "degerleme_sonucu.csv", "text/csv")
if "features" in res:
    with st.expander("Bu nokta için yerelde hesaplanan öznitelikler"):
        # transpoz sonrası 'değer' sütunu sayı + metin (imar, mahalle...) karışık -> Arrow hatası; metne çevir
        st.dataframe(res["features"].T.rename(columns={0: "değer"}).astype(str))