#!/usr/bin/env python
# src/data/01_clean_anonymize.py
"""
Ham ilan CSV -> temizle -> doğrula -> anonimleştir -> value_points.{csv,geojson,gpkg,shp}

Kullanım:
  python src/data/01_clean_anonymize.py --src data/private/value_points_raw.csv
  python src/data/01_clean_anonymize.py --src data/private/value_points_raw.csv --drop-bad
"""
import argparse
import re
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

PRIVATE = Path("data/private")
PROC = Path("data/processed")
RAW = Path("data/raw_layers")
BOUNDARY = RAW / "vectors" / "osm.gpkg"  # katman: ilce_siniri (yoksa kontrol atlanır)
START = pd.Timestamp("2026-10-03")       # son 2 ay penceresi
CRS_PROJ = 32636

# Kamuya açık dosyalara ASLA girmeyecek sütunlar
FORBIDDEN = {"ilan_no", "url", "not", "koord_ham", "site", "durum", "toplama_tarihi"}

CATS = {
    "bolge": ["Merkez", "Sanayi/OSB", "Aks", "Kırsal"],
    "imar_durumu": ["Konut", "Ticari", "Konut+Ticari", "Sanayi", "Tarla", "Bağ-Bahçe", "Diğer"],
    "tapu_durumu": ["Müstakil", "Hisseli", "Tahsis", "Zilyetlik", "Diğer", "Belirtilmemiş"],
    "kimden": ["Sahibinden", "Emlak Ofisinden", "İnşaat Firmasından", "Bankadan", "Belediyeden", "Diğer"],
    "koordinat_kalitesi": ["A", "B", "C"],
}

REQUIRED = [
    "point_id", "ilan_no", "ilan_tarihi", "mahalle", "bolge", "imar_durumu",
    "m2", "fiyat_tl", "tapu_durumu", "kimden", "lat", "lon", "koordinat_kalitesi"
]

# Şartname: "Yalnızca modelin ihtiyaç duyduğu değişkenleri yayımlayın". bolge, koordinat_yontemi, koordinat_kalitesi ve
# kaks_kaynagi yalnızca özel kopyada (data/private/value_points_private.csv) kalır; model/uygulama bunları kullanmaz.
PUBLIC_COLS = [
    "point_id", "ilan_tarihi", "mahalle", "imar_durumu", "m2", "fiyat_tl",
    "kaks", "gabari", "tapu_durumu", "kimden", "lat", "lon", "x", "y",
    "kaks_eksik", "unit_tl_m2"
]

# Shapefile sütun adları <= 10 karakter
SHP_MAP = {
    "ilan_tarihi": "ilan_trh",
    "imar_durumu": "imar",
    "tapu_durumu": "tapu",
    "koordinat_yontemi": "koord_yon",
    "koordinat_kalitesi": "koord_kal",
    "kaks_kaynagi": "kaks_kay",
    "kaks_eksik": "kaks_eks",
    "unit_tl_m2": "unit_tlm2",
}

PHONE = re.compile(r"(?<!\d)(?:\+?90)?[\s\-]?\(?0?5\d{2}\)?[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}(?!\d)")
_TR = str.maketrans("İIıÖöÜüÇçĞğŞş", "iııoouuccggss") 


def fold(s: str) -> str:
    return re.sub(r"\s+", " ", str(s).strip()).translate(_TR).lower()


def check_gitignore():
    gi = Path(".gitignore")
    if not gi.exists() or "data/private" not in gi.read_text(encoding="utf-8"):
        sys.exit("HATA: .gitignore içinde 'data/private/' yok. Önce ekleyin, sonra devam edin.")


def assert_public_safe(pub: pd.DataFrame):
    bad = FORBIDDEN & {c.lower() for c in pub.columns}
    if bad:
        sys.exit(f"HATA: yasak sütunlar kamuya açık çıktıda: {bad}")
    for c in pub.select_dtypes(include="object").columns:
        s = pub[c].astype(str)
        if s.str.contains(r"https?://|www\.|@", regex=True).any() or s.str.contains(PHONE).any():
            sys.exit(f"HATA: '{c}' sütununda URL/e-posta/telefon benzeri metin var.")


