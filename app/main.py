import sys, pathlib
sys.path.insert(0, str(next(p for p in pathlib.Path(__file__).resolve().parents if (p / "src").exists())))
import streamlit as st
from app.lib import ui

st.set_page_config(page_title="Arsa Değerleme KDS", page_icon="🗺️", layout="wide")
pg = st.navigation([
    st.Page("pages/p1_harita.py", title="Değer ve Endeks Haritası", icon="🗺️", default=True),
    st.Page("pages/p2_degerleme.py", title="Parsel Değerleme ve Fiyat Kontrolü", icon="🏷️"),
    st.Page("pages/p3_model.py", title="Model Performansı ve SHAP", icon="📊"),
    st.Page("pages/p4_metodoloji.py", title="Veri ve Metodoloji", icon="📚"),
    st.Page("pages/p5_arama.py", title="İlan Arama ve Filtreleme", icon="🔎"),
    st.Page("pages/p6_senaryo.py", title="What-If Senaryoları", icon="🧪"),
    st.Page("pages/p7_veri_egitim.py", title="Veri Yükle ve Yeniden Eğit", icon="♻️"),
])
ui.header()   # her sayfada: proje adı + üyeler + danışman + yasal uyarı
pg.run()
ui.footer()   # depo/DOI veya veri notu (st.stop() sonrası basılmaz)