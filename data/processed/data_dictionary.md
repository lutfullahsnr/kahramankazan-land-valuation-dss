# Veri Sözlüğü

| Sütun | Birim/Tip | Kaynak | Çözünürlük | Tarih |
|---|---|---|---|---|
| point_id | metin | Proje (anonim kimlik; İlan No/URL yalnızca özel rapor ekinde) | - | ilan tarihleri 2026-11-05 .. 2026-12-17 |
| ilan_tarihi | tarih (YYYY-AA-GG); yalnızca value_points | İlan | - | ilan tarihleri 2026-11-05 .. 2026-12-17 |
| mahalle | Mahalle adı (kategorik); model özniteliği ve mekânsal CV blok birimi | İlan | nokta (ilan konumu) | ilan tarihleri 2026-11-05 .. 2026-12-17 |
| m2 | Parsel alanı (m²); yalnızca value_points (modelde m2_log) | İlan | nokta (ilan konumu) | ilan tarihleri 2026-11-05 .. 2026-12-17 |
| fiyat_tl | İstenen toplam fiyat (TL); yalnızca value_points | İlan | nokta (ilan konumu) | ilan tarihleri 2026-11-05 .. 2026-12-17 |
| latitude, longitude (value_points: lat, lon) | derece (EPSG:4326) | İlan konumu (elle) | nokta (parsel merkezi, elle) | ilan tarihleri 2026-11-05 .. 2026-12-17 |
| x, y | m (EPSG:32636) | latitude/longitude'dan türetildi | nokta | - |
| unit_tl_m2 | TL/m² (hedef) | fiyat_tl / m2 | nokta (ilan konumu) | ilan tarihleri 2026-11-05 .. 2026-12-17 |
| ndvi_250 | NDVI, r m buffer ortalaması | Sentinel-2 SR, GEE, 10 m->30 m | 10 m (yerel raster: 30 m) | 2026-06-04..2026-10-22 (53 sahne, bulut<%30, SCL maskeli median) |
| ndvi_1000 | NDVI, r m buffer ortalaması | Sentinel-2 SR, GEE, 10 m->30 m | 10 m (yerel raster: 30 m) | 2026-06-04..2026-10-22 (53 sahne, bulut<%30, SCL maskeli median) |
| ndbi_250 | NDBI, r m buffer ortalaması | Sentinel-2 SR, GEE, 20 m->30 m | 20 m (yerel raster: 30 m) | 2026-06-04..2026-10-22 (53 sahne, bulut<%30, SCL maskeli median) |
| ndbi_500 | NDBI, r m buffer ortalaması | Sentinel-2 SR, GEE, 20 m->30 m | 20 m (yerel raster: 30 m) | 2026-06-04..2026-10-22 (53 sahne, bulut<%30, SCL maskeli median) |
| ndbi_1000 | NDBI, r m buffer ortalaması | Sentinel-2 SR, GEE, 20 m->30 m | 20 m (yerel raster: 30 m) | 2026-06-04..2026-10-22 (53 sahne, bulut<%30, SCL maskeli median) |
| mndwi_250 | MNDWI, r m buffer ortalaması | Sentinel-2 SR, GEE, 20 m->30 m | 20 m (yerel raster: 30 m) | 2026-06-04..2026-10-22 (53 sahne, bulut<%30, SCL maskeli median) |
| mndwi_500 | MNDWI, r m buffer ortalaması | Sentinel-2 SR, GEE, 20 m->30 m | 20 m (yerel raster: 30 m) | 2026-06-04..2026-10-22 (53 sahne, bulut<%30, SCL maskeli median) |
| mndwi_1000 | MNDWI, r m buffer ortalaması | Sentinel-2 SR, GEE, 20 m->30 m | 20 m (yerel raster: 30 m) | 2026-06-04..2026-10-22 (53 sahne, bulut<%30, SCL maskeli median) |
| viirs_ntl_250 | Gece ışığı avg_rad, r m buffer | VIIRS DNB aylık, GEE, ~463 m | 463 m (yerel raster: 30 m) | son 12 mevcut ay ortalaması |
| slope_250 | Eğim (derece), r m buffer | SRTM 30 m, GEE | 30 m | 2000 |
| slope_500 | Eğim (derece), r m buffer | SRTM 30 m, GEE | 30 m | 2000 |
| slope_1000 | Eğim (derece), r m buffer | SRTM 30 m, GEE | 30 m | 2000 |
| builtup_250 | Yapılaşmış alan oranı (0-1), r m buffer | ESA WorldCover 2021 | 10 m (yerel raster: 30 m) | 2021 |
| builtup_500 | Yapılaşmış alan oranı (0-1), r m buffer | ESA WorldCover 2021 | 10 m (yerel raster: 30 m) | 2021 |
| builtup_1000 | Yapılaşmış alan oranı (0-1), r m buffer | ESA WorldCover 2021 | 10 m (yerel raster: 30 m) | 2021 |
| elev_pt | Yükseklik (m), nokta | SRTM 30 m | 30 m | 2000 |
| lc_crop_500 | 500 m buffer içinde arazi örtüsü payı (0-1) | ESA WorldCover 2021 | 10 m (yerel raster: 30 m) | 2021 |
| lc_bare_500 | 500 m buffer içinde arazi örtüsü payı (0-1) | ESA WorldCover 2021 | 10 m (yerel raster: 30 m) | 2021 |
| lc_green_500 | 500 m buffer içinde arazi örtüsü payı (0-1) | ESA WorldCover 2021 | 10 m (yerel raster: 30 m) | 2021 |
| dist_ilce_merkezi | En yakın nesneye mesafe (m, EPSG:32636) | OSM | vektör (OSM nokta/çizgi/poligon) | OSM indirme 2026-12-07 |
| dist_d750 | En yakın nesneye mesafe (m, EPSG:32636) | OSM | vektör (OSM nokta/çizgi/poligon) | OSM indirme 2026-12-07 |
| dist_osb | En yakın nesneye mesafe (m, EPSG:32636) | OSM | vektör (OSM nokta/çizgi/poligon) | OSM indirme 2026-12-07 |
| dist_ana_yol | En yakın nesneye mesafe (m, EPSG:32636) | OSM | vektör (OSM nokta/çizgi/poligon) | OSM indirme 2026-12-07 |
| dist_durak | En yakın nesneye mesafe (m, EPSG:32636) | OSM | vektör (OSM nokta/çizgi/poligon) | OSM indirme 2026-12-07 |
| dist_okul | En yakın nesneye mesafe (m, EPSG:32636) | OSM | vektör (OSM nokta/çizgi/poligon) | OSM indirme 2026-12-07 |
| dist_park | En yakın nesneye mesafe (m, EPSG:32636) | OSM | vektör (OSM nokta/çizgi/poligon) | OSM indirme 2026-12-07 |
| n_okul_1000 | 1000 m içindeki nesne sayısı | OSM | vektör (OSM nokta/çizgi/poligon) | OSM indirme 2026-12-07 |
| n_park_1000 | 1000 m içindeki nesne sayısı | OSM | vektör (OSM nokta/çizgi/poligon) | OSM indirme 2026-12-07 |
| m2_log | ln(m²) | İlan | nokta (ilan konumu) | ilan tarihleri 2026-11-05 .. 2026-12-17 |
| kaks | Emsal/KAKS (tarla, bağ-bahçe: 0) | İlan | nokta (ilan konumu) | ilan tarihleri 2026-11-05 .. 2026-12-17 |
| gabari | Gabari (m) | İlan | nokta (ilan konumu) | ilan tarihleri 2026-11-05 .. 2026-12-17 |
| kaks_eksik | KAKS bilgisi yok bayrağı (0/1) | İlan | nokta (ilan konumu) | ilan tarihleri 2026-11-05 .. 2026-12-17 |
| imar_durumu | İmar durumu (kategorik) | İlan | nokta (ilan konumu) | ilan tarihleri 2026-11-05 .. 2026-12-17 |
| tapu_durumu | Tapu durumu (kategorik) | İlan | nokta (ilan konumu) | ilan tarihleri 2026-11-05 .. 2026-12-17 |
| kimden | İlan sahibi türü (kategorik) | İlan | nokta (ilan konumu) | ilan tarihleri 2026-11-05 .. 2026-12-17 |

