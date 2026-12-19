# Karar Destek için CBS ve Makine Öğrenmesi Tabanlı Arsa Değerleme Sistemi (Ankara / Kahramankazan)

**Ders:** BSM419 Coğrafi Bilgi Sistemleri, Karabük Üniversitesi

**Danışman: Dr. Öğr. Üyesi Sohaib K. M. Abujayyab**

**Canlı sistem:** <https://kahramankazan-land-valuation-dss.streamlit.app/>

**DOI:** [![DOI](https://zenodo.org/badge/github/1486797079.svg)](https://doi.org/10.5281/zenodo.25370508)

| Grup üyesi | Öğrenci numarası |
|---|---|
| Arif ÖZTÜRK | 2210205043 |
| Lütfullah ŞENER | 2210205022 |
| Sıla USTA | 2210205068 |

> **Uyarı:** Sonuçlar yalnızca yol göstericidir; lisanslı bir değerleme uzmanının resmî ekspertizi değildir.

## Proje hakkında

Sistem, Kahramankazan ilçesinde arazi birim değerini (TL/m²) tahmin eder ve istenen bir fiyatın makul olup olmadığını gösterir. Elle toplanmış 300 satılık arsa ve tarla ilanı; uydu görüntüleri, arazi örtüsü, yükseklik ve OpenStreetMap erişilebilirlik verileriyle birleştirilmiştir.

![Kahramankazan, Sentinel-2 doğal renkli görüntü](reports/figures/sentinel2_rgb_kahramankazan.png)

*Sentinel-2 RGB (B4-B3-B2), Google Earth Engine, görüntü tarihi: 12.09.2026*

## Uygulama sayfaları

| Sayfa | İşlev |
|---|---|
| Değer ve Endeks Haritası | Tahmini TL/m² ve fiyat endeksi (ilçe medyanı = 100) |
| Parsel Değerleme ve Fiyat Kontrolü | Seçilen konum için tahmin; istenen fiyatı ucuz, makul veya pahalı olarak etiketleme (±%15) |
| Model Performansı ve SHAP | Model karşılaştırması ve öznitelik etkileri |
| Veri ve Metodoloji | Veri kaynakları ve yöntem özeti |
| İlan Arama ve Filtreleme | Bütçe, alan, imar durumu ve değer sınıfına göre arama |
| What-If Senaryoları | Emsal değişikliği, yeni metro/durak veya park etkisi |
| Veri Yükle ve Yeniden Eğit | CSV/GeoJSON yükleme, doğrulama ve model güncelleme |

Uygulama çalışırken Google Earth Engine veya Google Maps API çağrısı yapılmaz; öznitelikler depodaki katmanlardan hesaplanır. Çevrimiçi altlık harita isteğe bağlıdır ve varsayılan olarak kapalıdır.

## Model sonuçları

Altı model, mahalle bloklarına dayalı iç içe mekânsal çapraz doğrulama ile karşılaştırılmıştır (`v013`):

| Model | R² (TL/m²) | RMSE (TL/m²) | R² (log) |
|---|---:|---:|---:|
| **Ridge (seçilen)** | **0,477** | **4.685** | **0,647** |
| Gradient Boosting | 0,208 | 5.764 | 0,618 |
| LightGBM | 0,193 | 5.819 | 0,646 |
| XGBoost | 0,099 | 6.147 | 0,564 |
| Extra Trees | 0,088 | 6.187 | 0,561 |
| Random Forest | 0,080 | 6.211 | 0,585 |

Seçilen modelin medyan mutlak yüzde hatası %46,9'dur ve performans imar türüne göre değişir ([ayrıntılı tablo](models/v013/by_imar_cv.csv)). Tahminler bu belirsizlikle birlikte yorumlanmalıdır. Birim fiyatlar mekânsal olarak kümelenmektedir (Global Moran's I = 0,738; p = 0,001).

## Kurulum

Python 3.14 gerekir.

```bash
git clone https://github.com/lutfullahsnr/kahramankazan-land-valuation-dss.git
cd kahramankazan-land-valuation-dss
python -m venv .venv
```

Sanal ortamı etkinleştirin (Windows PowerShell: `.\.venv\Scripts\Activate.ps1`, Linux/macOS: `source .venv/bin/activate`), ardından:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app/main.py
```

Ayrıntılar ve sorun giderme: [Kurulum rehberi](docs/KURULUM.md).

## Analizi yeniden üretme

Aşağıdaki adımlar depodaki verilerle, proje ana dizininde çalıştırılır:

```bash
python src/features/03_extract_raster_features.py
python src/features/04_build_feature_matrix.py
python src/features/05_moran_lisa.py
python src/models/train_evaluate.py
python src/models/predict_grid.py
```

Eğitim betiği `models/` altında yeni bir sürüm oluşturur ve onu etkinleştirir. Ham ilanları temizleyen `01_clean_anonymize.py` özel veri gerektirir. OSM ve Google Earth Engine katmanlarını yeniden indirmek için `requirements-prep.txt` kurulmalıdır; indirilmiş katmanlar depoda hazırdır.

Sonuçların özeti [`notebooks/01_sonuc_ozeti.ipynb`](notebooks/01_sonuc_ozeti.ipynb) not defterindedir. Şartname uyum testleri (veri sayısı, birim fiyat formülü, gizlilik, öznitelikler, Moran's I/LISA, modeller, ızgara endeksi, dış API bağımsızlığı) şöyle çalıştırılır:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

## Depo yapısı

| Dizin | İçerik |
|---|---|
| `app/` | Streamlit uygulaması |
| `src/` | Veri hazırlama, öznitelik ve model kodları |
| `data/` | Anonim ilan noktaları, regresyon veri seti, raster/vektör katmanları ve tahmin ızgarası |
| `models/` | Eğitilmiş model sürümleri (etkin sürüm: `current.json`) |
| `reports/` | Moran's I / LISA çıktıları ve şekiller |
| `docs/` | Belgeler |
| `notebooks/` | Sonuç özeti not defteri |
| `tests/` | Şartname uyum testleri |

## Belgeler

- [Metodoloji](docs/METODOLOJI.md)
- [Veri kaynakları](docs/VERI_KAYNAKLARI.md)
- [Veri sözlüğü](data/processed/data_dictionary.md)
- [Kullanım kılavuzu](docs/KULLANIM_KILAVUZU.md)
- [Final raporu taslağı](docs/FINAL_REPORT_DRAFT.md)

## Veri ve gizlilik

Depoda satıcı adı, telefon numarası, ilan numarası veya ilan bağlantısı yayımlanmaz; her ilan anonim bir `point_id` ile temsil edilir. Fiyatlar istenen fiyatlardır, gerçekleşen satış fiyatı değildir.

Yol, tesis ve sınır verileri: © OpenStreetMap katkıcıları, [ODbL](https://www.openstreetmap.org/copyright).

## Lisans

Kaynak kod [MIT Lisansı](LICENSE) ile yayımlanmıştır. Üçüncü taraf veriler bu lisansın kapsamında değildir ve kendi koşullarına tabidir; OpenStreetMap kaynaklı veriler ODbL ile lisanslıdır.
