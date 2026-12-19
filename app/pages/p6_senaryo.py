import branca.colormap as bcm, folium, numpy as np, pandas as pd, streamlit as st
from streamlit_folium import st_folium
from app.lib import data, ui

b = data.bundle()
st.subheader("What-If senaryoları")
if b is None:
    st.info("Senaryo simülasyonu eğitilmiş model gerektirir (şu an DEMO moddasınız)."); ui.stop()
pts, C, gm = data.points(), data.categories(), data.grid_meta()
kind = st.radio("Senaryo", ["Emsal (KAKS) artışı", "Yeni metro/durak ekle", "Yeni park ekle"], horizontal=True)
feat = b["features"]["all"]
smear = float(b["metrics"].get("smear_factor", b["metrics"].get("smear", 1.0)))


def pred(xy, attrs, extras=None):
    F = data._prep_features(xy, attrs, b, extras)
    return np.exp(b["model"].predict(F[feat])) * smear


if kind.startswith("Emsal"):
    r = pts[pts.point_id == st.selectbox("Baz ilan", pts.point_id)].iloc[0]
    new = st.slider("Yeni KAKS", 0.0, 3.0, float(r.kaks if pd.notna(r.kaks) else 0.0) + 0.2, 0.05)
    a0 = pd.DataFrame([{k: r[k] for k in ("m2", "kaks", "gabari", "imar_durumu", "tapu_durumu", "kimden")}]); a1 = a0.copy(); a1["kaks"] = new
    xy = [[r.x, r.y]]; p0, p1 = pred(xy, a0)[0], pred(xy, a1)[0]
    c = st.columns(3); c[0].metric("Mevcut tahmin (TL/m²)", f"{p0:,.0f}"); c[1].metric("Senaryo (TL/m²)", f"{p1:,.0f}", f"%{(p1 / p0 - 1) * 100:+.1f}")
    c[2].metric("Toplam değer değişimi (TL)", f"{(p1 - p0) * r.m2:,.0f}")
    st.caption("Not: KAKS etkisi modelin ilan verisinden öğrendiği ilişkidir; yasal imar değişikliği anlamına gelmez.")
else:
    ek = "metro" if "metro" in kind else "park"; R = st.slider("Etki yarıçapı (m)", 500, 3000, 1500, 250)
    online = st.checkbox("Çevrimiçi altlık harita (isteğe bağlı)", False, key="p6_online")
    m = folium.Map(location=[pts.lat.median(), pts.lon.median()], zoom_start=11, tiles="OpenStreetMap" if online else None)
    bl = data.boundary_ll()
    if bl is not None:
        gj = folium.GeoJson(bl.to_json(), style_function=lambda _: {"fill": False, "color": "#333"}).add_to(m)
        m.fit_bounds(gj.get_bounds())   # ilçe kuzeyden kesilmesin
    out = st_folium(m, height=380, use_container_width=True, returned_objects=["last_clicked"], key="m6")
    if out and out.get("last_clicked"): st.session_state["loc6"] = (out["last_clicked"]["lat"], out["last_clicked"]["lng"])
    loc = st.session_state.get("loc6")
    if not loc: st.info("Yeni tesisin konumu için haritaya tıklayın."); ui.stop()
    x, y = data.TO_UTM.transform(loc[1], loc[0]); g, _ = data.grid()
    cells = g[np.hypot(g.x - x, g.y - y) <= R].copy()
    if cells.empty: st.warning("Bu yarıçapta grid hücresi yok."); ui.stop()
    sc = gm.get("scenario") or {}; n = len(cells)
    attrs = pd.DataFrame({k: [np.nan if sc.get(k) is None else sc[k]] * n for k in ("m2", "kaks", "gabari")} |
                         {k: [sc.get(k, C[k][0])] * n for k in ("imar_durumu", "tapu_durumu", "kimden")})
    xy = cells[["x", "y"]].values
    cells["p0"], cells["p1"] = pred(xy, attrs), pred(xy, attrs, {ek: [(x, y)]})
    cells["degisim"] = 100 * (cells.p1 / cells.p0 - 1)
    c = st.columns(3); c[0].metric("Etkilenen hücre", n); c[1].metric("Ortalama değişim", f"%{cells.degisim.mean():+.2f}"); c[2].metric("En yüksek", f"%{cells.degisim.max():+.2f}")
    vmax = max(abs(cells.degisim).max(), 0.1); cm = bcm.LinearColormap(["#2c7bb6", "#ffffbf", "#d7191c"], vmin=-vmax, vmax=vmax, caption="Tahmin değişimi (%)")
    m2 = folium.Map(location=list(loc), zoom_start=13, tiles="OpenStreetMap" if online else None); cm.add_to(m2)
    if bl is not None:
        folium.GeoJson(bl.to_json(), style_function=lambda _: {"fill": False, "color": "#333", "weight": 1.5}).add_to(m2)
    folium.Marker(list(loc), tooltip=f"Yeni {ek}").add_to(m2)
    for r in cells.itertuples():
        lo_, la_ = data.TO_LL.transform(r.x, r.y)
        folium.CircleMarker([la_, lo_], radius=5, color=cm(r.degisim), fill=True, fill_opacity=.8, weight=0, tooltip=f"%{r.degisim:+.2f}").add_to(m2)
    st_folium(m2, height=450, use_container_width=True, returned_objects=[], key="m6b")
    st.download_button("Senaryo sonuçlarını indir (CSV)", cells[["x", "y", "p0", "p1", "degisim"]].to_csv(index=False).encode("utf-8-sig"), "senaryo.csv", "text/csv")