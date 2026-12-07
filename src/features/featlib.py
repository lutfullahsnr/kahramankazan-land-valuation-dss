"""Üye B | K4: compute_features(xy, attrs, extras). Eğitim/grid/uygulama farkını sıfırlar."""
from functools import lru_cache
import numpy as np, pandas as pd
from src.features.rasterlib import RasterStack
from src.features.vectorlib import VectorStack

ATTR_NUM = ["m2_log", "kaks", "gabari", "kaks_eksik"]
ATTR_CAT = ["imar_durumu", "tapu_durumu", "kimden"]


def attr_frame(a):
    a = a.reset_index(drop=True); o = pd.DataFrame(index=a.index)
    o["m2_log"] = np.log(pd.to_numeric(a["m2"]))
    for c in ("kaks", "gabari"):
        o[c] = pd.to_numeric(a[c], errors="coerce") if c in a else np.nan
    flat = a["imar_durumu"].isin(["Tarla", "Bağ-Bahçe"])
    o.loc[flat, ["kaks", "gabari"]] = o.loc[flat, ["kaks", "gabari"]].fillna(0.0)
    o["kaks_eksik"] = o["kaks"].isna().astype(int)
    for c in ATTR_CAT:
        o[c] = a[c].astype(str)
    return o


@lru_cache(maxsize=1)
def _stacks():
    return RasterStack(), VectorStack()


def vector_stack():
    return _stacks()[1]


def mahalle_of(xy):
    return _stacks()[1].mahalle(xy)


def compute_features(xy, attrs, extras=None):
    xy = np.asarray(xy, float).reshape(-1, 2); rs, vs = _stacks()
    return pd.concat([attr_frame(attrs), rs.features(xy), vs.features(xy, extras)], axis=1)