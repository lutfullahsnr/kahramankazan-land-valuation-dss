"""Üye B | Nested mekânsal-blok CV (mahalle blokları) + hiperparametre ayarı + SHAP + Conformal (%80/%90).
Çıktı: models/vNNN/{model.joblib, feature_list.json, metrics.json, comparison.csv, oof_predictions.csv, by_imar_cv.csv, shap_*} ve models/current.json"""
import argparse, datetime as dt, gc, json, sys, warnings
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import joblib, numpy as np, pandas as pd, sklearn
from scipy.stats import loguniform
from sklearn.base import clone
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    ExtraTreesRegressor,
    GradientBoostingRegressor,
    HistGradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold, RandomizedSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from src.common import path, rasters_are_dummy

warnings.filterwarnings("ignore")


def _optional(modname, cls):
    """lightgbm/xgboost yalnızca gerçekten aday olduklarında import edilir (bellek: uygulamadaki hızlı mod bunları hiç yüklemez)."""
    try:
        return getattr(__import__(modname, fromlist=[cls]), cls)
    except ImportError:
        return None


def make_groups(tbl, n_blocks, seed):
    c = tbl.groupby("mahalle")[["x", "y"]].mean()
    c["blk"] = KMeans(min(n_blocks, len(c)), n_init=10, random_state=seed).fit_predict(c[["x", "y"]])
    return tbl["mahalle"].map(c["blk"]).values


def make_pre(num, cat, scale):
    ns = [("imp", SimpleImputer(strategy="median"))] + ([("sc", StandardScaler())] if scale else [])
    return ColumnTransformer([("num", Pipeline(ns), num),
                              ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=3, sparse_output=False), cat)])


def candidates(seed, only=None):
    need = lambda n: not only or n in only
    LGBMRegressor = _optional("lightgbm", "LGBMRegressor") if need("LightGBM") or need("HistGradientBoosting") else None
    XGBRegressor = _optional("xgboost", "XGBRegressor") if need("XGBoost") else None
    c = {"Ridge": (Ridge(), {"m__alpha": loguniform(1e-2, 1e3)}, True),
         "RandomForest": (RandomForestRegressor(random_state=seed, n_jobs=1),
                          {"m__n_estimators": [200, 400], "m__max_depth": [None, 6, 10, 14],
                           "m__min_samples_leaf": [1, 2, 4, 8], "m__max_features": ["sqrt", 0.3, 0.5, 0.8]}, False),
         "ExtraTrees": (ExtraTreesRegressor(random_state=seed, n_jobs=1),
                        {"m__n_estimators": [300, 600], "m__max_depth": [None, 8, 12, 18],
                         "m__min_samples_leaf": [1, 2, 4], "m__max_features": ["sqrt", 0.5, 0.8, 1.0]}, False),
         "GradientBoosting": (GradientBoostingRegressor(random_state=seed, loss="huber"),
                              {"m__n_estimators": [100, 200, 400], "m__learning_rate": [0.03, 0.05, 0.1],
                               "m__max_depth": [2, 3, 4], "m__min_samples_leaf": [3, 5, 10],
                               "m__loss": ["huber", "squared_error"]}, False)}
    if LGBMRegressor:
        c["LightGBM"] = (LGBMRegressor(random_state=seed, verbose=-1, n_jobs=1, subsample_freq=1),
                         {"m__n_estimators": [200, 400, 800], "m__learning_rate": [0.02, 0.05, 0.1], "m__num_leaves": [7, 15, 31],
                          "m__min_child_samples": [5, 10, 20], "m__subsample": [0.7, 0.9, 1.0],
                          "m__colsample_bytree": [0.6, 0.8, 1.0], "m__reg_lambda": [0, 1, 5]}, False)
    else:
        c["HistGradientBoosting"] = (HistGradientBoostingRegressor(random_state=seed),
                                     {"m__learning_rate": [0.03, 0.06, 0.1], "m__max_leaf_nodes": [7, 15, 31],
                                      "m__min_samples_leaf": [5, 10, 20], "m__l2_regularization": [0, 1, 5], "m__max_iter": [200, 400]}, False)
    if XGBRegressor:
        c["XGBoost"] = (XGBRegressor(random_state=seed, n_jobs=1, tree_method="hist"),
                        {"m__n_estimators": [200, 400, 800], "m__max_depth": [2, 3, 4, 6], "m__learning_rate": [0.02, 0.05, 0.1],
                         "m__subsample": [0.7, 0.9, 1.0], "m__colsample_bytree": [0.6, 0.8, 1.0],
                         "m__min_child_weight": [1, 3, 5], "m__reg_lambda": [1, 5, 10]}, False)
    return c


