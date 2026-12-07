"""Yerel veri erişimi. Hiçbir dış API çağrısı yok. Model/grid yoksa otomatik DEMO (IDW) moduna düşer."""
import base64, io, json
import geopandas as gpd, matplotlib.colors as mc, matplotlib.pyplot as plt, numpy as np, pandas as pd, streamlit as st
from pyproj import Transformer
from scipy.spatial import cKDTree
from shapely.geometry import Point
from src.common import cfg, path

TO_UTM = Transformer.from_crs(4326, cfg()["crs_proj"], always_xy=True)
TO_LL = Transformer.from_crs(cfg()["crs_proj"], 4326, always_xy=True)
FALLBACK = {"imar_durumu": ["Tarla", "Konut", "Ticari", "Konut+Ticari", "Sanayi", "Bağ-Bahçe", "Diğer"],
            "tapu_durumu": ["Müstakil", "Hisseli", "Tahsis", "Zilyetlik", "Diğer", "Belirtilmemiş"],
            "kimden": ["Sahibinden", "Emlak Ofisinden", "İnşaat Firmasından", "Bankadan", "Belediyeden", "Diğer"]}


@st.cache_data
def points():
    return pd.DataFrame(gpd.read_file(path("value_points_gpkg")).drop(columns="geometry"))


def categories():
    p = points()
    return {k: sorted(set(p[k].dropna()) | set(v)) for k, v in FALLBACK.items()}


@st.cache_resource
def bundle():
    try:
        from src.models.registry import load_current
        return load_current()
    except Exception:
        return None


@st.cache_data
def boundary_ll():
    try:
        return gpd.read_file(path("vectors_gpkg"), layer="ilce_siniri").to_crs(4326)
    except Exception:
        return None


@st.cache_resource
def boundary_utm():
    try:
        return gpd.read_file(path("vectors_gpkg"), layer="ilce_siniri").to_crs(cfg()["crs_proj"]).geometry.union_all()
    except Exception:
        return None


def inside(x, y, tol=250):
    b = boundary_utm()
    return True if b is None else bool(b.buffer(tol).contains(Point(x, y)))


def demo_idw(x, y, k=8, loo=False):
    p = points(); t = cKDTree(p[["x", "y"]].values)
    d, i = t.query(np.c_[x, y], k=k + int(loo))
    if loo:
        d, i = d[:, 1:], i[:, 1:]
    w = 1 / np.maximum(d, 50) ** 2
    return np.exp((np.log(p["unit_tl_m2"].values[i]) * w).sum(1) / w.sum(1))


@st.cache_data
def grid():
    """(DataFrame, is_demo). Gerçek grid yoksa noktalardan IDW ile örnek grid."""
    p = path("grid_gpkg")
    if p.exists():
        return pd.DataFrame(gpd.read_file(p, layer="grid").drop(columns="geometry")), False
    pts = points(); cell = 500
    gx, gy = [v.ravel() for v in np.meshgrid(np.arange(pts.x.min() - 3000, pts.x.max() + 3000, cell),
                                              np.arange(pts.y.min() - 3000, pts.y.max() + 3000, cell))]
    keep = cKDTree(pts[["x", "y"]].values).query(np.c_[gx, gy])[0] < 6000; gx, gy = gx[keep], gy[keep]
    pr = demo_idw(gx, gy)
    return pd.DataFrame({"cell_id": range(len(gx)), "x": gx, "y": gy, "pred_tl_m2": pr, "lo80": pr * .8, "hi80": pr * 1.2,
                         "lo90": pr * .75, "hi90": pr * 1.3, "price_index": 100 * pr / np.median(pr), "mahalle": ""}), True


