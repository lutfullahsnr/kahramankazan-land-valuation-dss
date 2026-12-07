"""Üye A | Raster'dan nokta ve buffer öznitelikleri. Eğitim, grid ve uygulama AYNI sınıfı kullanır."""
from pathlib import Path
import numpy as np, pandas as pd, rasterio
from src.common import RASTER_LAYERS, cfg, path

CONT = ["ndvi", "ndbi", "mndwi", "viirs_ntl", "slope", "builtup"]
LC = {"crop": [40], "bare": [60], "green": [10, 20, 30]}   # ESA WorldCover sınıfları


class RasterStack:
    def __init__(self, rdir=None):
        rdir = Path(rdir or path("rasters_dir"))
        self.res = cfg()["res_m"]; self.buffers = list(cfg()["buffers_m"])
        self.pad = int(np.ceil(max(self.buffers + [1000]) / self.res)) + 2
        self.a, self.shape = {}, None
        for n in RASTER_LAYERS:
            with rasterio.open(rdir / f"{n}.tif") as s:
                arr = s.read(1).astype("float32")
                if s.nodata is not None and not np.isnan(s.nodata):
                    arr[arr == s.nodata] = np.nan
                arr[~np.isfinite(arr)] = np.nan
                if self.shape is None:
                    self.x0, self.y1, self.shape = s.transform.c, s.transform.f, arr.shape
                elif arr.shape != self.shape:
                    raise ValueError(f"{n}.tif ızgarası diğerleriyle uyuşmuyor")
            self.a[n] = np.pad(arr, self.pad, constant_values=np.nan)
        self._m = {}

    def _win(self, n, x, y, r):
        if r not in self._m:
            k = int(np.ceil(r / self.res)); yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
            self._m[r] = (k, (xx ** 2 + yy ** 2) * self.res ** 2 <= r ** 2)
        k, m = self._m[r]
        c = int((x - self.x0) // self.res) + self.pad; rr = int((self.y1 - y) // self.res) + self.pad
        A = self.a[n]
        if rr - k < 0 or c - k < 0 or rr + k + 1 > A.shape[0] or c + k + 1 > A.shape[1]:
            return np.array([])
        v = A[rr - k:rr + k + 1, c - k:c + k + 1][m]
        return v[~np.isnan(v)]

    def mean(self, n, x, y, r):
        v = self._win(n, x, y, r); return float(v.mean()) if v.size else np.nan

    def frac(self, n, x, y, r, classes):
        v = self._win(n, x, y, r); return float(np.isin(v, classes).mean()) if v.size else np.nan

    def features(self, xy):
        rows = []
        for x, y in np.asarray(xy, float).reshape(-1, 2):
            d = {f"{n}_{r}": self.mean(n, x, y, r) for n in CONT for r in self.buffers}
            d["elev_pt"] = self.mean("dem", x, y, self.res / 2)
            d["elev_mean_1000"] = self.mean("dem", x, y, 1000)
            for k, cl in LC.items():
                d[f"lc_{k}_500"] = self.frac("landcover", x, y, 500, cl)
            rows.append(d)
        return pd.DataFrame(rows)