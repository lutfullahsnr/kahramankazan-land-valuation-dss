# Veri Kaynakları

Kahramankazan’daki arazi ilanları, uydu görüntülerinden ve harita verilerinden elde edilen bilgilerle birleştirildi. Modelin eğitiminde kullanılan birim fiyat (TL/m²), ilanda istenen fiyatın arazi yüzölçümüne bölünmesiyle hesaplandı.

| Kaynak | Projede kullanım amacı |
| --- | --- |
| Elle toplanan arazi ilanları | Konum, fiyat, yüzölçümü, imar durumu ve ilan tarihi gibi bilgilerin derlenmesi |
| OpenStreetMap | İlçe ve mahalle sınırlarının belirlenmesi, yollara, sanayi bölgelerine, okullara ve hastanelere uzaklıkların hesaplanması |
| Sentinel-2 Level-2A | Bitki örtüsü (NDVI), yapılaşma (NDBI) ve su yüzeyleri (MNDWI) için göstergelerin hesaplanması |
| USGS SRTM | Yükseklik ve eğim değerlerinin elde edilmesi |
| NOAA VIIRS | Gece ışıklarının parlaklığının ölçülmesi |
| ESA WorldCover 2021 | Arazi örtüsü sınıflarının ve yapılaşmış alan oranının belirlenmesi |

## Uydu görüntüleri

Modelde kullanılan NDVI, NDBI ve MNDWI göstergeleri, Google Earth Engine üzerinde 53 Sentinel-2 Level-2A görüntüsünden hesaplandı. Bu katmanlar 30 metre çözünürlüğe yeniden örneklendi.

Çalışma alanını tanıtmak için kullanılan [doğal renkli uydu görüntüsünün](../reports/figures/sentinel2_rgb_kahramankazan.png) teknik bilgileri aşağıda yer alıyor.

| Özellik | Bilgi |
| --- | --- |
| Çalışma alanı | Ankara / Kahramankazan |
| Uydu | Sentinel-2 Level-2A |
| Veri kaynağı | Google Earth Engine |
| Görüntü tarihi | 12.09.2026 |
| Bant kombinasyonu | B4 – B3 – B2 (doğal renk) |
| Kaynak görüntünün mekânsal çözünürlüğü | 10 metre |
| Koordinat sistemi | EPSG:32636 (WGS 84 / UTM Zone 36N) |
| Kırmızı ilçe sınırının kaynağı | FAO GAUL 2025 |

## Veri paylaşımı

Ham ilanlar, ilan numaraları ve ilan bağlantıları herkese açık depoda paylaşılmamalıdır. İlan numaraları ve bağlantıları yalnızca özel rapor ekinde saklanmalıdır.

Değişkenlerin tanımları ve ölçü birimleri [veri sözlüğünde](../data/processed/data_dictionary.md) yer alır.
