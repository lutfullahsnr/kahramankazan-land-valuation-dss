
# Proje Metodolojisi

Bu doküman, Kahramankazan Arsa Değerleme ve Karar Destek Sistemi kapsamında kullanılan veri hazırlama, mekânsal analiz, makine öğrenmesi ve değerleme yöntemlerini açıklamaktadır.

## 1. Çalışma Alanı ve Veri Toplama

Çalışma alanı Ankara ilinin Kahramankazan ilçesidir.

Arsa ve tarla ilanlarından elde edilen fiyat, yüz ölçümü, imar durumu, tapu durumu ve koordinat bilgileri, coğrafi veri kaynaklarından elde edilen çevresel ve mekânsal değişkenlerle birleştirilmektedir.

## 2. Veri Ön İşleme

Model eğitiminden önce aşağıdaki işlemler gerçekleştirilmektedir:

- Eksik ve geçersiz kayıtların kontrol edilmesi
- Sayısal veri türlerinin düzenlenmesi
- Kategorik değişkenlerin standartlaştırılması
- Koordinat bilgilerinin doğrulanması
- Metrekare başına birim fiyatın hesaplanması
- Uç değerlerin değerlendirilmesi
- İlan bilgilerinin anonimleştirilmesi
- Eksik özniteliklerin belirlenmesi

Birim fiyat aşağıdaki formülle hesaplanmaktadır:

Birim Fiyat (TL/m²) = Toplam İlan Fiyatı / Parsel Alanı

İlgili kaynak kod:

`src/data/01_clean_anonymize.py`

## 3. Coğrafi Veri Hazırlama

Coğrafi veriler OpenStreetMap ve Google Earth Engine platformlarından elde edilmektedir.

Vektör ve raster veri katmanları, parsellerin konumsal ve çevresel özelliklerinin hesaplanmasında kullanılmaktadır.

Çalışma alanının görsel olarak incelenmesi amacıyla 12 Eylül 2026 tarihli Sentinel-2 Level-2A uydu görüntüsü hazırlanmıştır.

Görüntü özellikleri:

- Bant kombinasyonu: B4, B3, B2
- Kaynak veri çözünürlüğü: 10 metre
- Koordinat sistemi: EPSG:32636
- İlçe sınırı: FAO GAUL 2025

İlgili kaynak kodlar:

- `src/features/01_fetch_osm_vectors.py`
- `src/features/02_download_gee_rasters.py`

## 4. Öznitelik Mühendisliği

Modelde kullanılan öznitelikler üç temel gruba ayrılmaktadır.

### 4.1. Parsel Öznitelikleri

- Parsel alanı
- İmar durumu
- KAKS
- Gabari
- Tapu durumu
- Mahalle
- Bölge
- İlan sahibi kategorisi

### 4.2. Uzaktan Algılama ve Topografya

| Öznitelik | Açıklama |
|---|---|
| NDVI | Bitki örtüsü indeksi |
| NDBI | Yapılaşma indeksi |
| MNDWI | Su yüzeyi indeksi |
| VIIRS | Gece ışıkları yoğunluğu |
| DEM | Sayısal yükseklik modeli |
| Slope | Arazi eğimi |
| Land Cover | Arazi örtüsü |
| Built-up | Yapılaşmış alan bilgisi |

Çevresel özelliklerin değerlendirilmesinde 250, 500 ve 1000 metrelik tampon bölgeler kullanılmaktadır.

### 4.3. Mekânsal Erişilebilirlik

Parsellerin aşağıdaki konumlara olan Öklid mesafeleri hesaplanmaktadır:

- D750 kara yolu
- Ana yollar
- Organize sanayi bölgeleri
- İlçe merkezi
- Okullar
- Hastaneler
- Toplu taşıma durakları
- Parklar

Ayrıca 1000 metrelik çevredeki yol uzunluğu ve ilgi noktası yoğunluğu gibi değişkenler kullanılmaktadır.

İlgili kaynak kodlar:

- `src/features/03_extract_raster_features.py`
- `src/features/04_build_feature_matrix.py`
- `src/features/featlib.py`
- `src/features/rasterlib.py`
- `src/features/vectorlib.py`

## 5. Mekânsal Otokorelasyon Analizi

Parsel fiyatlarının mekânsal dağılımını incelemek amacıyla Global Moran's I ve LISA analizleri uygulanmaktadır.

Analizlerde sekiz en yakın komşuya dayalı mekânsal ağırlık matrisi ve 999 permütasyon kullanılmaktadır.

LISA analizi sonucunda parseller aşağıdaki kategorilerde değerlendirilmektedir:

