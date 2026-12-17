# Proje Metodolojisi

Bu doküman, Kahramankazan Arsa Değerleme ve Karar Destek Sistemi
kapsamında kullanılan veri hazırlama, mekânsal analiz, makine öğrenmesi
ve değerleme yöntemlerini açıklamaktadır.

## 1. Çalışma Alanı ve Veri Toplama

Çalışma alanı Ankara ilinin Kahramankazan ilçesidir.

Proje kapsamında 44 mahalleden toplam 300 arsa ve tarla ilanı
kullanılmıştır. İlanlara ait fiyat, yüzölçümü, imar durumu, tapu durumu
ve koordinat bilgileri çevresel ve mekânsal değişkenlerle birleştirilmiştir.

Her ilan, anonim bir `point_id` değeri ile temsil edilmektedir.

## 2. Veri Ön İşleme

Model eğitimi öncesinde aşağıdaki işlemler gerçekleştirilmiştir.

- Eksik ve geçersiz kayıtların kontrol edilmesi
- Sayısal veri türlerinin düzenlenmesi
- Kategorik değişkenlerin standartlaştırılması
- Koordinat bilgilerinin doğrulanması
- Tekrarlanan kayıtların kontrol edilmesi
- Uç değerlerin değerlendirilmesi
- İlan bilgilerinin anonimleştirilmesi
- Metrekare başına birim fiyatın hesaplanması

Modelin hedef değişkeni olan birim fiyat aşağıdaki formülle hesaplanmaktadır.

**Birim Fiyat (TL/m²) = Toplam İlan Fiyatı (TL) / Parsel Alanı (m²)**

İlgili kaynak kod [01_clean_anonymize.py](../src/data/01_clean_anonymize.py)
dosyasında bulunmaktadır.

## 3. Coğrafi Veri Hazırlama

Coğrafi veriler OpenStreetMap ve Google Earth Engine kullanılarak
elde edilmiştir.

Mekânsal hesaplamalarda EPSG:32636 (WGS 84 / UTM Zone 36N)
koordinat sistemi kullanılmaktadır.

Raster katmanları 30 metre çözünürlüğe getirilmiş, vektör katmanları
ise mesafe ve çevresel erişilebilirlik hesaplamalarında kullanılmıştır.

Kullanılan veri katmanları [Veri Kaynakları](VERI_KAYNAKLARI.md)
dosyasında, değişkenlerin tanımları ve ölçü birimleri ise
[Veri Sözlüğü](../data/processed/data_dictionary.md) dosyasında açıklanmıştır.

## 4. Öznitelik Mühendisliği

Modelde kullanılan öznitelikler üç temel gruba ayrılmaktadır.

### 4.1. Parsel ve Konum Öznitelikleri

- Parsel alanının doğal logaritması
- İmar durumu
- KAKS (Emsal)
- KAKS bilgisinin eksiklik durumu
- Gabari
- Tapu durumu
- Mahalle
- İlan sahibi kategorisi
- Coğrafi ve projeksiyonlu koordinatlar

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
| Built-up | Yapılaşmış alan oranı |

Çevresel özelliklerin hesaplanmasında değişken türüne göre 250,
500 ve 1000 metre yarıçaplı tampon bölgeler kullanılmaktadır.

### 4.3. Mekânsal Erişilebilirlik

Parsellerin aşağıdaki konumlara olan Öklid mesafeleri hesaplanmaktadır.

- D750 kara yolu
- Ana yollar
- Organize sanayi bölgeleri
- İlçe merkezi
- Okullar
- Hastaneler
- Toplu taşıma durakları
- Parklar

Ayrıca 1000 metre yarıçap içerisindeki okul ve park sayıları
hesaplanmaktadır.

### 4.4. Öznitelik Seçimi

Öznitelik seçiminde eksik değer oranı, değişkenlerin sabit olması
ve değişkenler arasındaki korelasyon dikkate alınmaktadır.

- Eksik değer oranı %20'nin üzerinde olan değişkenler elenmektedir.
- Sabit değer içeren değişkenler çıkarılmaktadır.
- Mutlak korelasyonu 0,97'nin üzerinde olan değişkenlerden biri elenmektedir.