def tune(est, grid, scale, num, cat, X, y, g, n_iter, seed, n_jobs=-1, fixed=None):
    """fixed verilirse (ör. önceki sürümün best_params'ı) arama yapılmaz: tek bir sabit-parametreli fit (hafif mod)."""
    pipe = Pipeline([("pre", make_pre(num, cat, scale)), ("m", clone(est))])
    if fixed is not None:
        pipe.set_params(**fixed).fit(X, y)
        return SimpleNamespace(best_estimator_=pipe, best_params_=dict(fixed), predict=pipe.predict)
    cv = GroupKFold(n_splits=min(3, len(np.unique(g))))
    rs = RandomizedSearchCV(pipe, grid, n_iter=n_iter, cv=cv, scoring="neg_root_mean_squared_error",
                            random_state=seed, n_jobs=n_jobs, refit=True)
    return rs.fit(X, y, groups=g)


def smear_factor(model, X, yl):
    """Duan smearing: ln ölçeğinden TL/m2'ye dönüşte ortalama düzeltme katsayısı (eğitim artıklarından)."""
    return float(np.mean(np.exp(yl - model.predict(X))))


def score(yl, pl, sm=1.0):
    y, p = np.exp(yl), np.exp(pl) * sm   # TL/m2 metrikleri smearing ile; log metrikleri değişmez
    return {"r2_tl": float(r2_score(y, p)), "rmse_tl": float(np.sqrt(mean_squared_error(y, p))),
            "mae_tl": float(mean_absolute_error(y, p)), "mdape": float(np.median(np.abs(p - y) / y) * 100),
            "r2_log": float(r2_score(yl, pl)),
            "rmse_log": float(np.sqrt(mean_squared_error(yl, pl)))}


def conformal_q(res, alpha):
    n = len(res); k = min(int(np.ceil((n + 1) * (1 - alpha))), n)
    return float(np.sort(np.abs(res))[k - 1])


def by_imar(oof_df, pl, q80):
    """İmar durumuna göre dış-kat (mekânsal CV) performans kırılımı. pl: smearing'siz ln tahmin (conformal ile aynı ölçek)."""
    rows = []
    for k, g in oof_df.assign(_pl=pl).groupby("imar_durumu"):
        yy, pp, yl = g["unit_tl_m2"].values, g["pred_tl_m2"].values, np.log(g["unit_tl_m2"].values)
        two = len(g) >= 2   # R² en az 2 gözlem ister
        rows.append({"imar_durumu": k, "n": len(g), "medyan_tl_m2": float(np.median(yy)),
                     "r2_tl": float(r2_score(yy, pp)) if two else np.nan,
                     "rmse_tl": float(np.sqrt(mean_squared_error(yy, pp))), "mae_tl": float(mean_absolute_error(yy, pp)),
                     "mdape": float(np.median(np.abs(pp - yy) / yy) * 100),
                     "r2_log": float(r2_score(yl, g["_pl"].values)) if two else np.nan,
                     "medyan_tahmin_gercek": float(np.median(pp / yy)),
                     "kapsama80": float(np.mean(np.abs(yl - g["_pl"].values) <= q80))})
    return pd.DataFrame(rows).sort_values("n", ascending=False)


def linear_shap_report(model, X, outdir):
    """Hafif mod: Ridge için SHAP değerleri shap kütüphanesi yüklenmeden hesaplanır.
    shap.LinearExplainer (interventional, arka plan = eğitim verisi) ile aynı: phi_ij = coef_j * (x_ij - mean_j)."""
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    pre, est = model.named_steps["pre"], model.named_steps["m"]
    Xt = pre.transform(X); names = [n.split("__", 1)[1] for n in pre.get_feature_names_out()]
    imp = pd.DataFrame({"feature": names, "mean_abs_shap": np.abs((Xt - Xt.mean(0)) * est.coef_).mean(0)}).sort_values(
        "mean_abs_shap", ascending=False)
    imp.to_csv(outdir / "shap_importance.csv", index=False)
    top = imp.head(20).iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 6)); ax.barh(top["feature"], top["mean_abs_shap"], color="#1f77b4")
    ax.set_xlabel("ortalama |SHAP değeri| (ln TL/m² üzerindeki etki)"); plt.tight_layout()
    plt.savefig(outdir / "shap_bar.png", dpi=120); plt.close(fig)
    del Xt


