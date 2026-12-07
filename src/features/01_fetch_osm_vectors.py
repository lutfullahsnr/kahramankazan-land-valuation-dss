"""Üye B | OSM -> data/raw_layers/vectors/osm.gpkg (K3) + mahalle_eslestirme.csv. HAZIRLIK aşaması (internet gerekir).
D-750, OSB ve mahalle sayısını çıktıdan MUTLAKA harita üzerinde doğrulayın."""
import argparse, datetime as dt, difflib, json, re, sys
from pathlib import Path
ROOT = Path(_file).resolve().parents[2] if "file_" in globals() else Path.cwd()
sys.path.insert(0, str(ROOT))
import geopandas as gpd, numpy as np, osmnx as ox, pandas as pd
from src.common import cfg, path

CRS = cfg()["crs_proj"]
for k in ("timeout", "requests_timeout"):
    setattr(ox.settings, k, 300)
ox.settings.use_cache = True
TR = str.maketrans({
    "\u0130": "i", "I": "i", "\u0131": "i",
    "\u00d6": "o", "\u00f6": "o",
    "\u00dc": "u", "\u00fc": "u",
    "\u00c7": "c", "\u00e7": "c",
    "\u011e": "g", "\u011f": "g",
    "\u015e": "s", "\u015f": "s",
})
KEEP = ["name", "ref", "highway", "amenity", "leisure", "landuse", "place", "admin_level", "railway", "public_transport"]


def norm(s):
    s = re.sub(r"\b(mahallesi|mahalle|mah|mh)\b", " ", str(s).translate(TR).lower())
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def get(poly, tags, label):
    try:
        g = ox.features_from_polygon(poly, tags)
    except Exception as e:
        print(f"  [{label}] sonuç yok/hata: {type(e)._name_}")
        return gpd.GeoDataFrame(geometry=[], crs=4326)
    print(f"  [{label}] {len(g)} nesne")
    return g.reset_index(drop=True)


def slim(g):
    if g.empty:
        return g
    k = [c for c in KEEP if c in g.columns]
    g = g[k + ["geometry"]].copy()
    for c in k:
        g[c] = g[c].astype(str).replace({"nan": "", "None": ""})
    return g.to_crs(CRS)