Bu işlemler sonucunda v013 model sürümünde kategorik kodlama
öncesinde toplam 40 öznitelik kullanılmıştır.

İlgili kaynak kodlar:

- [03_extract_raster_features.py](../src/features/03_extract_raster_features.py)
- [04_build_feature_matrix.py](../src/features/04_build_feature_matrix.py)
- [featlib.py](../src/features/featlib.py)
- [rasterlib.py](../src/features/rasterlib.py)
- [vectorlib.py](../src/features/vectorlib.py)

## 5. Mekânsal Otokorelasyon Analizi

Arazi fiyatlarının mekânsal dağılımını incelemek amacıyla Global
Moran's I ve LISA analizleri uygulanmıştır.

Analizlerde en yakın 8 komşuya dayalı mekânsal ağırlık matrisi
ve 999 permütasyon kullanılmıştır.

Birim fiyatlar için Global Moran's I değeri 0,738 ve p değeri
0,001 olarak hesaplanmıştır. Bu sonuç, benzer fiyat değerlerinin
mekânsal olarak kümelenme eğilimi gösterdiğini ortaya koymaktadır.

LISA analizinde kullanılan sınıflar aşağıda verilmiştir.

| Kategori | Açıklama |
|---|---|
| HH | Yüksek değerli mekânsal küme |
| LL | Düşük değerli mekânsal küme |
| HL | Düşük değerler arasında yüksek değer |
| LH | Yüksek değerler arasında düşük değer |
| Anlamsız | İstatistiksel olarak anlamlı olmayan ilişki |

[Analiz sonuçları](../reports/tables/moran_summary.json) ve
[LISA küme haritası](../reports/figures/lisa_map.png) proje deposunda
yer almaktadır.

## 6. Makine Öğrenmesi

Arazi birim fiyatlarının tahmin edilmesi amacıyla altı farklı
regresyon modeli değerlendirilmiştir.

- Ridge Regression
- Random Forest
- Extra Trees
- Gradient Boosting
- LightGBM
- XGBoost

Model eğitiminde hedef değişken olarak metrekare başına birim
fiyatın doğal logaritması kullanılmaktadır.

Sayısal değişkenlerdeki eksik değerler medyan ile tamamlanmakta,
Ridge modeli için standartlaştırma uygulanmakta ve kategorik
değişkenler One-Hot Encoding yöntemiyle dönüştürülmektedir.

Logaritmik tahminlerin TL/m² ölçeğine geri dönüştürülmesinde
Duan Smearing düzeltmesi uygulanmaktadır.

## 7. Model Doğrulama ve Değerlendirme

Mekânsal veri sızıntısı riskini azaltmak amacıyla mahallelerin
ortalama ilan koordinatları K-Means algoritması kullanılarak
12 mekânsal blokta gruplandırılmıştır.

Model değerlendirmesinde GroupKFold tabanlı iç içe çapraz
doğrulama yöntemi kullanılmıştır.

| Parametre | Değer |
|---|---|
| Mekânsal blok sayısı | 12 |
| Dış çapraz doğrulama katı | 5 |
| İç çapraz doğrulama katı | 3 |
| Hiperparametre arama yöntemi | RandomizedSearchCV |
| Hiperparametre deneme sayısı | 15 |
| Rastgelelik tohumu | 42 |

Model performansının değerlendirilmesinde aşağıdaki metriklerden
yararlanılmaktadır.

| Metrik | Açıklama |
|---|---|
| R² | Belirlilik katsayısı |
| RMSE | Ortalama karesel hatanın karekökü |
| MAE | Ortalama mutlak hata |
| MdAPE | Medyan mutlak yüzde hata |

Modeller, birleştirilmiş dış kat tahminlerinden elde edilen
TL/m² ölçeğindeki R² değerlerine göre karşılaştırılmaktadır.

### 7.1. Model Performans Sonuçları

Altı farklı regresyon modelinin karşılaştırılması sonucunda
TL/m² ölçeğinde en yüksek R² değerini Ridge Regression
modeli elde etmiştir.

Bu bölümde sunulan performans sonuçları, proje deposunda
kayıtlı `v013` model sürümüne aittir. Uygulama üzerinden
yeniden eğitim gerçekleştirilebildiği için canlı sistemdeki
model sürümü ve performans değerleri farklılık gösterebilir.

