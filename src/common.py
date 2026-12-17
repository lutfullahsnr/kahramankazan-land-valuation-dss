"""Ortak yapılandırma okuyucu. Tüm scriptler yolları ve parametreleri BURADAN alır."""
import json
from functools import lru_cache
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
RASTER_LAYERS = ["ndvi", "ndbi", "mndwi", "viirs_ntl", "dem", "slope", "builtup", "landcover"]

DEFAULTS = {
    "crs_proj": 32636, "res_m": 30, "study_buffer_m": 5000,
    "buffers_m": [250, 500, 1000], "grid_cell_m": 250,
    "value_points_gpkg": "data/processed/value_points.gpkg",
    "value_points_csv": "data/processed/value_points.csv",
    "rasters_dir": "data/raw_layers/rasters",
    "rasters_manifest": "data/raw_layers/rasters/rasters_manifest.json",
    "vectors_gpkg": "data/raw_layers/vectors/osm.gpkg",
    "vectors_manifest": "data/raw_layers/vectors/vectors_manifest.json",
    "vectors_user_gpkg": "data/raw_layers/vectors/user_layers.gpkg",   # uygulamadan yüklenen öznitelik katmanları (OSM'e eklenir)
    "mahalle_eslestirme": "data/raw_layers/vectors/mahalle_eslestirme.csv",
    "raster_features": "data/processed/raster_features.parquet",
    "features_table": "data/processed/features_table.parquet",
    "features_table_user": "data/processed/features_table_user.parquet",
    "feature_columns": "data/processed/feature_columns.json",
    "models_dir": "models",
    "grid_gpkg": "data/grid/grid_predictions.gpkg",
    "grid_meta": "data/grid/grid_meta.json",
    "project_meta": "config/project_meta.yaml",
}


def _flatten(d, out=None):
    out = {} if out is None else out
    for k, v in d.items():
        _flatten(v, out) if isinstance(v, dict) else out.__setitem__(k, v)
    return out


@lru_cache(maxsize=1)
def cfg():
    c = dict(DEFAULTS)
    for f in ("config/paths.yaml", "config/features.yaml"):
        p = ROOT / f
        if p.exists():
            c.update(_flatten(yaml.safe_load(p.read_text(encoding="utf-8")) or {}))
    return c


def path(key, mkdir=False):
    p = ROOT / cfg()[key]
    if mkdir:
        p.parent.mkdir(parents=True, exist_ok=True)
    return p


def rasters_are_dummy():
    m = path("rasters_manifest")
    return (not m.exists()) or bool(json.loads(m.read_text(encoding="utf-8")).get("dummy", False))