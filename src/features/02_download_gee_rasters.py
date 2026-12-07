"""Üye A | GEE'den 8 raster (EPSG:32636, 30 m, ilçe + 5 km tampon). SADECE HAZIRLIK AŞAMASI; uygulama GEE'ye bağlanmaz.
Kurulum: pip install earthengine-api requests ; earthengine authenticate
Çalıştır: python src/features/02_download_gee_rasters.py --project <gee-proje-id>
Not: ilçe sınırı (osm.gpkg) henüz yoksa GEÇİCİ kapsam kullanılır; sınır gelince TÜM katmanları yeniden indirin."""
import argparse, datetime as dt, io, json, sys, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import ee, geopandas as gpd, numpy as np, rasterio, requests
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
from shapely.geometry import box
from src.common import RASTER_LAYERS, cfg, path

NODATA, TILE = -9999, 1200


def extent():
    c = cfg(); crs, res, buf = c["crs_proj"], c["res_m"], c["study_buffer_m"]; g, src = None, ""
    if path("vectors_gpkg").exists():
        try:
            g, src = gpd.read_file(path("vectors_gpkg"), layer="ilce_siniri").to_crs(crs), "osm.gpkg:ilce_siniri"
        except Exception:
            g = None
    if g is None and c.get("study_bbox_wgs84"):
        g, src = gpd.GeoSeries([box(*c["study_bbox_wgs84"])], crs=4326).to_crs(crs), "config:study_bbox_wgs84"
    if g is None:
        g, src, buf = gpd.read_file(path("value_points_gpkg")).to_crs(crs), "ilan noktaları (GEÇİCİ)", buf + 15000
    xmin, ymin, xmax, ymax = g.total_bounds
    x0, y1 = np.floor((xmin - buf) / res) * res, np.ceil((ymax + buf) / res) * res
    return x0, y1, int(np.ceil((xmax + buf - x0) / res)), int(np.ceil((y1 - (ymin - buf)) / res)), src


def build(a, region, crs, res):
    s2 = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(region)
          .filterDate(a.s2_start, a.s2_end).filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 30)))
    n = s2.size().getInfo()
    if n == 0:
        sys.exit("Sentinel-2 sahnesi yok; tarih aralığını genişletin.")
    t0 = ee.Date(s2.aggregate_min("system:time_start")).format("YYYY-MM-dd").getInfo()
    t1 = ee.Date(s2.aggregate_max("system:time_start")).format("YYYY-MM-dd").getInfo()

    def mask(i):
        s = i.select("SCL")
        return i.updateMask(s.neq(3).And(s.neq(8)).And(s.neq(9)).And(s.neq(10)).And(s.neq(11)))

    med = s2.map(mask).median().setDefaultProjection(s2.first().select("B8").projection())
    prj = dict(crs=f"EPSG:{crs}", scale=res)
    agg = lambda i: i.reduceResolution(ee.Reducer.mean(), maxPixels=1024).reproject(**prj)
    rsm = lambda i: i.resample("bilinear").reproject(**prj)
    dem = ee.Image("USGS/SRTMGL1_003")
    wc = ee.ImageCollection("ESA/WorldCover/v200").first().select("Map")
    viirs = (ee.ImageCollection("NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG").select("avg_rad")
             .sort("system:time_start", False).limit(12).mean())
    s2n, s2d = "COPERNICUS/S2_SR_HARMONIZED", f"{t0}..{t1} ({n} sahne, bulut<%30, SCL maskeli median)"
    return {
        "ndvi": (agg(med.normalizedDifference(["B8", "B4"])), s2n + " (B8,B4)", s2d, 10, "10 m -> 30 m ortalama"),
        "ndbi": (agg(med.normalizedDifference(["B11", "B8"])), s2n + " (B11,B8)", s2d, 20, "20/10 m -> 30 m ortalama"),
        "mndwi": (agg(med.normalizedDifference(["B3", "B11"])), s2n + " (B3,B11)", s2d, 20, "20/10 m -> 30 m ortalama"),
        "viirs_ntl": (rsm(viirs), "NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG avg_rad", "son 12 mevcut ay ortalaması", 463, "bilinear"),
        "dem": (rsm(dem.select("elevation")), "USGS/SRTMGL1_003", "2000", 30, "bilinear"),
        "slope": (rsm(ee.Terrain.slope(dem)), "USGS/SRTMGL1_003 (ee.Terrain.slope)", "2000", 30, "bilinear"),
        "builtup": (wc.eq(50).reduceResolution(ee.Reducer.mean(), maxPixels=1024).reproject(**prj),
                    "ESA/WorldCover/v200 sınıf 50 payı", "2021", 10, "10 m -> 30 m ortalama (0-1)"),
        "landcover": (wc.reduceResolution(ee.Reducer.mode(), maxPixels=1024).reproject(**prj),
                      "ESA/WorldCover/v200 Map", "2021", 10, "10 m -> 30 m mod"),
    }


