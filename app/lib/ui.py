import yaml
import streamlit as st
from src.common import path, rasters_are_dummy

DEFAULT = {"title": "Karar Destek için CBS ve Makine Öğrenmesi Tabanlı Arsa Değerleme Sistemi",
           "course": "CME434 Coğrafi Bilgi Sistemleri, Karabük Üniversitesi", "members": ["ÜYE 1", "ÜYE 2", "ÜYE 3"],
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
    st.markdown(f"### {m['title']}")
    st.caption(f"{m['course']} · Grup: {', '.join(m['members'])} · **Danışman: {m['advisor']}**")
    if rasters_are_dummy():
        st.warning("DEMO: SAHTE raster girdileri kullanılıyor; sonuçlar gerçek değildir.")


def footer():
    m = meta(); st.divider(); st.info(LEGAL)
    st.caption(" · ".join(x for x in [f"Depo: {m['repo_url']}" if m["repo_url"] else "", f"DOI: {m['doi']}" if m["doi"] else ""] if x)
               or "Veri: ilan fiyatları istenen fiyattır, gerçekleşen satış fiyatı değildir.")