Çözünürlük: raster öznitelikleri için kaynak verinin özgün çözünürlüğü ve depodaki yerel rasterın çözünürlüğü (`rasters_manifest.json`); OSM öznitelikleri vektör geometrilerden hesaplanır.

Elenen öznitelikler (6): `n_durak_1000` (sabit), `ndvi_500` (|r|>0.97 (ndvi_250)), `viirs_ntl_500` (|r|>0.97 (viirs_ntl_250)), `viirs_ntl_1000` (|r|>0.97 (viirs_ntl_250)), `elev_mean_1000` (|r|>0.97 (elev_pt)), `dist_hastane` (|r|>0.97 (dist_ilce_merkezi))

## value_points.shp sütun adları

Shapefile biçimi sütun adlarını 10 karakterle sınırladığı için `value_points.shp` içinde şu kısaltmalar kullanılır (`value_points.gpkg` tam adları kullanır):

| Tam ad | Shapefile adı |
|---|---|
| ilan_tarihi | ilan_trh |
| imar_durumu | imar |
| tapu_durumu | tapu |
| unit_tl_m2 | unit_tlm2 |
| ndvi_1000 | ndvi_1k |
| ndbi_1000 | ndbi_1k |
| mndwi_1000 | mndwi_1k |
| viirs_ntl_250 | ntl_250 |
| slope_1000 | slope_1k |
| builtup_250 | bu_250 |
| builtup_500 | bu_500 |
| builtup_1000 | bu_1k |
| lc_crop_500 | lccrop_500 |
| lc_bare_500 | lcbare_500 |
| lc_green_500 | lcgrn_500 |
| dist_ilce_merkezi | d_merkez |
| dist_d750 | d_d750 |
| dist_osb | d_osb |
| dist_ana_yol | d_ana_yol |
| dist_durak | d_durak |
| dist_okul | d_okul |
| dist_park | d_park |
| n_okul_1000 | n_okul_1k |
| n_park_1000 | n_park_1k |
| kaks_eksik | kaks_eks |

Çalışma alanı görseli: `reports/figures/sentinel2_rgb_kahramankazan.png` — Sentinel-2 True Color (B4-B3-B2) RGB, Google Earth Engine; görüntü tarihi **2026-09-12**. Yalnızca görselleştirme içindir, model özniteliği değildir.