def main(a):
    out = path("vectors_gpkg", mkdir=True)
    if out.exists():
        out.unlink()
    counts = {}

    def put(name, g):
        if g is None or len(g) == 0:
            print(f"  UYARI: '{name}' boş, yazılmadı"); return
        g = g.explode(index_parts=False); g.to_file(out, layer=name, driver="GPKG"); counts[name] = len(g)

    ilce = ox.geocode_to_gdf("Kahramankazan, Ankara, Turkey")
    ilce = ilce[ilce.geometry.geom_type.isin(["Polygon", "MultiPolygon"])].to_crs(CRS)
    area = ilce.geometry.area.sum() / 1e6
    print(f"İlçe alanı: {area:.0f} km²" + ("" if 300 < area < 4000 else "  <-- UYARI: beklenmedik, sınırı doğrulayın"))
    poly = ilce.geometry.union_all()
    put("ilce_siniri", ilce[["geometry"]].assign(name="Kahramankazan"))
    q = gpd.GeoSeries([poly.buffer(cfg()["study_buffer_m"])], crs=CRS).to_crs(4326).iloc[0]

    # --- mahalleler ---
    m = slim(get(q, {"boundary": "administrative", "admin_level": ["8", "9", "10"]}, "mahalle adayları"))
    if m.empty:
        sys.exit("Mahalle sınırı alınamadı.")
    m = m[m.geometry.geom_type.isin(["Polygon", "MultiPolygon"]) & (m["name"] != "")]
    m = m[m.geometry.representative_point().within(poly)]
    cands = [a.levels.split(",")] if a.levels else [["9"], ["10"], ["9", "10"], ["8", "9", "10"]]
    best = min(cands, key=lambda L: (abs(m[m["admin_level"].isin(L)]["name"].nunique() - 48), len(L)))
    mah = m[m["admin_level"].isin(best)].drop_duplicates("name")
    print(f"Seçilen admin_level: {best} -> {len(mah)} mahalle (hedef 48; tutmuyorsa --levels ile deneyin)")
    put("mahalle_siniri", mah[["name", "admin_level", "geometry"]])

    # --- mahalle eşleştirme (elle düzenlenmişse korunur) ---
    mp = path("mahalle_eslestirme", mkdir=True)
    if mp.exists() and not a.rematch:
        print("mahalle_eslestirme.csv korunuyor (yeniden üretmek için --rematch)")
    else:
        cnt = pd.read_csv(path("value_points_csv")).groupby("mahalle").size()
        on = {norm(n): n for n in mah["name"]}; rows = []
        for n, c in cnt.items():
            k = norm(n); b = difflib.get_close_matches(k, list(on), n=1, cutoff=0.0)
            sc = difflib.SequenceMatcher(None, k, b[0]).ratio() if b else 0.0
            rows.append({"ilan_mahalle": n, "ilan_sayisi": int(c), "osm_mahalle": on[b[0]] if b else "", "skor": round(sc, 3)})
        mt = pd.DataFrame(rows)
        mt["kontrol"] = np.where((mt["skor"] < 0.85) | mt["osm_mahalle"].duplicated(keep=False), "ELLE_KONTROL", "ok")
        mt.to_csv(mp, index=False, encoding="utf-8-sig")
        print(f"eşleştirme yazıldı: {(mt['kontrol'] != 'ok').sum()} satır ELLE_KONTROL; ilanı olmayan OSM mahalleleri:",
              sorted(set(mah['name']) - set(mt['osm_mahalle']))[:15])

    # --- yollar ve D-750 ---
    hw = ["motorway", "trunk", "primary", "secondary", "motorway_link", "trunk_link", "primary_link", "secondary_link"]
    r = slim(get(q, {"highway": hw}, "ana yollar"))
    if not r.empty:
        r = r[r.geometry.geom_type.isin(["LineString", "MultiLineString"])]
        put("ana_yol", r)
        d750 = r[r["ref"].fillna("").astype(str).map(lambda s: "D750" in re.sub(r"[^A-Z0-9;]", "", s.upper()).split(";"))]
        print(f"D-750 segment sayısı: {len(d750)}" + ("" if len(d750) else "  <-- UYARI: ref etiketi bulunamadı, elle belirleyin"))
        put("d750", d750)

    # --- sanayi / OSB ---
    ind = slim(get(q, {"landuse": "industrial"}, "sanayi alanları"))
    if not ind.empty:
        ind = ind[ind.geometry.geom_type.isin(["Polygon", "MultiPolygon"])]
        put("sanayi", ind)
        osb = ind[ind["name"].fillna("").astype(str).str.contains(r"OSB|Organize|Saray", case=False, regex=True)]
        if osb.empty:
            print("  UYARI: adında OSB geçen alan yok; en büyük 3 sanayi alanı OSB sayıldı (DOĞRULAYIN)")
            osb = ind.assign(_a=ind.area).nlargest(3, "_a").drop(columns="_a")
        print("  OSB adayları:", osb["name"].tolist())
        put("osb", osb)

    # --- ilçe merkezi ---
    pl = slim(get(q, {"place": ["town", "city"]}, "yerleşim"))
    sel = pl[pl["name"].str.contains("Kahramankazan|Kazan", case=False)] if not pl.empty else pl
    if len(sel):
        cen = sel.geometry.centroid.iloc[0]
    else:
        cen = poly.centroid; print("  UYARI: ilçe merkezi OSM'de bulunamadı, poligon merkezi kullanıldı; elle düzeltin")
    put("ilce_merkezi", gpd.GeoDataFrame({"name": ["Kahramankazan merkez"]}, geometry=[cen], crs=CRS))

    # --- POI'ler ---
    def pts_of(g):
        if g.empty: return g
        g = g.copy(); g["geometry"] = g.geometry.representative_point(); return g

    put("durak", pts_of(slim(get(q, {"highway": "bus_stop", "public_transport": ["platform", "station"],
                                    "railway": ["station", "halt", "tram_stop", "subway_entrance"]}, "durak"))))
    put("okul", pts_of(slim(get(q, {"amenity": "school"}, "okul"))))
    put("hastane", pts_of(slim(get(q, {"amenity": "hospital"}, "hastane"))))
    pk = slim(get(q, {"leisure": ["park", "garden"]}, "park"))
    put("park", pk[pk.geometry.geom_type.isin(["Polygon", "MultiPolygon"])] if not pk.empty else pk)

    path("vectors_manifest").write_text(json.dumps({
        "source": "OpenStreetMap (osmnx / Overpass)", "downloaded": dt.date.today().isoformat(), "crs": f"EPSG:{CRS}",
        "mahalle_admin_levels": best, "layer_counts": counts}, indent=2, ensure_ascii=False), encoding="utf-8")
    print("TAMAM:", counts)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--levels", default="", help="örn. 9,10")
    ap.add_argument("--rematch", action="store_true")
    main(ap.parse_args())