def download(img, name, x0, y1, w, h, res, crs):
    img = img.unmask(NODATA).toFloat()
    arr = np.full((h, w), NODATA, "float32")
    for r0 in range(0, h, TILE):
        for c0 in range(0, w, TILE):
            th, tw = min(TILE, h - r0), min(TILE, w - c0)
            tx, ty = x0 + c0 * res, y1 - r0 * res
            reg = ee.Geometry.Rectangle([tx, ty - th * res, tx + tw * res, ty], proj=f"EPSG:{crs}", geodesic=False)
            url = img.getDownloadURL({"name": name, "format": "GEO_TIFF", "region": reg, "crs": f"EPSG:{crs}",
                                      "crs_transform": [res, 0, tx, 0, -res, ty]})
            r = requests.get(url, timeout=900); r.raise_for_status(); b = r.content
            if b[:2] == b"PK":
                z = zipfile.ZipFile(io.BytesIO(b)); b = z.read(next(f for f in z.namelist() if f.endswith(".tif")))
            with MemoryFile(b) as mf, mf.open() as s:
                t = s.read(1)[:th, :tw]
                arr[r0:r0 + t.shape[0], c0:c0 + t.shape[1]] = t
            print(f"  {name}: karo r{r0} c{c0} tamam")
    arr[~np.isfinite(arr)] = NODATA
    return arr


def main(a):
    c = cfg(); crs, res = c["crs_proj"], c["res_m"]
    try:
        ee.Initialize(project=a.project)
    except Exception:
        ee.Authenticate(); ee.Initialize(project=a.project)
    x0, y1, w, h, src = extent()
    print(f"Kapsam: {w}x{h} px | kaynak: {src}")
    region = ee.Geometry.Rectangle([x0, y1 - h * res, x0 + w * res, y1], proj=f"EPSG:{crs}", geodesic=False)
    T = build(a, region, crs, res)
    names = a.layers.split(",") if a.layers else RASTER_LAYERS
    mp = path("rasters_manifest", mkdir=True)
    old = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
    man = {} if old.get("dummy", True) else old
    grid = {"crs": f"EPSG:{crs}", "res_m": res, "x0": x0, "y1": y1, "width": w, "height": h}
    if man.get("grid") and man["grid"] != grid and a.layers:
        sys.exit("Kapsam önceki indirmeden farklı; --layers kullanmadan TÜM katmanları yeniden indirin.")
    man["layers"] = man.get("layers", {}) if man.get("grid") == grid else {}
    path("rasters_dir").mkdir(parents=True, exist_ok=True)
    for n in names:
        img, ds, dates, native, how = T[n]
        arr = download(img, n, x0, y1, w, h, res, crs)
        dtype = "int16" if n == "landcover" else "float32"
        with rasterio.open(path("rasters_dir") / f"{n}.tif", "w", driver="GTiff", height=h, width=w, count=1,
                           dtype=dtype, crs=f"EPSG:{crs}", transform=from_origin(x0, y1, res, res),
                           nodata=NODATA, compress="deflate", tiled=True) as d:
            d.write(arr.astype(dtype), 1)
        man["layers"][n] = {"file": f"{n}.tif", "source": ds, "date_range": dates, "native_resolution_m": native,
                            "target_resolution_m": res, "resampling": how, "nodata": NODATA}
    man.update(dummy=False, grid=grid, extent_source=src, created=dt.datetime.now().isoformat(timespec="seconds"))
    mp.write_text(json.dumps(man, indent=2, ensure_ascii=False), encoding="utf-8")
    print("manifest yazıldı:", mp)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--s2-start", dest="s2_start", default="2026-06-01")
    ap.add_argument("--s2-end", dest="s2_end", default="2026-12-05")
    ap.add_argument("--layers", default="")
    main(ap.parse_args())