def shap_report(model, X, outdir, light=False):
    """light=True (uygulamadaki hızlı mod): shap kütüphanesi yüklenmez; Ridge için doğrusal SHAP, diğer modellerde atlanır.
    Döndürür: 'tam' | 'doğrusal (hafif)' | 'atlandı (hafif mod)' | 'hata'."""
    if light:
        if isinstance(model.named_steps["m"], Ridge):
            linear_shap_report(model, X, outdir); return "doğrusal (hafif)"
        return "atlandı (hafif mod)"
    try:
        import matplotlib; matplotlib.use("Agg")
        import matplotlib.pyplot as plt, shap
        pre, est = model.named_steps["pre"], model.named_steps["m"]
        Xt = pre.transform(X); names = [n.split("__", 1)[1] for n in pre.get_feature_names_out()]
        if est.__class__.__name__ in ("RandomForestRegressor", "LGBMRegressor", "XGBRegressor"):
            sv = shap.TreeExplainer(est).shap_values(Xt)
        elif isinstance(est, Ridge):
            sv = shap.LinearExplainer(est, Xt).shap_values(Xt)
        else:
            sv = shap.Explainer(est.predict, Xt)(Xt).values
        pd.DataFrame({"feature": names, "mean_abs_shap": np.abs(sv).mean(0)}).sort_values(
            "mean_abs_shap", ascending=False).to_csv(outdir / "shap_importance.csv", index=False)
        for kind, fn in (("dot", "shap_beeswarm.png"), ("bar", "shap_bar.png")):
            shap.summary_plot(sv, Xt, feature_names=names, plot_type=kind, show=False, max_display=20)
            plt.tight_layout(); plt.savefig(outdir / fn, dpi=150); plt.close()
        return "tam"
    except Exception as e:
        print("SHAP üretilemedi:", type(e).__name__, e)
        return "hata"


