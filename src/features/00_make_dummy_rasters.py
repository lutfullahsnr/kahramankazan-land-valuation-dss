"""Üye A | ~10 sn'de SAHTE raster seti (manifest'te dummy=true). Gerçek veriyi 02_download_gee_rasters.py üretir."""
import argparse, datetime as dt, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import geopandas as gpd, numpy as np, rasterio
from rasterio.transform import from_origin
from scipy.ndimage import zoom
from src.common import RASTER_LAYERS, cfg, path


def smooth(h, w, rng, scale):
    s = rng.normal(size=(h // scale + 3, w // scale + 3))
    z = zoom(s, (h / (s.shape[0] - 1), w / (s.shape[1] - 1)), order=3)
    z = np.pad(z, ((0, max(0, h - z.shape[0])), (0, max(0, w - z.shape[1]))), mode="edge")[:h, :w]
    return ((z - z.min()) / (z.max() - z.min() + 1e-9)).astype("float32")


def main(force):
    c = cfg(); crs, res = c["crs_proj"], c["res_m"]
    mp = path("rasters_manifest", mkdir=True)
    if mp.exists() and not force and not json.loads(mp.read_text(encoding="utf-8")).get("dummy", True):
        sys.exit("Gerçek raster'lar mevcut. Üzerine yazmak için --force kullanın.")
    path("rasters_dir").mkdir(parents=True, exist_ok=True)
    xmin, ymin, xmax, ymax = gpd.read_file(path("value_points_gpkg")).to_crs(crs).total_bounds
    b = 15000
    x0, y1 = np.floor((xmin - b) / res) * res, np.ceil((ymax + b) / res) * res
    w, h = int(np.ceil((xmax + b - x0) / res)), int(np.ceil((y1 - (ymin - b)) / res))
    rng = np.random.default_rng(42)
    dem = (900 + 600 * smooth(h, w, rng, 80) + 60 * smooth(h, w, rng, 12)).astype("float32")
    gy, gx = np.gradient(dem, res)
    built = np.clip(smooth(h, w, rng, 50) * 1.5 - 0.35, 0, 1).astype("float32")
    ndvi = (-0.05 + 0.8 * smooth(h, w, rng, 40) - 0.3 * built).astype("float32")
    layers = {
        "ndvi": ndvi,
        "ndbi": (-0.4 + 0.7 * built + 0.1 * smooth(h, w, rng, 30)).astype("float32"),
        "mndwi": (-0.6 + 0.5 * smooth(h, w, rng, 60)).astype("float32"),
        "viirs_ntl": (40 * built ** 2 + 2 * smooth(h, w, rng, 20)).astype("float32"),
        "dem": dem, "slope": np.degrees(np.arctan(np.hypot(gx, gy))).astype("float32"), "builtup": built,
        "landcover": np.select([built > .5, ndvi > .45, ndvi > .2], [50, 10, 40], default=60).astype("int16"),
    }
    for n in RASTER_LAYERS:
        a = layers[n]
        with rasterio.open(path("rasters_dir") / f"{n}.tif", "w", driver="GTiff", height=h, width=w, count=1,
                           dtype=str(a.dtype), crs=f"EPSG:{crs}", transform=from_origin(x0, y1, res, res),
                           nodata=-9999, compress="deflate", tiled=True) as d:
            d.write(a, 1)
        print("yazıldı:", n)
    mp.write_text(json.dumps({
        "dummy": True, "note": "SAHTE VERİ - sonuçlar gerçek değildir",
        "created": dt.datetime.now().isoformat(timespec="seconds"),
        "grid": {"crs": f"EPSG:{crs}", "res_m": res, "x0": x0, "y1": y1, "width": w, "height": h},
        "layers": {n: {"file": f"{n}.tif"} for n in RASTER_LAYERS}}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--force", action="store_true")
    main(ap.parse_args().force)