def main(src: str, drop_bad: bool):
    check_gitignore()
    PRIVATE.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)

    try:
        df = pd.read_csv(src, encoding="utf-8-sig", dtype=str)
    except UnicodeDecodeError:
        df = pd.read_csv(src, encoding="cp1254", sep=None, engine="python", dtype=str)

    # --- Metin normalizasyonu ---
    for c in df.columns:
        df[c] = df[c].str.strip().replace({"": np.nan})
    if "durum" in df.columns:
        df = df[df["durum"].fillna("").map(fold) == "kabul"]
    df = df.reset_index(drop=True)

    # --- Kategori standardizasyonu ---
    reasons = {i: [] for i in df.index}
    for col, allowed in CATS.items():
        lookup = {fold(a): a for a in allowed}
        mapped = df[col].map(lambda v: lookup.get(fold(v)) if pd.notna(v) else np.nan)
        for i in df.index[mapped.isna()]:
            reasons[i].append(f"{col}: geçersiz değer '{df.at[i, col]}'")
        df[col] = mapped

    # --- Sayısal ve tarih ---
    for c in ["m2", "fiyat_tl", "kaks", "gabari", "lat", "lon", "unit_tl_m2"]:
        if c in df.columns:
            cleaned = df[c].astype(str).str.replace(r"[₺?\s,]", "", regex=True).replace({"nan": np.nan, "None": np.nan, "": np.nan})
            num = pd.to_numeric(cleaned, errors="coerce")
            bad = cleaned.notna() & num.isna()
            for i in df.index[bad]:
                reasons[i].append(f"{c}: sayıya çevrilemedi '{df.at[i, c]}'")
            df[c] = num

    for c in ["kaks", "gabari"]:
        if c not in df.columns:
            df[c] = np.nan
    for c in ["koordinat_yontemi", "kaks_kaynagi", "unit_tl_m2"]:
        if c not in df.columns:
            df[c] = np.nan

    df["ilan_tarihi"] = pd.to_datetime(df["ilan_tarihi"], format="mixed", dayfirst=True, errors="coerce")

    # --- Sert kontroller ---
    def flag(mask, text):
        for i in df.index[mask.fillna(True)]:
            reasons[i].append(text)

    for req_col in REQUIRED:
        flag(df[req_col].isna(), f"zorunlu alan boş ({req_col})")
    flag(~(df["m2"] > 0), "m2 <= 0")
    flag(~(df["fiyat_tl"] > 0), "fiyat <= 0")
    flag(df["ilan_tarihi"] < START, f"ilan tarihi {START.date()} öncesi")
    flag(df["ilan_tarihi"] > pd.Timestamp.today().normalize(), "ilan tarihi gelecekte")
    flag(~df["lat"].between(35, 43) | ~df["lon"].between(25, 45), "koordinat Türkiye dışında")
    flag(df["kaks"].notna() & ~df["kaks"].between(0, 5), "kaks 0-5 dışında")
    flag(df.duplicated("point_id", keep=False), "point_id tekrar")
    flag(df.duplicated("ilan_no", keep=False), "ilan_no tekrar")

    # --- Projeksiyon ve ilçe sınırı ---
    ok_xy = df["lat"].notna() & df["lon"].notna()
    g = gpd.GeoDataFrame(
        df[ok_xy],
        geometry=gpd.points_from_xy(df.loc[ok_xy, "lon"], df.loc[ok_xy, "lat"]),
        crs=4326,
    ).to_crs(CRS_PROJ)

    df.loc[ok_xy, "x"] = g.geometry.x.round(2)
    df.loc[ok_xy, "y"] = g.geometry.y.round(2)

    if BOUNDARY.exists():
        ilce = gpd.read_file(BOUNDARY, layer="ilce_siniri").to_crs(CRS_PROJ).geometry.union_all().buffer(250)
        outside = pd.Series(False, index=df.index)
        outside[g.index] = ~g.within(ilce)
        flag(outside, "nokta ilçe sınırının dışında (>250 m)")
    else:
        print("UYARI: ilçe sınırı dosyası yok, sınır kontrolü atlandı.")

    # --- Hedef değişken ---
    recomputed = df["fiyat_tl"] / df["m2"]
    given = df["unit_tl_m2"]
    mism = given.notna() & ((given - recomputed).abs() / recomputed > 1e-3)
    print(f"unit_tl_m2 tablodakiyle uyuşmayan satır: {int(mism.sum())} (yeniden hesaplanan değer kullanılır)")
    df["unit_tl_m2"] = recomputed

    # --- KAKS/gabari kuralları ---
    flat = df["imar_durumu"].isin(["Tarla", "Bağ-Bahçe"])
    df.loc[flat & df["kaks"].isna(), "kaks"] = 0.0
    df.loc[flat & df["gabari"].isna(), "gabari"] = 0.0
    df["kaks_eksik"] = df["kaks"].isna().astype(int)  # kalan eksikler eğitimde Pipeline içinde doldurulur

    # --- Sert hata raporu ---
    bad_rows = {i: r for i, r in reasons.items() if r}
    if bad_rows:
        rep = pd.DataFrame({
            "satir": list(bad_rows),
            "point_id": df.loc[list(bad_rows), "point_id"].values,
            "sorun": ["; ".join(r) for r in bad_rows.values()],
        })
        rep.to_csv(PRIVATE / "clean_problems.csv", index=False, encoding="utf-8-sig")
        print(f"{len(bad_rows)} satırda sert hata var -> data/private/clean_problems.csv")
        if not drop_bad:
            sys.exit("Düzeltin veya --drop-bad ile hatalı satırları atarak devam edin.")
        df = df.drop(index=list(bad_rows)).reset_index(drop=True)

    # --- Yumuşak uyarılar (silmez, sadece raporlar) ---
    df["log_u"] = np.log(df["unit_tl_m2"])
    for name, grp in df.groupby("imar_durumu"):
        if len(grp) >= 8:
            q1, q3 = grp["log_u"].quantile([0.25, 0.75])
            iqr = q3 - q1
            n_out = int(((grp["log_u"] < q1 - 1.5 * iqr) | (grp["log_u"] > q3 + 1.5 * iqr)).sum())
            if n_out:
                print(f"UYARI: {name} grubunda {n_out} olası uç değer (elle inceleyin)")

    print("Koordinat kalitesi oranları:\n", df["koordinat_kalitesi"].value_counts(normalize=True).round(2).to_string())

    # --- ÖZEL tam kopya (rapor eki için; git'e girmez) ---
    df.drop(columns=["log_u"]).to_csv(PRIVATE / "value_points_private.csv", index=False, encoding="utf-8-sig")

    # --- KAMUYA AÇIK anonim sürüm ---
    df["ilan_tarihi"] = df["ilan_tarihi"].dt.strftime("%Y-%m-%d")
    pub = df[PUBLIC_COLS].sort_values("point_id").reset_index(drop=True)
    assert_public_safe(pub)

    pub.to_csv(PROC / "value_points.csv", index=False, encoding="utf-8")
    gdf = gpd.GeoDataFrame(pub, geometry=gpd.points_from_xy(pub["x"], pub["y"]), crs=CRS_PROJ)
    gdf.to_file(PROC / "value_points.gpkg", layer="value_points", driver="GPKG")
    gdf.to_crs(4326).to_file(PROC / "value_points.geojson", driver="GeoJSON")
    gdf.rename(columns=SHP_MAP).to_file(PROC / "value_points.shp", driver="ESRI Shapefile", encoding="utf-8")

    print(f"\nTAMAM: {len(pub)} nokta yazıldı -> {PROC}/value_points.[csv|gpkg|geojson|shp]")
    print("Özel kopya: data/private/value_points_private.csv (GitHub'a ASLA eklemeyin)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--drop-bad", action="store_true")
    a = ap.parse_args()
    main(a.src, a.drop_bad)