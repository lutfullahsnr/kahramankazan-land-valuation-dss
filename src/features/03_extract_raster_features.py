"""Üye A | Kontrat 1 noktaları için raster öznitelikleri (nokta + 250/500/1000 m buffer ortalamaları) -> raster_features.parquet (K2b)"""
import argparse, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import geopandas as gpd, numpy as np
from src.common import cfg, path, rasters_are_dummy
from src.features.rasterlib import RasterStack


def main(points, out):
    pts = gpd.read_file(points).to_crs(cfg()["crs_proj"])
    f = RasterStack().features(np.c_[pts.geometry.x, pts.geometry.y])
    f.insert(0, "point_id", pts["point_id"].values)
    out.parent.mkdir(parents=True, exist_ok=True); f.to_parquet(out, index=False)
    nan = f.isna().mean(); nan = nan[nan > 0].round(3)
    print(f"{len(f)} nokta x {f.shape[1] - 1} öznitelik -> {out}")
    print("NaN oranı > 0:", nan.to_dict() if len(nan) else "yok")
    if rasters_are_dummy():
        print("UYARI: SAHTE raster kullanıldı!")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--points", default=str(path("value_points_gpkg")))
    ap.add_argument("--out", default=str(path("raster_features")))
    a = ap.parse_args(); main(a.points, Path(a.out))