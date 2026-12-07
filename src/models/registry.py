"""Üye B | models/current.json işaretçisinden model paketini yükler (K5)."""
import json
import joblib
from src.common import path


def load_current():
    p = path("models_dir") / "current.json"
    if not p.exists():
        return None
    d = path("models_dir") / json.loads(p.read_text(encoding="utf-8"))["version"]
    rd = lambda f: json.loads((d / f).read_text(encoding="utf-8"))
    return {"model": joblib.load(d / "model.joblib"), "features": rd("feature_list.json"), "metrics": rd("metrics.json"), "dir": d}