| Performans Metriği | Sonuç |
|---|---:|
| R² (TL/m² ölçeği) | 0,477 |
| R² (Logaritmik ölçek) | 0,647 |
| RMSE | 4.685 TL/m² |
| MAE | 2.963 TL/m² |
| MdAPE | %46,87 |

R² değerleri tüm dış kat tahminlerinin birleştirilmesiyle
hesaplanmıştır. Tahmin performansı mekânsal bloklar arasında
farklılık gösterebilmektedir.

Tüm modellerin sonuçları
[Model Karşılaştırma Tablosu](../models/v013/comparison.csv)
üzerinden incelenebilir.

## 8. Model Açıklanabilirliği ve Tahmin Belirsizliği

Model tahminlerinde kullanılan özniteliklerin etkisini incelemek
amacıyla SHAP (SHapley Additive exPlanations) yönteminden
yararlanılmaktadır.

SHAP analizi, değişkenlerin model tahminlerine ne ölçüde katkı
sağladığının değerlendirilmesine imkân vermektedir.

Tahmin belirsizliğini göstermek amacıyla mekânsal çapraz doğrulama
hatalarından %80 ve %90 düzeylerinde konformal tahmin aralıkları
hesaplanmaktadır.

İlgili dosyalar:

- [Model eğitim kodu](../src/models/train_evaluate.py)
- [SHAP öznitelik önem grafiği](../models/v013/shap_bar.png)
- [SHAP dağılım grafiği](../models/v013/shap_beeswarm.png)

## 9. Mekânsal Değerleme Haritası

Eğitilen model kullanılarak çalışma alanı üzerinde 250 × 250 metre
boyutlarında düzenli bir mekânsal ızgara oluşturulmuştur.

v013 model sürümünde toplam 9.836 hücre için tahmin üretilmiştir.

Izgara tahminlerinde en sık karşılaşılan imar türü ve ilgili imar
türünün medyan parsel özellikleri kullanılarak standart bir
değerleme senaryosu oluşturulmaktadır.

Her hücre için tahmini birim fiyat ve göreli fiyat endeksi
hesaplanmaktadır.

**Fiyat Endeksi = 100 × Tahmini Birim Fiyat / Tüm Hücrelerin Medyan Tahmini**

| Endeks Değeri | Anlamı |
|---|---|
| 100'ün altında | İlçe medyanının altında |
| 100 | İlçe medyanına eşit |
| 100'ün üzerinde | İlçe medyanının üzerinde |

İlgili kaynak kod [predict_grid.py](../src/models/predict_grid.py)
dosyasında bulunmaktadır.

## 10. Karar Destek Sistemi

Model çıktıları Streamlit tabanlı web uygulaması üzerinden
kullanıcıya sunulmaktadır.

Uygulama aşağıdaki temel işlevleri içermektedir.

- Etkileşimli arazi değerleme ve fiyat endeksi haritaları
- Parsel bazlı fiyat tahmini
- İstenen fiyatın model tahminiyle karşılaştırılması
- Model performansı ve SHAP analizleri
- İlan arama ve filtreleme
- What-If senaryo analizleri
- Yeni veri yükleme ve modelin yeniden eğitilmesi
- Değerleme sonuçlarının CSV formatında indirilmesi

Uygulamanın kullanımına ilişkin bilgiler
[Kullanım Kılavuzu](KULLANIM_KILAVUZU.md) dosyasında bulunmaktadır.

## 11. Metodolojik Sınırlılıklar

- İlan fiyatları gerçekleşmiş satış fiyatlarından farklı olabilir.
- İlan koordinatları gerçek parsel merkezini tam olarak yansıtmayabilir.
- Coğrafi veri kaynaklarının kapsamı ve güncelliği değişebilir.
- Model performansı eğitim veri setinin özelliklerine bağlıdır.
- Izgara tahminleri standart bir parsel senaryosunu temsil etmektedir.
- SHAP sonuçları nedensellik ilişkisi göstermez.

Sistem akademik çalışma ve karar destek amacıyla geliştirilmiştir.
Üretilen tahminler resmî gayrimenkul değerleme raporu yerine geçmez.
