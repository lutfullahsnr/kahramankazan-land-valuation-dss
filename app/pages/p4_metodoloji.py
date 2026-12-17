import json, pandas as pd, streamlit as st
from src.common import ROOT, path
from app.lib import data

st.subheader("Veri ve metodoloji özeti")
p = data.points()
c = st.columns(4); c[0].metric("İlan sayısı", len(p)); c[1].metric("Mahalle", p.mahalle.nunique())
c[2].metric("Medyan TL/m²", f"{p.unit_tl_m2.median():,.0f}"); c[3].metric("İlan tarihi", f"{p.ilan_tarihi.min()} → {p.ilan_tarihi.max()}")
st.markdown("""
**Akış:** manuel ilan toplama (bot yok, satıcı adı/telefon kaydedilmedi) → temizleme/anonimleştirme → GEE'den raster öznitelikleri (hazırlık aşamasında, yerel `.tif`) →
OSM vektör mesafeleri (yerel `.gpkg`) → Moran's I/LISA → Ridge, Random Forest, LightGBM, XGBoost (nested mekânsal blok CV) → SHAP → conformal güven aralığı → grid tahmini.
**Offline-first:** uygulama çalışırken GEE, Google Maps veya Overpass'a istek atılmaz; tüm öznitelikler yerel dosyalardan hesaplanır. Çevrimiçi altlık harita yalnızca isteğe bağlıdır.
**Sınırlar:** fiyatlar *istenen* fiyatlardır; konumlar ilan haritasından elle alınmıştır; grid haritası sabit bir ilan senaryosu (en sık imar türü, medyan m²) için üretilir.
""")
S2_RGB, S2_DATE = ROOT / "reports/figures/sentinel2_rgb_kahramankazan.png", "2026-09-12"
if S2_RGB.exists():
    st.markdown("#### Çalışma alanı: Sentinel-2 True Color (RGB)")
    st.image(str(S2_RGB), caption=f"Kahramankazan, Sentinel-2 True Color (B4-B3-B2), Google Earth Engine · görüntü tarihi: {S2_DATE}",
             use_container_width=True)
    st.caption("Görsel hazırlık aşamasında GEE'den alınıp yerel PNG olarak saklanmıştır; uygulama çalışırken GEE'ye istek atılmaz.")
for title, key in (("Raster katmanları", "rasters_manifest"), ("Vektör katmanları (OSM)", "vectors_manifest")):
    f = path(key)
    if f.exists():
        j = json.loads(f.read_text(encoding="utf-8")); st.markdown(f"#### {title}")
        if "layers" in j and isinstance(next(iter(j["layers"].values()), None), dict):
            st.dataframe(pd.DataFrame(j["layers"]).T, use_container_width=True)
        else:
            st.json(j)
f = path("feature_columns")
if f.exists():
    j = json.loads(f.read_text(encoding="utf-8")); st.markdown("#### Kullanılan öznitelikler")
    st.write(", ".join(j["numeric"] + j["categorical"])); st.caption(f"Elenen: {len(j.get('dropped', {}))}")
mo, lm = ROOT / "reports/tables/moran_summary.json", ROOT / "reports/figures/lisa_map.png"
if mo.exists():
    st.markdown("#### Mekânsal özilişki (Global Moran's I)"); mj = json.loads(mo.read_text(encoding="utf-8"))
    st.dataframe(pd.DataFrame({k: mj[k] for k in ("unit_tl_m2", "log_u") if k in mj}).T)
if lm.exists():
    st.image(str(lm), caption="LISA küme haritası (ln TL/m²)", width=600)