| Kategori | Açıklama |
|---|---|
| HH | Yüksek değerli mekânsal küme |
| LL | Düşük değerli mekânsal küme |
| HL | Düşük değerler arasında yüksek değer |
| LH | Yüksek değerler arasında düşük değer |
| Anlamsız | İstatistiksel olarak anlamlı olmayan ilişki |

İlgili kaynak kod:

`src/features/05_moran_lisa.py`

## 6. Makine Öğrenmesi

Arsa birim fiyatlarının tahmin edilmesi amacıyla farklı regresyon algoritmaları değerlendirilmektedir.

Model adayları:

- Ridge Regression
- Random Forest
- Gradient Boosting
- Histogram Gradient Boosting
- XGBoost
- LightGBM

Model eğitiminde hedef değişken olarak metrekare başına birim fiyatın doğal logaritması kullanılmaktadır.

Sayısal değişkenlerde eksik değerlerin tamamlanması, gerektiğinde standartlaştırma ve kategorik değişkenlerde One-Hot Encoding işlemleri model eğitim hattı içerisinde gerçekleştirilmektedir.

## 7. Model Doğrulama ve Değerlendirme

Mekânsal veri sızıntısı riskini azaltmak amacıyla mahalle temelli mekânsal gruplar ve GroupKFold çapraz doğrulama yöntemi kullanılmaktadır.

Standart eğitim sürecinde iç içe çapraz doğrulama ve RandomizedSearchCV ile hiperparametre optimizasyonu uygulanmaktadır.

Model performansının değerlendirilmesinde aşağıdaki metriklerden yararlanılmaktadır:

| Metrik | Açıklama |
|---|---|
| R² | Belirlilik katsayısı |
| RMSE | Ortalama karesel hatanın karekökü |
| MAE | Ortalama mutlak hata |
| MdAPE | Medyan mutlak yüzde hata |

Modeller, çapraz doğrulama sonucunda elde edilen performans değerlerine göre karşılaştırılmaktadır.

Model sonuçları ve performans metrikleri ilgili model sürümünün çıktı dosyalarında saklanmaktadır.

## 8. Model Açıklanabilirliği

Model tahminlerinde kullanılan özniteliklerin etkisini incelemek amacıyla SHAP yönteminden yararlanılmaktadır.

SHAP analizi, özniteliklerin model tahminlerine olan katkılarının değerlendirilmesini sağlamaktadır.

Modelin türüne ve eğitim moduna bağlı olarak açıklanabilirlik yöntemi farklılık gösterebilmektedir.

Ayrıca tahmin belirsizliğini göstermek amacıyla yüzde 80 ve yüzde 90 düzeylerinde konformal tahmin aralıkları hesaplanmaktadır.

İlgili kaynak kod:

`src/models/train_evaluate.py`

## 9. Mekânsal Değerleme Haritası

Eğitilen model kullanılarak çalışma alanı üzerinde düzenli bir mekânsal grid oluşturulmaktadır.

Varsayılan grid hücre boyutu 250 metredir.

Grid tahminlerinde en sık karşılaşılan imar türü ve ilgili türün medyan parsel özellikleri kullanılarak standart bir değerleme senaryosu oluşturulmaktadır.

Her hücre için tahmini birim fiyat ve göreli fiyat endeksi hesaplanmaktadır.

Fiyat Endeksi = 100 × Tahmini Birim Fiyat / Medyan Tahmini Birim Fiyat

100 üzerindeki değerler referans medyanın üzerindeki, 100 altındaki değerler ise referans medyanın altındaki tahmini fiyatları göstermektedir.

İlgili kaynak kod:

`src/models/predict_grid.py`

## 10. Karar Destek Sistemi

Model çıktıları Streamlit tabanlı web uygulaması üzerinden kullanıcıya sunulmaktadır.

Uygulama; mekânsal değerleme haritaları, parsel fiyat tahminleri, model performansı, ilan filtreleme ve senaryo analizi gibi işlevleri içermektedir.

## 11. Metodolojik Sınırlılıklar

- İlan fiyatları gerçekleşmiş satış fiyatlarından farklı olabilir.
- Eksik ilan özellikleri model performansını etkileyebilir.
- Coğrafi veri kaynaklarının kapsamı ve güncelliği değişebilir.
- Model sonuçları eğitim veri setinin özelliklerine bağlıdır.
- Grid tahminleri standart parsel senaryosunu temsil etmektedir.
- SHAP sonuçları nedensellik ilişkisi göstermez.
- Sistem resmi ekspertiz veya taşınmaz değerleme raporu yerine geçmez.
