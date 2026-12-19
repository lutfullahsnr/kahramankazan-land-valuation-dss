import pandas as pd, streamlit as st
from app.lib import data, ui

b = data.bundle()
if b is None:
    st.info("Henüz eğitilmiş model yok (`models/current.json`). Üye B'nin `train_evaluate.py` çıktısı bekleniyor."); ui.stop()
m, d = b["metrics"], b["dir"]
st.subheader(f"Model performansı · {m['version']} · {m['created'][:10]}")
st.caption(f"Doğrulama: {m['cv']['type']}, dış kat: {m['cv']['outer_folds']}, blok: {m['cv']['blocks']}, iç kat: {m['cv']['inner_folds']}, deneme/model: {m['cv']['n_iter']}")
if m.get("dummy_inputs"):
    st.warning("Bu model SAHTE raster girdileriyle eğitildi.")
c = st.columns(4); bc = m["best_cv"]
c[0].metric("En iyi model", m["model"]); c[1].metric("R² (log)", f"{bc['r2_log']:.3f}")
c[2].metric("R² (TL/m²)", f"{bc['r2_tl']:.3f}"); c[3].metric("Medyan % hata", f"{bc.get('mdape', float('nan')):.1f}")
st.markdown("#### Model karşılaştırması (mekânsal CV)")
cmp_ = pd.DataFrame(m["comparison"])[["model", "r2_tl", "rmse_tl", "mae_tl", "mdape", "r2_log", "fold_r2_mean", "fold_r2_std"]]
st.dataframe(cmp_.round(3), use_container_width=True, hide_index=True)
smear_key = m.get("smear_factor", m.get("smear"))
smear_txt = f" · Duan smearing katsayısı={smear_key:.3f}" if smear_key is not None else ""
st.caption(f"Güven aralığı: split-conformal (ln ölçeği) q80={m['conformal']['q80']:.3f}, q90={m['conformal']['q90']:.3f}{smear_txt}")
if (d / "by_imar_cv.csv").exists():
    st.markdown("#### İmar durumuna göre performans kırılımı")
    st.dataframe(
        pd.read_csv(d / "by_imar_cv.csv").rename(columns={
            "imar_durumu": "İmar Durumu", "medyan_tl_m2": "Medyan TL/m²",
            "r2_tl": "R² (TL/m²)", "rmse_tl": "RMSE (TL/m²)",
            "mae_tl": "MAE (TL/m²)", "r2_log": "R² (log)", "mdape": "Medyan % hata",
            "medyan_tahmin_gercek": "Medyan tahmin/gerçek", "kapsama80": "%80 aralık kapsama",
        }).round(3),
        use_container_width=True,
        hide_index=True,
    )
if m.get("previous"):
    p = m["previous"]; st.markdown(f"#### Önceki sürüm ({p['version']}, {p['created'][:10]}) ile karşılaştırma")
    st.dataframe(pd.DataFrame({"": ["R² (TL/m²)", "RMSE (TL/m²)", "n"], "Önceki": [round(p["best_cv"]["r2_tl"], 3), round(p["best_cv"]["rmse_tl"]), p["n_train"]],
                               "Güncel": [round(bc["r2_tl"], 3), round(bc["rmse_tl"]), m["n_train"]]}), hide_index=True)
st.markdown("#### SHAP açıklanabilirliği")
c1, c2 = st.columns(2)
if (d / "shap_beeswarm.png").exists(): c1.image(str(d / "shap_beeswarm.png"), caption="SHAP beeswarm")
if (d / "shap_bar.png").exists(): c2.image(str(d / "shap_bar.png"), caption="Ortalama |SHAP|")
if (d / "oof_predictions.csv").exists():
    o = pd.read_csv(d / "oof_predictions.csv"); st.markdown("#### Gerçek – tahmin (mekânsal CV dışı tahminler)")
    st.scatter_chart(o, x="unit_tl_m2", y="pred_tl_m2", height=380)

st.download_button("Karşılaştırma tablosunu indir (CSV)", cmp_.to_csv(index=False).encode("utf-8-sig"), "model_karsilastirma.csv", "text/csv")