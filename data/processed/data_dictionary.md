# Veri Sözlüğü

| Sütun | Birim/Tip | Kaynak |
|---|---|---|
| point_id | metin | Proje (anonim kimlik) |
| lat, lon | derece (EPSG:4326) | İlan konumu (elle) |
| x, y | m (EPSG:32636) | lat/lon'dan türetildi |
| unit_tl_m2 | TL/m² (hedef) | fiyat_tl / m2 |
| ndvi_250 | NDVI, r m buffer ortalaması | Sentinel-2 SR, GEE, 10 m->30 m |
| ndvi_1000 | NDVI, r m buffer ortalaması | Sentinel-2 SR, GEE, 10 m->30 m |
| ndbi_250 | NDBI, r m buffer ortalaması | Sentinel-2 SR, GEE, 20 m->30 m |
| ndbi_500 | NDBI, r m buffer ortalaması | Sentinel-2 SR, GEE, 20 m->30 m |
| ndbi_1000 | NDBI, r m buffer ortalaması | Sentinel-2 SR, GEE, 20 m->30 m |
| mndwi_250 | MNDWI, r m buffer ortalaması | Sentinel-2 SR, GEE, 20 m->30 m |
| mndwi_500 | MNDWI, r m buffer ortalaması | Sentinel-2 SR, GEE, 20 m->30 m |
| mndwi_1000 | MNDWI, r m buffer ortalaması | Sentinel-2 SR, GEE, 20 m->30 m |
| viirs_ntl_250 | Gece ışığı avg_rad, r m buffer | VIIRS DNB aylık, GEE, ~463 m |
| slope_250 | Eğim (derece), r m buffer | SRTM 30 m, GEE |
| slope_500 | Eğim (derece), r m buffer | SRTM 30 m, GEE |
| slope_1000 | Eğim (derece), r m buffer | SRTM 30 m, GEE |
| builtup_250 | Yapılaşmış alan oranı (0-1), r m buffer | ESA WorldCover 2021 |
| builtup_500 | Yapılaşmış alan oranı (0-1), r m buffer | ESA WorldCover 2021 |
| builtup_1000 | Yapılaşmış alan oranı (0-1), r m buffer | ESA WorldCover 2021 |
| elev_pt | Yükseklik (m), nokta | SRTM 30 m |
| lc_crop_500 | 500 m buffer içinde arazi örtüsü payı (0-1) | ESA WorldCover 2021 |
| lc_bare_500 | 500 m buffer içinde arazi örtüsü payı (0-1) | ESA WorldCover 2021 |
| lc_green_500 | 500 m buffer içinde arazi örtüsü payı (0-1) | ESA WorldCover 2021 |
| dist_ilce_merkezi | En yakın nesneye mesafe (m, EPSG:32636) | OSM |
| dist_d750 | En yakın nesneye mesafe (m, EPSG:32636) | OSM |
| dist_osb | En yakın nesneye mesafe (m, EPSG:32636) | OSM |
| dist_ana_yol | En yakın nesneye mesafe (m, EPSG:32636) | OSM |
| dist_durak | En yakın nesneye mesafe (m, EPSG:32636) | OSM |
| dist_okul | En yakın nesneye mesafe (m, EPSG:32636) | OSM |
| dist_park | En yakın nesneye mesafe (m, EPSG:32636) | OSM |
| n_okul_1000 | 1000 m içindeki nesne sayısı | OSM |
| n_park_1000 | 1000 m içindeki nesne sayısı | OSM |
| m2_log | ln(m²) | İlan |
| kaks | Emsal/KAKS (tarla, bağ-bahçe: 0) | İlan |
| gabari | Gabari (m) | İlan |
| kaks_eksik | KAKS bilgisi yok bayrağı (0/1) | İlan |
| imar_durumu | İmar durumu (kategorik) | İlan |
| tapu_durumu | Tapu durumu (kategorik) | İlan |
| kimden | İlan sahibi türü (kategorik) | İlan |

Elenen öznitelikler (6): `n_durak_1000` (sabit), `ndvi_500` (|r|>0.97 (ndvi_250)), `viirs_ntl_500` (|r|>0.97 (viirs_ntl_250)), `viirs_ntl_1000` (|r|>0.97 (viirs_ntl_250)), `elev_mean_1000` (|r|>0.97 (elev_pt)), `dist_hastane` (|r|>0.97 (dist_ilce_merkezi))