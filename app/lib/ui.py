import yaml
import streamlit as st
from src.common import path, rasters_are_dummy

DEFAULT = {"title": "Karar Destek için CBS ve Makine Öğrenmesi Tabanlı Arsa Değerleme Sistemi",
           "course": "BSM419 Coğrafi Bilgi Sistemleri, Karabük Üniversitesi", "members": ["ÜYE 1", "ÜYE 2", "ÜYE 3"],
           "advisor": "Dr. Öğr. Üyesi Sohaib K. M. Abujayyab", "repo_url": "", "doi": "", "app_url": ""}
LEGAL = ("Bu uygulamanın sonuçları yalnızca yol göstericidir; lisanslı bir değerleme uzmanının hazırladığı "
         "resmî ekspertiz DEĞİLDİR. Karar vermeden önce yetkili değerleme kuruluşuna danışın.")


def meta():
    m = dict(DEFAULT); p = path("project_meta")
    if p.exists():
        m.update(yaml.safe_load(p.read_text(encoding="utf-8")) or {})
    return m


def header():
    m = meta()
    members_html = " &nbsp;|&nbsp; ".join(m["members"])
    st.markdown(
        f"""
        <div style="
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
            border-left: 5px solid #38bdf8;
            border-radius: 10px;
            padding: 18px 22px;
            margin-bottom: 16px;
            color: #f8fafc;
        ">
            <div style="font-size: 0.9rem; font-weight: 600; color: #38bdf8; letter-spacing: 0.4px; margin-bottom: 4px;">
                {m['course']}
            </div>
            <div style="font-size: 1.45rem; font-weight: 700; line-height: 1.3; margin-bottom: 10px;">
                {m['title']}
            </div>
            <div style="font-size: 1.02rem; color: #e2e8f0; margin-bottom: 4px;">
                <strong>Grup Üyeleri:</strong> {members_html}
            </div>
            <div style="font-size: 1.02rem; color: #cbd5e1;">
                <strong>Danışman:</strong> {m['advisor']}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.info(LEGAL, icon="⚠️")   # sayfadan ÖNCE basılır: sayfa st.stop() ile dursa veya hata verse de görünür
    if rasters_are_dummy():
        st.warning("DEMO: SAHTE raster girdileri kullanılıyor; sonuçlar gerçek değildir.")


def footer():
    m = meta(); st.divider()
    links = [f"{ad}: {m[k]}" for ad, k in (("Canlı sistem", "app_url"), ("Depo", "repo_url"), ("DOI", "doi")) if m[k]]
    if links:
        st.caption(" · ".join(links))
    st.caption("Veri: ilan fiyatları istenen fiyattır, gerçekleşen satış fiyatı değildir.")


def stop():
    """Sayfayı erken bitir; st.stop() main.py'deki footer'ı atladığı için altbilgiyi (depo/DOI) önce bas."""
    footer(); st.stop()