def run(tbl, cols, n_iter=15, n_folds=5, n_blocks=12, seed=42, note="", only=None, n_jobs=-1, fixed_params=None, light=False):
    """only: model adları listesi (ör. ["Ridge"]); verilirse yalnızca bu adaylar denenir (uygulamadaki hızlı yeniden eğitim).
    n_jobs: RandomizedSearchCV paralelliği (uygulamada 1: paralel süreç kopyaları bellek aşımına yol açar).
    fixed_params: verilirse (tek aday ile) hiperparametre araması yapılmaz, bu parametrelerle sabit fit edilir (hafif mod).
    light: SHAP'ı shap kütüphanesi olmadan üret (Ridge) / atla."""
    num, cat = cols["numeric"], cols["categorical"]
    num = list(dict.fromkeys(num + [c for c in ("x", "y", "lat", "lon") if c in tbl.columns]))
    cat = list(dict.fromkeys(cat + [c for c in ("mahalle",) if c in tbl.columns]))
    tbl = tbl.reset_index(drop=True); X, y = tbl[num + cat], np.log(tbl["unit_tl_m2"].values)
    g = make_groups(tbl, n_blocks, seed); n_folds = min(n_folds, len(np.unique(g)))
    mdir = path("models_dir"); mdir.mkdir(parents=True, exist_ok=True)
    cur = mdir / "current.json"; prev = json.loads(cur.read_text(encoding="utf-8")) if cur.exists() else None
    cands, outer, rows, oof = candidates(seed, only), GroupKFold(n_splits=n_folds), [], {}
    if only:
        cands = {k: v for k, v in cands.items() if k in only} or cands   # bilinmeyen ad verilirse tüm adaylara dön
    fixed = fixed_params if (fixed_params and len(cands) == 1) else None   # sabit parametre yalnızca tek adayla anlamlı
    for name, (est, grid, scale) in cands.items():
        p = np.full(len(y), np.nan); s = np.full(len(y), np.nan); fr2 = []
        for tr, te in outer.split(X, y, g):
            rs = tune(est, grid, scale, num, cat, X.iloc[tr], y[tr], g[tr], n_iter, seed, n_jobs, fixed)
            p[te] = rs.predict(X.iloc[te])
            s[te] = smear_factor(rs.best_estimator_, X.iloc[tr], y[tr])   # yalnızca eğitim katından
            fr2.append(r2_score(np.exp(y[te]), np.exp(p[te]) * s[te]))
            del rs; gc.collect()
        m = score(y, p, s); m.update(model=name, smear_mean=float(np.mean(s)),
                                      fold_r2_mean=float(np.mean(fr2)), fold_r2_std=float(np.std(fr2)))
        rows.append(m); oof[name] = (p, s)
        print(f"{name:20s} R2={m['r2_tl']:.3f} RMSE={m['rmse_tl']:.0f} TL/m2 MdAPE=%{m['mdape']:.1f} (log-R2={m['r2_log']:.3f}, log-RMSE={m['rmse_log']:.3f})")
        gc.collect()
    comp = pd.DataFrame(rows).sort_values(["r2_tl", "rmse_log"], ascending=[False, True]).reset_index(drop=True)
    best = comp.loc[0, "model"]; est, grid, scale = cands[best]
    oof = {best: oof[best]}; gc.collect()   # diğer adayların OOF dizilerini bırak
    rs = tune(est, grid, scale, num, cat, X, y, g, n_iter, seed, n_jobs, fixed); model = rs.best_estimator_
    best_params = dict(rs.best_params_); del rs; gc.collect()
    smear = smear_factor(model, X, y)   # uygulamada tahmin = exp(model.predict) * smear
    q80, q90 = conformal_q(y - oof[best][0], 0.2), conformal_q(y - oof[best][0], 0.1)
    nums = [int(p.name[1:]) for p in mdir.glob("v[0-9][0-9][0-9]")]; ver = f"v{(max(nums) if nums else 0) + 1:03d}"
    vdir = mdir / ver; vdir.mkdir()
    shap_status = shap_report(model, X, vdir, light); gc.collect()
    cv_type = ("nested, mekânsal blok GroupKFold (mahalle blokları)" if fixed is None else
               "mekânsal blok GroupKFold (mahalle blokları); hafif mod: iç arama yok, hiperparametreler önceki sürümden sabit")
    prev_info = None
    if prev:
        pm = json.loads((mdir / prev["version"] / "metrics.json").read_text(encoding="utf-8"))
        prev_info = {"version": pm["version"], "created": pm["created"], "model": pm["model"], "best_cv": pm["best_cv"], "n_train": pm["n_train"]}
    metrics = {"version": ver, "created": dt.datetime.now().isoformat(timespec="seconds"), "model": best, "n_train": int(len(y)),
               "smear": smear, "smear_factor": smear,
               "cv": {"type": cv_type, "outer_folds": n_folds, "blocks": n_blocks,
                      "inner_folds": 3 if fixed is None else 0, "n_iter": n_iter if fixed is None else 0, "target": "ln(unit_tl_m2)"},
               "best_cv": comp.iloc[0].to_dict(), "comparison": comp.to_dict("records"), "best_params": best_params,
               "shap": shap_status, "n_jobs": n_jobs,
               "conformal": {"q80": q80, "q90": q90, "method": "split-conformal; artıklar dış-kat (mekânsal CV) tahminlerinden, ln ölçeği"},
               "previous": prev_info, "dummy_inputs": rasters_are_dummy(), "note": note,
               "candidates": list(cands),
               "libs": {"sklearn": sklearn.__version__, "pandas": pd.__version__}}
    joblib.dump(model, vdir / "model.joblib")
    (vdir / "feature_list.json").write_text(json.dumps({"numeric": num, "categorical": cat, "all": num + cat}, indent=2, ensure_ascii=False), encoding="utf-8")
    (vdir / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    comp.to_csv(vdir / "comparison.csv", index=False)
    oof_df = pd.DataFrame({"point_id": tbl["point_id"], "mahalle": tbl["mahalle"],
                           "imar_durumu": tbl["imar_durumu"] if "imar_durumu" in tbl else "",
                           "unit_tl_m2": np.exp(y), "pred_tl_m2": np.exp(oof[best][0]) * oof[best][1]})
    oof_df.to_csv(vdir / "oof_predictions.csv", index=False)
    by_imar(oof_df, oof[best][0], q80).to_csv(vdir / "by_imar_cv.csv", index=False)
    del oof_df, oof, X; gc.collect()
    cur.write_text(json.dumps({"version": ver, "created": metrics["created"]}), encoding="utf-8")
    print(f"\nEn iyi: {best} | {ver} kaydedildi | smearing={smear:.3f} | conformal q80={q80:.3f}, q90={q90:.3f} (ln)")
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-iter", type=int, default=15); ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--blocks", type=int, default=12); ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--quick", action="store_true"); a = ap.parse_args()
    run(pd.read_parquet(path("features_table")), json.loads(path("feature_columns").read_text(encoding="utf-8")),
        5 if a.quick else a.n_iter, a.folds, a.blocks, a.seed)