def grid_meta():
    p = path("grid_meta")
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def overlay(df, col, cmap="viridis", pct=(2, 98)):
    """Düzenli grid -> PNG data-URI + WGS84 sınırları (harici istek yok)."""
    xs, ys = np.sort(df.x.unique()), np.sort(df.y.unique())
    cell = float(np.min(np.diff(xs))) if len(xs) > 1 else 250.0
    ix = np.rint((df.x.values - xs[0]) / cell).astype(int); iy = np.rint((df.y.values - ys[0]) / cell).astype(int)
    arr = np.full((iy.max() + 1, ix.max() + 1), np.nan); arr[iy, ix] = df[col].values
    vmin, vmax = np.nanpercentile(arr, pct)
    rgba = plt.get_cmap(cmap)(mc.Normalize(vmin, vmax)(arr)); rgba[np.isnan(arr)] = 0
    buf = io.BytesIO(); plt.imsave(buf, np.flipud(rgba), format="png")
    uri = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    x0, y0 = xs[0] - cell / 2, ys[0] - cell / 2
    lons, lats = TO_LL.transform([x0, x0 + arr.shape[1] * cell], [y0, y0 + arr.shape[0] * cell])
    return uri, [[min(lats), min(lons)], [max(lats), max(lons)]], float(vmin), float(vmax)


def _prep_features(xy, attrs, b, extras=None):
    from src.features.featlib import compute_features, mahalle_of
    xy = np.asarray(xy, dtype=float)
    F = compute_features(xy, attrs, extras).copy()
    feat = b["features"]["all"]
    if "x" in feat and "x" not in F.columns:
        F["x"] = xy[:, 0]
    if "y" in feat and "y" not in F.columns:
        F["y"] = xy[:, 1]
    if ("lat" in feat or "lon" in feat) and ("lat" not in F.columns or "lon" not in F.columns):
        lons, lats = TO_LL.transform(xy[:, 0], xy[:, 1])
        if "lon" in feat and "lon" not in F.columns:
            F["lon"] = lons
        if "lat" in feat and "lat" not in F.columns:
            F["lat"] = lats
    if "mahalle" in feat and "mahalle" not in F.columns:
        F["mahalle"] = mahalle_of(xy)
    if "log_m2" in feat and "log_m2" not in F.columns and "m2" in F.columns:
        F["log_m2"] = np.log(np.maximum(pd.to_numeric(F["m2"], errors="coerce"), 1.0))
    for col in feat:
        if col not in F.columns:
            F[col] = np.nan
    return F


def predict_point(x, y, attrs, extras=None):
    b = bundle()
    if b is None:
        p = float(demo_idw(x, y)[0])
        return {"pred": p, "lo80": p * .8, "hi80": p * 1.2, "lo90": p * .75, "hi90": p * 1.3, "demo": True}
    F = _prep_features([[x, y]], pd.DataFrame([attrs]), b, extras)
    lp = float(b["model"].predict(F[b["features"]["all"]])[0]); c = b["metrics"]["conformal"]
    smear = float(b["metrics"].get("smear_factor", b["metrics"].get("smear", 1.0)))
    return {"pred": float(np.exp(lp) * smear),
            "lo80": float(np.exp(lp - c["q80"]) * smear), "hi80": float(np.exp(lp + c["q80"]) * smear),
            "lo90": float(np.exp(lp - c["q90"]) * smear), "hi90": float(np.exp(lp + c["q90"]) * smear),
            "demo": False, "features": F}


def label(ratio, tol=0.15):
    return "Ucuz" if ratio < 1 - tol else ("Pahalı" if ratio > 1 + tol else "Makul")


@st.cache_data
def listing_eval():
    """İlanlar için tahmin (varsa model OOF tahmini, yoksa demo leave-one-out IDW) ve ±%15 sınıfı."""
    p = points().copy(); b = bundle(); f = (b["dir"] / "oof_predictions.csv") if b else None
    if f is not None and f.exists():
        p = p.merge(pd.read_csv(f)[["point_id", "pred_tl_m2"]], on="point_id", how="left").rename(columns={"pred_tl_m2": "pred"})
    else:
        p["pred"] = demo_idw(p[["x", "y"]].values.T[0], p[["x", "y"]].values.T[1], loo=True)
    p["oran"] = p["unit_tl_m2"] / p["pred"]; p["sinif"] = p["oran"].map(label)
    return p