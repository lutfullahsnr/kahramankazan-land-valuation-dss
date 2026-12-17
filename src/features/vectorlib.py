"""Üye B | Vektör katmanlarından mesafe ve yoğunluk öznitelikleri (+ What-If için sanal nokta desteği)."""
import re
import geopandas as gpd, numpy as np, pandas as pd, shapely
from shapely import STRtree
from src.common import cfg, path

DIST = {"ilce_merkezi": "dist_ilce_merkezi", "d750": "dist_d750", "osb": "dist_osb", "ana_yol": "dist_ana_yol",
        "durak": "dist_durak", "okul": "dist_okul", "hastane": "dist_hastane", "park": "dist_park"}
COUNT = {"durak": ("n_durak_1000", 1000), "okul": ("n_okul_1000", 1000), "park": ("n_park_1000", 1000)}
SCEN = {"metro": "durak", "park": "park"}   # What-If: eklenen nokta türü -> katman
MATCH_MIN = 0.85   # mahalle_eslestirme.csv'de bundan düşük skorlu satırlar bulanık/yanlış eşleşmedir (ör. Aydın -> Kayı)


def strip_mahalle(name):
    """'Fatih Mahallesi' -> 'Fatih' (OSM'deki 'Maallesi' gibi yazım hatalarını da ayıklar)."""
    return re.sub(r"\s+Ma\w*lles[iı]$", "", str(name).strip(), flags=re.IGNORECASE)


def mahalle_name_map(osm_names):
    """OSM poligon adı -> ilan verisindeki (eğitimdeki) mahalle adı.
    Önce mahalle_eslestirme.csv'nin güvenilir satırları (skor >= MATCH_MIN; aynı OSM adına birden çok
    ilan adı eşleşmişse en yüksek skorlu olan), yoksa ' Mahallesi' eki ayıklanmış ad."""
    m = {n: strip_mahalle(n) for n in osm_names}
    p = path("mahalle_eslestirme")
    if p.exists():
        t = pd.read_csv(p, encoding="utf-8-sig").dropna(subset=["ilan_mahalle", "osm_mahalle"])
        t = t[t["skor"] >= MATCH_MIN].sort_values("skor", ascending=False).drop_duplicates("osm_mahalle")
        m.update({o: i for o, i in zip(t["osm_mahalle"], t["ilan_mahalle"]) if o in m})
    return m


# Uygulamadan (p7) nokta olarak eklenebilen öznitelik katmanları -> etkiledikleri öznitelikler DIST/COUNT'tan gelir
USER_LAYERS = {"park": "Park / yeşil alan", "okul": "Okul", "durak": "Toplu taşıma durağı / metro istasyonu", "hastane": "Hastane"}


def read_user_layers():
    """data/raw_layers/vectors/user_layers.gpkg -> {katman: GeoDataFrame (proje CRS)}; dosya yoksa boş."""
    p = path("vectors_user_gpkg")
    if not p.exists():
        return {}
    crs = cfg()["crs_proj"]
    return {n: gpd.read_file(p, layer=n).to_crs(crs) for n in gpd.list_layers(p)["name"] if n in USER_LAYERS}


def add_user_features(layer, gdf):
    """Doğrulanmış noktaları kullanıcı katmanına ekler (OSM dosyasına dokunmaz). Toplam kullanıcı nokta sayısını döndürür."""
    if layer not in USER_LAYERS:
        raise ValueError(f"Desteklenmeyen katman: {layer}")
    crs = cfg()["crs_proj"]
    new = gpd.GeoDataFrame({"name": gdf["name"].astype(str).values if "name" in gdf else [""] * len(gdf), "kaynak": "kullanici"},
                           geometry=gdf.geometry.to_crs(crs).values, crs=crs)
    old = read_user_layers().get(layer)
    out = new if old is None else gpd.GeoDataFrame(pd.concat([old[["name", "kaynak", "geometry"]], new], ignore_index=True), crs=crs)
    p = path("vectors_user_gpkg", mkdir=True)
    out.to_file(p, layer=layer, driver="GPKG")   # yalnızca bu katman yeniden yazılır, diğerleri korunur
    return len(out)


def reset_user_layers():
    p = path("vectors_user_gpkg")
    if p.exists():
        p.unlink()


class VectorStack:
    def __init__(self, gpkg=None):
        gpkg = gpkg or path("vectors_gpkg"); crs = cfg()["crs_proj"]
        names = set(gpd.list_layers(gpkg)["name"]); self.g, self.tree = {}, {}
        user = read_user_layers() if gpkg == path("vectors_gpkg") else {}
        for n in set(DIST) | {"mahalle_siniri", "ilce_siniri"}:
            if n in names:
                self.g[n] = gpd.read_file(gpkg, layer=n).to_crs(crs)
            if n in user:   # OSM katmanı + uygulamadan eklenen noktalar
                self.g[n] = (user[n][["geometry"]] if n not in self.g else
                             gpd.GeoDataFrame(pd.concat([self.g[n][["geometry"]], user[n][["geometry"]]], ignore_index=True), crs=crs))
            if n in DIST and n in self.g:
                self.tree[n] = STRtree(self.g[n].geometry.values)
        if "mahalle_siniri" in self.g:   # poligon adlarını eğitimdeki ilan mahalle adlarıyla aynı yazıma getir
            mg = self.g["mahalle_siniri"]
            mg["name"] = mg["name"].map(mahalle_name_map(mg["name"].dropna().unique())).fillna("")

    def _dist(self, n, pts):
        if n not in self.tree:
            return np.full(len(pts), np.nan)
        return self.tree[n].query_nearest(pts, return_distance=True, all_matches=False)[1]

    def features(self, xy, extras=None):
        xy = np.asarray(xy, float).reshape(-1, 2); pts = shapely.points(xy[:, 0], xy[:, 1])
        ex = {k: shapely.points(np.asarray(v, float).reshape(-1, 2)[:, 0], np.asarray(v, float).reshape(-1, 2)[:, 1])
              for k, v in (extras or {}).items() if len(v)}
        o = {}
        for n, col in DIST.items():
            d = self._dist(n, pts)
            for kind, e in ex.items():
                if SCEN.get(kind) == n:
                    d = np.fmin(d, np.min([shapely.distance(pts, p) for p in e], axis=0))
            o[col] = d
        for n, (col, r) in COUNT.items():
            if n in self.tree:
                cnt = np.bincount(self.tree[n].query(shapely.buffer(pts, r), predicate="intersects")[0], minlength=len(pts)).astype(float)
            else:
                cnt = np.full(len(pts), np.nan)
            for kind, e in ex.items():
                if SCEN.get(kind) == n:
                    cnt = cnt + np.sum([shapely.distance(pts, p) <= r for p in e], axis=0)
            o[col] = cnt
        return pd.DataFrame(o)

    def mahalle(self, xy):
        xy = np.asarray(xy, float).reshape(-1, 2)
        if "mahalle_siniri" not in self.g:
            return np.array([""] * len(xy), dtype=object)
        p = gpd.GeoDataFrame(geometry=shapely.points(xy[:, 0], xy[:, 1]), crs=cfg()["crs_proj"])
        j = gpd.sjoin(p, self.g["mahalle_siniri"][["name", "geometry"]], how="left", predicate="within")
        return j[~j.index.duplicated()].reindex(range(len(p)))["name"].fillna("").values