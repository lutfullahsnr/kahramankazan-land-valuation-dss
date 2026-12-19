# Final Raporu Taslağı

> Bu dosya teslim edilecek kapsamlı raporun **taslağıdır**. Bütün sayısal değerler depodaki çıktılardan alınmıştır (kaynak dosya her bölümde belirtilmiştir).
> `[EKLENECEK: ...]` ile işaretli yerler depoda karşılığı olmayan, grubun doldurması veya doğrulaması gereken bilgilerdir.
> Son bölümdeki **Özel Rapor Eki** şablonu doldurulduktan sonra **depoya eklenmemelidir** (bkz. §12).

---

## Kapak Sayfası

**Karar Destek için CBS ve Makine Öğrenmesi Tabanlı Arsa Değerleme Sistemi (Ankara / Kahramankazan)**

BSM419 Coğrafi Bilgi Sistemleri · Bilgisayar Mühendisliği Bölümü, Karabük Üniversitesi

| Grup üyesi | Öğrenci numarası |
|---|---|
| Arif ÖZTÜRK | 2210205043 |
| Lütfullah ŞENER | 2210205022 |
| Sıla USTA | 2210205068 |

**Danışman: Dr. Öğr. Üyesi Sohaib K. M. Abujayyab**

| | |
|---|---|
| GitHub deposu | <https://github.com/lutfullahsnr/kahramankazan-land-valuation-dss> |
| Zenodo DOI | [10.5281/zenodo.25370508](https://doi.org/10.5281/zenodo.25370508) |
| Canlı uygulama | <https://kahramankazan-land-valuation-dss.streamlit.app/> |
| Teslim tarihi | 20 Aralık 2026 |

Kaynak: `config/project_meta.yaml`, `README.md`, `CITATION.cff`, `.zenodo.json`.

> **Ders kodu notu:** Şartnamenin başlık tablosunda ders kodu **BSM419**, "GitHub deposu" bölümündeki README maddesinde ise **CME434** olarak geçmektedir. Depodaki tüm dosyalar (README, `config/project_meta.yaml`, `CITATION.cff`, `.zenodo.json`, uygulama başlığı) tutarlı biçimde BSM419'u kullanır; `git grep CME434` depoda yalnızca bu raporda sonuç verir. Ders adı ve proje başlığı iki kodda da aynıdır; bu nedenle CME434 ifadesi şartname metnindeki bir yazım/şablon kalıntısı olarak değerlendirilmiş ve depo dosyaları değiştirilmemiştir. [EKLENECEK: Danışmandan kodu teyit edin; CME434 istenirse yalnızca bu kapak tablosu ve README'deki ders satırı güncellenmelidir.]

---

## Özet

Kahramankazan ilçesinde elle toplanmış 300 satılık arsa/tarla ilanı; Sentinel-2, SRTM, VIIRS, ESA WorldCover (Google Earth Engine) ve OpenStreetMap katmanlarından türetilen 35 öznitelikle birleştirilmiş, birim fiyat (TL/m²) altı makine öğrenmesi modeliyle iç içe mekânsal blok çapraz doğrulama altında tahmin edilmiştir. Birim fiyatlar güçlü mekânsal özilişki gösterir (Global Moran's I = 0,738; p = 0,001). Seçilen model (Ridge) dış-kat tahminlerinde R² = 0,477 ve RMSE = 4.685 TL/m² vermiştir; ancak katlar arası ortalama R² negatiftir (−0,076 ± 0,392) ve medyan mutlak yüzde hata %46,9'dur. Bu nedenle sistem, kesin değer değil **yol gösterici aralık** sunan bir karar destek aracı olarak tasarlanmıştır. Sonuçlar 7 sayfalık, dış API'ye bağımlı olmayan bir Streamlit web CBS uygulamasında yayımlanmıştır.

---

## 1. Çalışma Alanı ve Veri Toplama

### 1.1 Çalışma alanı

Ankara ili, Kahramankazan ilçesi. İlçe ve mahalle sınırları OpenStreetMap'ten alınmıştır (`data/raw_layers/vectors/osm.gpkg`: `ilce_siniri` 1, `mahalle_siniri` 31 poligon; kaynak: `vectors_manifest.json`, indirme 2026-12-07). İlanlar 44 farklı mahalle adını kapsar (ilan metnindeki mahalle adları; `value_points.csv`).

### 1.2 Sentinel-2 RGB görüntüsü

![Sentinel-2 RGB](../reports/figures/sentinel2_rgb_kahramankazan.png)

| Özellik | Bilgi |
|---|---|
| Uydu / ürün | Sentinel-2 Level-2A |
| Platform | Google Earth Engine |
| Bant kombinasyonu | B4-B3-B2 (doğal renk) |
| **Görüntü tarihi** | **12.09.2026** |
| Özgün çözünürlük | 10 m |
| Koordinat sistemi | EPSG:32636 (WGS 84 / UTM 36N) |
| Görseldeki ilçe sınırı | FAO GAUL 2025 |

Kaynak: `docs/VERI_KAYNAKLARI.md`, `data/processed/data_dictionary.md`.
[EKLENECEK: Bu görseli üreten GEE kodu (Code Editor betiği veya Python) depoda yok. Yeniden üretilebilirlik için betiği `src/features/` veya `notebooks/` altına ekleyin ya da GEE Code Editor bağlantısını rapora yazın.]

### 1.3 Elle veri toplama beyanı

- İlanlar herkese açık emlak ilan sitelerinden **elle** toplanmıştır; otomatik veri çekme aracı veya bot kullanılmamıştır (`app/pages/p4_metodoloji.py`, `docs/METODOLOJI.md`).
- Satıcı adı ve telefon numarası **kaydedilmemiştir**.
- Her ilanın İlan No ve URL'si referans olarak saklanmış, ancak yalnızca özel kopyada (`data/private/`, depoya girmez) ve bu raporun **Özel Rapor Eki**nde tutulmuştur.
- İlan tarihleri: **2026-11-05 – 2026-12-17** (42 gün; şartnamedeki "kısa süre, ör. 2 ay" koşuluna uygundur). Kaynak: `value_points.csv`.
- Kullanılan site ve kullanım koşullarına uyum: aşağıdaki §1.3.1'e bakınız.
- [EKLENECEK: **Toplama tarihleri** (ilanların grup tarafından kaydedildiği tarih aralığı). Bu bilgi `toplama_tarihi` olarak yalnızca özel veride tutulur; şartname toplama tarihlerinin belirtilmesini istediği için rapora aralık olarak yazılmalıdır.]
- [EKLENECEK: Her üyenin topladığı ilan sayısı (isteğe bağlı).]

#### 1.3.1 sahibinden.com kullanım koşulları ve uyum beyanı

İlanlar sahibinden.com'daki herkese açık ilan sayfalarından alınmıştır. [EKLENECEK: Başka bir site kullanıldıysa ekleyin.]

**İncelenen koşullar.** sahibinden.com'un sözleşme sayfaları (`sahibinden.com/sozlesmeler/kullanim-kosullari-35`, `…/ek-1-kullanim-kosullari-37`) 19.12.2026'da otomatik erişime HTTP 403 döndürdüğü için metin buradan birebir alıntılanamamıştır. Doğrulanabilen birincil kaynak şudur:

- Rekabet Kurulu, 26.06.2025 tarihli, 25-23/574-365 sayılı karar (Dosya 2020-1-070; ilgili taraf Sahibinden Bilgi Teknolojileri Pazarlama ve Ticaret A.Ş.). Kararda aktarılan sahibinden.com API kullanım koşulları, "API Uygulaması üzerinde veya vasıtasıyla veya Portal'ın üzerinde otomatik program, robot, örümcek, crawler, veri madenciliği (data mining) veri taraması (data crawling), "scraping" yazılımları veya sistemleri, otomatik aletler ya da manuel süreçler kullanılması" ve "bot çalıştırma" eylemlerini yasaklı kullanımlar arasında sayar. Kaynak: <https://www.rekabet.gov.tr/Karar?kararId=f5a4294d-b953-4a07-96c8-189f8c1c505e>
- Arama sonuçlarındaki özetlere göre sitenin güncel Kullanım Koşulları da portal üzerinde otomatik program, robot, örümcek, web crawler, veri madenciliği ve veri taramasını yasaklamakta, veri tabanından izinsiz programatik veri çekmeyi hak ihlali saymaktadır. Bu özet birincil metinden doğrulanamamıştır. [EKLENECEK: Tarayıcıda `sahibinden.com/sozlesmeler` sayfasından ilgili madde numarasını ve sürüm tarihini ekleyin.]

**Projenin uyum beyanı.** Grup aşağıdakileri beyan eder:

1. İlanlar ilan sayfaları tarayıcıda tek tek açılarak **elle** kaydedilmiştir. Otomatik program, bot, kazıma (scraping) yazılımı, tarayıcı eklentisi veya API kullanılmamıştır. Depodaki kodun hiçbiri ilan sitelerine istek yapmaz (`git grep` ile 19.12.2026'da kontrol edildi; ilan sitesi adı yalnızca sızıntı testindeki arama kalıbında geçer). Uygulamanın çalışma zamanı kodunda ağ kütüphanesi bulunmadığını `tests/test_compliance.py` doğrular.
2. Satıcı adı, telefon numarası ve ilan fotoğrafları **kaydedilmemiştir**.
3. İlan No ve ilan URL'si açık depoda, Zenodo kaydında ve uygulamada **yayımlanmamıştır**. Bunlar yalnızca danışmana teslim edilen Özel Rapor Ekinde (§12) bulunur.
4. Kayıtlı veri, kişisel olmayan ilan özellikleriyle sınırlıdır: fiyat, alan, imar, emsal, gabari, tapu, ilan tarihi, kimden ve elle belirlenen konum. Kullanım yalnızca akademik ve ticari olmayan bir ders projesidir. 300 ilan, sitenin ilan veri tabanının küçük bir kısmıdır.

**Dikkat.** Kararda aktarılan API koşullarındaki "manuel süreçler" ifadesi geniş yorumlanabilir. Elle toplama, koşullara uyumu tek başına güvence altına almaz. Bu bölüm **hukuki görüş değildir**; kesin değerlendirme için bir hukukçuya danışılmalıdır. [EKLENECEK: Her üye 1–4. maddeleri kendi toplama süreci için doğrulasın.]

### 1.4 Gizlilik notu

Depo ve Zenodo kaydı herkese açıktır. Bu nedenle:

| Veri | Depoda | Nerede tutulur |
|---|---|---|
| İlan No, ilan URL'si | Yok | Özel Rapor Eki, `data/private/` (gitignore) |
| Satıcı adı, telefon | Hiç kaydedilmedi | — |
| Ham ilan kopyası (açıklama metni, fotoğraf vb.) | Yok | — |
| Koordinat, fiyat, m², imar, tarih ve modelin kullandığı ilan öznitelikleri (KAKS, gabari, tapu, kimden) | Var | `data/processed/` |

Her ilan anonim bir `point_id` (P001–P300) ile temsil edilir. `src/data/01_clean_anonymize.py` içindeki `FORBIDDEN` kümesi (`ilan_no`, `url`, `not`, `koord_ham`, `site`, `durum`, `toplama_tarihi`) kamuya açık dosyalara yazılmaz; `tests/test_compliance.py` bu sütunların, telefon numarası kalıplarının ve ilan sitesi URL'lerinin depoda olmadığını otomatik doğrular. Git geçmişi de tarandı: hiçbir sürümde İlan No/URL sütunu yayımlanmamıştır.

Kalan risk: kesin koordinat + fiyat + m² + tarih birlikte, ilanın sitede yeniden bulunmasını mümkün kılabilir. Bu değişkenler şartnamenin açıkça yayımlanmasına izin verdiği değişkenlerdir.

---

## 2. Parsel Koordinatları ve İlan Ayrıntıları

- Her ilanın parsel merkez koordinatı, ilan haritasındaki konumdan elle belirlenmiştir (WGS84 `lat`/`lon`; projeksiyonlu `x`/`y`, EPSG:32636).
- Kaydedilen ilan ayrıntıları: İlan No, İlan Tarihi, URL (yalnızca özel), İmar Durumu, m², Fiyat (TL), KAKS (Emsal), Gabari, Tapu Durumu, Kimden.
- Hedef: **`unit_tl_m2 = fiyat_tl / m2`**. 300 satırın tamamında formül sağlanır (`tests/test_compliance.py::test_birim_fiyat_formulu`).
- Koordinatlar ilçe sınırı içinde doğrulanmıştır; yinelenen koordinat yoktur.

İmar durumu dağılımı (`value_points.csv`, birim fiyat medyanları `models/v013/by_imar_cv.csv`):

| İmar durumu | İlan | Medyan TL/m² |
|---|---:|---:|
| Tarla | 108 | 938 |
| Konut | 75 | 8.500 |
| Sanayi | 54 | 12.018 |
| Bağ-Bahçe | 30 | 1.300 |
| Ticari | 17 | 12.126 |
| Konut+Ticari | 15 | 14.737 |
| Diğer | 1 | 937 |

İlan sahibi türü: Emlak Ofisinden 259, Sahibinden 41.

---

## 3. Veri Setleri ve Şemalar

### 3.1 `value_points` (CSV, GeoJSON, SHP, GPKG)

`data/processed/value_points.{csv,geojson,shp,gpkg}`: 300 nokta.

| Sütun | Açıklama |
|---|---|
| point_id | anonim ilan kimliği |
| ilan_tarihi | ilan tarihi |
| mahalle | mahalle adı |
| imar_durumu, m2, fiyat_tl, kaks, gabari, tapu_durumu, kimden | ilan ayrıntıları |
| lat, lon / x, y | WGS84 / EPSG:32636 |
| kaks_eksik | KAKS bilgisi yok bayrağı |
| unit_tl_m2 | hedef (TL/m²) |

`value_points.gpkg` ve `value_points.shp` ek olarak **tüm model özniteliklerini** içerir (şartname: "tüm öznitelikleri içeren noktalar"). Shapefile sütun adları 10 karakterle sınırlı olduğu için kısaltma tablosu `data_dictionary.md` içindedir.

### 3.2 `regression_dataset.csv`

300 satır × 42 sütun: `point_id, latitude, longitude, x, y, unit_tl_m2` + 32 sayısal + 3 kategorik öznitelik + `mahalle`.

> **Şartnameden sapma (bilinçli):** Şartname bu dosyada `ilan_no` sütunu ister; aynı şartname İlan No'nun GitHub'da yayımlanmamasını da ister. Bu çelişki, `ilan_no` yerine anonim `point_id` kullanılarak çözülmüştür. `point_id` ↔ İlan No eşlemesi Özel Rapor Ekindedir.

### 3.3 Öznitelikler (35 model özniteliği)

Kaynak: `data/processed/feature_columns.json`, `data/processed/data_dictionary.md`.

| Grup | Öznitelikler | Kaynak / çözünürlük / tarih |
|---|---|---|
| İlan | m2_log, kaks, gabari, kaks_eksik, imar_durumu, tapu_durumu, kimden | ilan; 2026-11-05..2026-12-17 |
| Spektral indeks (250/500/1000 m buffer ort.) | ndvi_250, ndvi_1000, ndbi_250/500/1000, mndwi_250/500/1000 | Sentinel-2 SR Harmonized, 10–20 m → 30 m; 2026-06-04..2026-10-22, 53 sahne, bulut <%30, SCL maskeli medyan |
| Gece ışığı | viirs_ntl_250 | VIIRS DNB aylık VCMSLCFG, ~463 m; indirme anında (2026-12-07) GEE'deki en son 12 aylık görüntünün ortalaması (bkz. not) |
| Topoğrafya | elev_pt, slope_250/500/1000 | SRTM GL1, 30 m; 2000 |
| Arazi örtüsü / yapılaşma | builtup_250/500/1000, lc_crop_500, lc_bare_500, lc_green_500 | ESA WorldCover v200, 10 m → 30 m; 2021 |
| Erişilebilirlik (OSM) | dist_ilce_merkezi, dist_d750, dist_osb, dist_ana_yol, dist_durak, dist_okul, dist_park, n_okul_1000, n_park_1000 | OSM vektör; indirme 2026-12-07 |

Korelasyon/sabitlik nedeniyle elenen 6 öznitelik: `n_durak_1000` (sabit), `ndvi_500`, `viirs_ntl_500`, `viirs_ntl_1000`, `elev_mean_1000`, `dist_hastane` (|r| > 0,97). Model ayrıca `x, y, lat, lon` ve `mahalle` sütunlarını kullanır (`models/v013/feature_list.json`).

**VIIRS tarih notu:** `src/features/02_download_gee_rasters.py`, koleksiyonu `system:time_start`'a göre azalan sıralayıp ilk 12 görüntünün ortalamasını alır (`.sort(..., False).limit(12).mean()`). `rasters_manifest.json` yalnızca "son 12 mevcut ay ortalaması" ve oluşturma zamanını (2026-12-07T13:30:36) kaydeder. `viirs_ntl.tif` dosyasında da tarih etiketi yoktur. Bu nedenle kullanılan ayların kesin aralığı depodan belirlenemez. Aralık, 2026-12-07'de GEE'de yayımlanmış en son 12 ay olup ürünün yayın gecikmesi nedeniyle birkaç ay geriden gelir. [EKLENECEK: Kesin aralık gerekiyorsa GEE'de `ee.ImageCollection("NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG").sort("system:time_start", false).limit(12)` koleksiyonunun ilk/son tarihini yazdırın; yeni ay yayımlandıysa sonuç değişebilir. İleride betik bu aralığı manifeste kaydedecek şekilde güncellenebilir.]

Kıyıya/nehre uzaklık ve "yapılaşma değişimi" öznitelikleri kullanılmamıştır (şartnamede "örneğin" olarak geçer). [EKLENECEK: İsterseniz gerekçe ekleyin.]

### 3.4 `data_dictionary.md`

Her sütun için **ad, birim/tip, kaynak, çözünürlük ve tarih** verir; `src/features/04_build_feature_matrix.py` tarafından manifestlerden otomatik üretilir (yalnızca sözlüğü yenilemek için `--dict-only`).

### 3.5 Mekânsal özilişki: Global Moran's I ve LISA

Yöntem: `src/features/05_moran_lisa.py`, 8 en yakın komşu (KNN, satır standartlaştırılmış), 999 permütasyon. Çıktılar: `reports/tables/moran_summary.json`, `reports/tables/lisa_clusters.csv`, `reports/figures/lisa_map.png`.

| Değişken | Moran's I | E[I] | z (sim.) | p (sim.) |
|---|---:|---:|---:|---:|
| unit_tl_m2 | 0,738 | −0,003 | 29,71 | 0,001 |
| ln(unit_tl_m2) | 0,760 | −0,003 | 29,95 | 0,001 |

LISA (ln TL/m², p < 0,05): HH 127, LL 101, LH 6, HL 4, anlamsız 62.

![LISA](../reports/figures/lisa_map.png)

Yorum: Birim fiyatlar rastgele dağılmaz; yüksek değerli ilanlar yüksek değerli komşularla, düşük değerliler düşüklerle kümelenir. Bu durum (i) rastgele K-katlı CV'nin iyimser sonuç vereceğini ve **mekânsal blok CV** gerektiğini, (ii) koordinat ve mahalle bilgisinin modelde anlamlı olacağını gösterir.

---

## 4. Model Geliştirme ve Değerlendirme

### 4.1 Kurgu

Kaynak: `src/models/train_evaluate.py`, `models/v013/metrics.json`.

- **Hedef:** ln(unit_tl_m2); TL/m²'ye dönüşte Duan smearing düzeltmesi (katsayı 1,163).
- **Ön işleme:** sayısal → medyan doldurma (+ Ridge için standartlaştırma); kategorik → one-hot (`min_frequency=3`).
- **Mekânsal bloklar:** mahalle merkezleri K-means ile **12 bloğa** ayrılır; aynı mahalle hiçbir zaman hem eğitim hem test katında yer almaz.
- **İç içe CV:** dış döngü 5 katlı `GroupKFold` (blok), iç döngü 3 katlı `GroupKFold` + `RandomizedSearchCV` (her model için 15 deneme, ölçüt RMSE).
- **Belirsizlik:** dış-kat artıklarından split-conformal aralıklar (ln ölçeği q80 = 1,019, q90 = 1,247).

### 4.2 Hiperparametre arama uzayları

| Model | Aranan parametreler |
|---|---|
| Ridge | alpha ~ log-uniform(0,01; 1000) |
| Random Forest | n_estimators {200, 400}; max_depth {None, 6, 10, 14}; min_samples_leaf {1, 2, 4, 8}; max_features {sqrt, 0,3, 0,5, 0,8} |
| Extra Trees | n_estimators {300, 600}; max_depth {None, 8, 12, 18}; min_samples_leaf {1, 2, 4}; max_features {sqrt, 0,5, 0,8, 1,0} |
| Gradient Boosting | n_estimators {100, 200, 400}; learning_rate {0,03, 0,05, 0,1}; max_depth {2, 3, 4}; min_samples_leaf {3, 5, 10}; loss {huber, squared_error} |
| LightGBM | n_estimators {200, 400, 800}; learning_rate {0,02, 0,05, 0,1}; num_leaves {7, 15, 31}; min_child_samples {5, 10, 20}; subsample {0,7, 0,9, 1,0}; colsample_bytree {0,6, 0,8, 1,0}; reg_lambda {0, 1, 5} |
| XGBoost | n_estimators {200, 400, 800}; max_depth {2, 3, 4, 6}; learning_rate {0,02, 0,05, 0,1}; subsample {0,7, 0,9, 1,0}; colsample_bytree {0,6, 0,8, 1,0}; min_child_weight {1, 3, 5}; reg_lambda {1, 5, 10} |

Seçilen modelin son (tüm veride) en iyi parametresi: **Ridge alpha = 214,23**.
Farklı parametrelerle yeniden eğitim geçmişi `models/v001`–`v013` sürümlerinde kayıtlıdır.

### 4.3 Model karşılaştırma tablosu (v013, mekânsal blok CV dış-kat tahminleri)

Kaynak: `models/v013/comparison.csv`.

| Model | R² (TL/m²) | RMSE (TL/m²) | MAE (TL/m²) | MdAPE (%) | R² (log) | Kat ort. R² ± ss |
|---|---:|---:|---:|---:|---:|---:|
| **Ridge (seçilen)** | **0,477** | **4.685** | **2.963** | **46,9** | **0,647** | −0,076 ± 0,392 |
| Gradient Boosting | 0,208 | 5.764 | 3.622 | 49,8 | 0,618 | −0,179 ± 0,673 |
| LightGBM | 0,193 | 5.819 | 3.622 | 48,7 | 0,646 | −0,241 ± 0,642 |
| XGBoost | 0,099 | 6.147 | 3.814 | 51,4 | 0,564 | −0,256 ± 0,823 |
| Extra Trees | 0,088 | 6.187 | 3.948 | 52,8 | 0,561 | −0,408 ± 0,698 |
| Random Forest | 0,080 | 6.211 | 3.923 | 51,1 | 0,585 | −0,344 ± 0,767 |

Yorum:

- Şartnamenin istediği Random Forest, XGBoost ve LightGBM dahil altı model karşılaştırılmıştır. 300 gözlem ve güçlü bloklar arası farklılık altında düzenlenmiş doğrusal model (Ridge), ağaç tabanlı modellerden daha iyi genelleşmiştir. LightGBM log ölçeğinde Ridge'e yakındır (0,646) ancak TL/m² ölçeğinde yüksek değerli ilanlarda daha çok hata yapar.
- **Önemli sınırlılık:** Birleştirilmiş (pooled) R² 0,477 iken katlar arası ortalama R² negatiftir. Model, bloklar **arasındaki** düzey farklarını kısmen yakalar; tek bir blok **içindeki** sıralamayı iyi açıklayamaz. Medyan yüzde hata %46,9, %80 conformal aralık ise tahminin yaklaşık ×/÷ 2,8 katıdır.

**Birleştirilmiş ve kat ortalaması R² neden bu kadar farklı?** Aşağıdaki tablo, dış katlar `make_groups` (12 K-means bloğu, seed 42) ve `GroupKFold(5)` ile yeniden kurularak `models/v013/oof_predictions.csv` üzerinden hesaplanmıştır. Kat ortalaması **−0,076 ± 0,392** olarak birebir yeniden üretilmiştir.

| Dış kat | n | Blok | Ort. gerçek (TL/m²) | Ort. tahmin (TL/m²) | Kat içi varyans (×10⁶) | MSE (×10⁶) | Sapma² / MSE | R² |
|---:|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | 87 | 3 | 11.925 | 8.555 | 36,0 | 38,1 | %30 | −0,06 |
| 2 | 62 | 5 | 11.205 | 6.602 | 26,8 | 46,7 | %45 | −0,74 |
| 3 | 47 | 1, 6, 10, 11 | 1.166 | 1.107 | 2,4 | 2,1 | %0 | 0,11 |
| 4 | 57 | 0, 2, 7 | 2.263 | 2.638 | 3,7 | 2,0 | %7 | 0,46 |
| 5 | 47 | 4, 8, 9 | 1.779 | 2.939 | 2,8 | 3,3 | %41 | −0,15 |
| Tümü | 300 | | | | 41,9 | 21,9 | | **0,477** |

Teknik gerekçe:

1. **Payda farkı.** R² = 1 − MSE / Var(y) olduğundan payda kat içi varyanstır. Tüm verinin varyansı (41,9×10⁶) bloklar **arası** büyük düzey farkını içerir. Kırsal katların (3–5) kat içi varyansı bunun yalnızca %6–9'udur. Aynı mutlak hata, küçük paydalı katta R²'yi çok daha fazla düşürür. Birleştirilmiş R² ise modelin merkez ile kırsal arasındaki düzey farkını yakalamasını ödüllendirir.
2. **Kat düzeyinde sapma.** Bir blok bütünüyle test edildiğinde model o bölgenin genel fiyat düzeyini yalnızca diğer bölgelerden öğrenebilir. Yüksek fiyatlı merkez katlarında (1, 2) ortalama tahmin gerçeğin %72'si ve %59'udur; sapma MSE'nin %30–45'ini oluşturur. Kat 5'te model %65 yüksek tahmin eder. Kat ortalamasında bu sapmalar doğrudan negatif R²'ye dönüşür.
3. **Az ve dengesiz kat.** 12 blok 5 kata dağıtılmıştır; kat büyüklükleri 47–87 arasındadır ve iki kat tek bloktan oluşur. 5 değerin ortalaması tek bir kötü kata (−0,74) duyarlıdır; standart sapmanın (0,392) büyüklüğü de bunu gösterir.

Sonuç: Model bölgeler arası fiyat düzeyini (merkez ≫ kırsal) yakalar, ancak hiç görmediği bir bölgenin düzeyini ve o bölge içindeki sıralamayı güvenilir tahmin edemez. Kat ortalaması R² bu "yeni bölgeye genelleme" senaryosunun daha temkinli ölçüsüdür. Bu nedenle uygulama tahmini her zaman %80/%90 aralıkla birlikte gösterir.

### 4.4 İmar durumuna göre performans (v013)

Kaynak: `models/v013/by_imar_cv.csv`.

| İmar | n | R² (TL/m²) | MdAPE (%) | Medyan tahmin/gerçek | %80 aralık kapsama |
|---|---:|---:|---:|---:|---:|
| Tarla | 108 | −0,23 | 72,1 | 1,69 | 0,82 |
| Konut | 75 | 0,20 | 36,5 | 0,71 | 0,84 |
| Sanayi | 54 | −1,34 | 48,5 | 0,55 | 0,67 |
| Bağ-Bahçe | 30 | −1,35 | 51,5 | 1,51 | 0,97 |
| Ticari | 17 | −0,82 | 50,3 | 0,55 | 0,82 |
| Konut+Ticari | 15 | −0,42 | 23,4 | 1,10 | 0,67 |
| Diğer | 1 | — | 378,6 | 4,79 | 0,00 |

Model tarla ve bağ-bahçeyi sistematik olarak **yüksek**, sanayi ve ticari arsaları **düşük** tahmin etmektedir. Bu bilgi uygulamada (Model Performansı sayfası) kullanıcıya gösterilir.

### 4.5 SHAP ile açıklanabilirlik

Kaynak: `models/v013/shap_importance.csv`, `shap_beeswarm.png`, `shap_bar.png` (doğrusal SHAP, ln TL/m² ölçeği).

![SHAP beeswarm](../models/v013/shap_beeswarm.png)

| Sıra | Öznitelik | Ort. \|SHAP\| | Etki yönü (beeswarm) |
|---:|---|---:|---|
| 1 | m2_log | 0,112 | Parsel büyüdükçe birim fiyat düşer |
| 2 | kaks | 0,096 | Emsal arttıkça birim fiyat artar |
| 3 | dist_d750 | 0,093 | D750 aksına yakınlık fiyatı artırır |
| 4 | builtup_1000 | 0,081 | 1 km çevrede yapılaşma payı arttıkça fiyat artar |
| 5 | n_park_1000 | 0,077 | Çevrede park sayısı arttıkça fiyat artar |
| 6 | dist_park | 0,077 | Parka yakınlık fiyatı artırır |
| 7 | dist_ana_yol | 0,071 | Ana yola yakınlık fiyatı artırır |
| 8 | lc_crop_500 | 0,071 | Tarım alanı payı arttıkça fiyat düşer |
| 9 | n_okul_1000 | 0,067 | Çevrede okul sayısı arttıkça fiyat artar |
| 10 | dist_okul | 0,061 | Okula yakınlık fiyatı artırır |

Diğer gözlemler: `imar_durumu_Tarla` fiyatı düşürür; yükseklik (`elev_pt`) arttıkça fiyat düşer; OSB'ye yakınlık fiyatı artırır; `kaks_eksik = 1` olan ilanlar (genellikle imarlı, emsali belirtilmemiş arsalar) daha yüksek tahmin alır; kuzeye gidildikçe (`lat`, `y`) fiyat hafifçe düşer. Park, okul ve yapılaşma öznitelikleri birbiriyle ilişkili kentsel yoğunluk göstergeleridir; SHAP **nedensellik göstermez**.

---

## 5. Arazi Değeri Haritalama

Kaynak: `src/models/predict_grid.py`, `data/grid/grid_meta.json`, `data/grid/grid_predictions.gpkg` (`grid`, `mahalle_index` katmanları).

- İlçe sınırı içinde **250 m × 250 m** düzenli ızgara, **9.836 hücre**; her hücre merkezinde öznitelikler yerel raster/vektör katmanlarından hesaplanıp etkin modelle (v013) tahmin edilir.
- İlan öznitelikleri haritada **sabit bir senaryodur**: en sık imar türü (Tarla), o türün medyan alanı (4.318,5 m²), KAKS 0, gabari 0, tapu Müstakil, kimden Emlak Ofisinden. Harita bu nedenle "tarla eşdeğeri" konum değerini gösterir; imarlı arsalar için mutlak değer değil, **göreli konum** yorumu yapılmalıdır.
- Her hücre için tahmin, %80/%90 conformal aralık ve endeks saklanır. Izgara medyan tahmini: 1.337,6 TL/m².
- [EKLENECEK: Haritanın ekran görüntüsü (uygulamanın "Değer ve Endeks Haritası" sayfasından).]

**250 m ızgara ve sabit senaryo gerekçesi.** Şartnamedeki 30 m bir örnektir ("ör. 30 m"). 250 m şu nedenlerle seçilmiştir:

1. **Öznitelik çözünürlüğü.** Modeldeki raster öznitelikleri 250, 500 ve 1000 m yarıçaplı buffer ortalamalarıdır. OSM öznitelikleri mesafe ve 1000 m içindeki sayılardır. VIIRS'in özgün çözünürlüğü ~463 m'dir. 30 m hücreler komşu hücrelerde neredeyse aynı buffer değerlerini üretir ve modelin taşımadığı bir mekânsal ayrıntı izlenimi verir. 250 m, en küçük buffer yarıçapına eşittir.
2. **Hesaplama ve bellek.** Hücre sayısı (250/30)² ≈ 69 kat artar: 9.836 yerine ~680.000 hücre. Her hücre için 3 yarıçapta buffer istatistiği ve model tahmini gerekir. Uygulama, veri yüklendikten sonra ızgarayı barındırılan sunucuda yeniden üretir (Veri Yükle ve Yeniden Eğit). Bu ortamda bellek sınırı nedeniyle paralel süreçler zaten kapatılmıştır (`train_evaluate.run(n_jobs=1)` açıklaması). 30 m ızgara ayrıca harita katmanını ve indirilen CSV/GeoPackage dosyalarını aynı oranda büyütür. [EKLENECEK: İsterseniz yerelde `python src/models/predict_grid.py --cell 30` çalıştırıp süre ve bellek ölçümünü buraya ekleyin. Bu ölçüm bu taslakta yapılmamıştır.]
3. **Sabit senaryo.** Izgara hücrelerinin parsel alanı, imar, KAKS veya tapu bilgisi yoktur, ancak model bu ilan özniteliklerini gerektirir. Hücreler arası farkın yalnızca **konumdan** gelmesi için bu öznitelikler tek bir senaryoda sabitlenir: en sık imar türü (Tarla, 108 ilan) ve onun medyan alanı. Böylece endeks tutarlı bir "konum değeri" karşılaştırması olur. Başka imar türleri için ızgara `--imar` parametresiyle yeniden üretilebilir.

### 5.1 Fiyat endeksi (ilçe medyanı = 100)

**Endeks = 100 × hücre tahmini / tüm ızgara hücrelerinin medyan tahmini.** Izgara endeksinin medyanı tam olarak 100'dür (`tests/test_compliance.py::test_izgara_tahmini_ve_medyan_100_endeksi`). Mahalle endeksi, mahalledeki hücrelerin medyan tahmininin aynı ilçe medyanına oranıdır. Uygulama haritası açık bir renk göstergesi ve beş değer sınıfı (<50, 50–80, 80–120, 120–200, ≥200) gösterir.

En yüksek ve en düşük endeksli mahalleler (31 OSM mahalle poligonu; kaynak: `grid_predictions.gpkg`, `mahalle_index` katmanı; tarla senaryosu):

| Mahalle | Hücre | Medyan tahmin (TL/m²) | Endeks |
|---|---:|---:|---:|
| Atatürk | 57 | 7.874 | 589 |
| Satıkadın | 32 | 7.016 | 525 |
| Yıldırımbeyazıt | 55 | 6.574 | 491 |
| Kumpınar | 13 | 4.811 | 360 |
| Fatih | 118 | 4.796 | 359 |
| … | | | |
| Yakupderviş | 170 | 501 | 37 |
| Dutözü | 399 | 468 | 35 |
| Tekke | 571 | 428 | 32 |
| Yayalar | 151 | 408 | 31 |
| Saraç | 590 | 240 | 18 |

En yüksek endeksli mahalleler ilçe medyanının 3,6–5,9 katı, en düşükler ise %18–37'si düzeyindedir.

**Konumsal yorum.** Değerler ızgara hücre merkezlerinin `osm.gpkg` içindeki `ilce_merkezi` noktasına ve `d750` çizgisine uzaklığından, mahalle bazında medyan olarak hesaplanmıştır:

| Mahalle | Endeks | Merkeze uzaklık (km) | D750'ye uzaklık (km) | Merkeze göre konum |
|---|---:|---:|---:|---|
| Atatürk | 589 | 1,0 | 1,3 | merkez |
| Satıkadın | 525 | 1,1 | 0,5 | merkez |
| Yıldırımbeyazıt | 491 | 2,4 | 0,5 | ~2 km güney |
| Kumpınar | 360 | 3,0 | 0,4 | ~3 km güney |
| Fatih | 359 | 2,8 | 0,7 | ~2,5 km kuzey |
| Yakupderviş | 37 | 13,1 | 10,6 | ~12 km doğu |
| Dutözü | 35 | 10,6 | 4,1 | ~10 km kuzey |
| Tekke | 32 | 12,6 | 9,6 | kuzeybatı |
| Yayalar | 31 | 12,0 | 8,8 | kuzeydoğu |
| Saraç | 18 | 15,2 | 8,6 | kuzeydoğu |

- En yüksek endeksli beş mahalle ilçe merkezine 1–3 km uzaklıktadır ve D750 aksına en çok 1,3 km uzaklıktadır.
- En düşük endeksli beş mahalle merkeze 10–15 km uzaklıktadır. Bunlar ilçenin kuzey, kuzeydoğu ve doğusundaki kırsal kesimdedir; Tekke ise kuzeybatıdadır.
- 31 mahallede endeks ile merkeze uzaklık arasındaki Spearman korelasyonu −0,91, D750'ye uzaklıkla ise −0,89'dur. Hücre düzeyinde endeks–D750 uzaklığı korelasyonu −0,73'tür.
- Bu örüntü SHAP sonuçlarıyla (§4.5) tutarlıdır: `dist_d750`, `builtup_1000` ve donatı yoğunluğu öznitelikleri fiyatı yükseltir. Mahalle poligonu dışında kalan 4.353 hücre tabloya alınmamıştır.

**Uyarı.** Endeks, **ilan (istenen) fiyatlarıyla** eğitilmiş bir modelin sabit tarla senaryosu için ürettiği **göreli** konum değeridir. Gerçekleşen satış fiyatı, tapu rayici veya resmî ekspertiz değeri değildir. İmarlı arsalarda mutlak değer olarak okunmamalıdır.

---

## 6. Karar Destek Sistemi

### 6.1 Mimari

```
                 ┌──────────────── Hazırlık (çevrimdışı, bir kez) ────────────────┐
 Elle toplanan   │ 01_clean_anonymize → value_points.*                           │
 ilanlar ───────►│ 02_download_gee_rasters (GEE) → data/raw_layers/rasters/*.tif   │
                 │ 01_fetch_osm_vectors (Overpass) → data/raw_layers/vectors/osm.gpkg│
                 │ 03/04 öznitelik matrisi → 05 Moran/LISA → train_evaluate → predict_grid│
                 └───────────────────────────────┬─────────────────────────────────┘
                                                 │ depodaki yerel dosyalar
                 ┌───────────────────────────────▼─────────────────────────────────┐
 Kullanıcı ─────►│ Streamlit uygulaması (app/)                                     │
 (tarayıcı)      │  featlib.compute_features: RasterStack + VectorStack (yerel)    │
                 │  models/current.json → model.joblib (yerel tahmin)              │
                 │  Yükleme → doğrulama → yeniden eğitim → yeni sürüm → yeni ızgara│
                 └─────────────────────────────────────────────────────────────────┘
```

### 6.2 Sayfalar ve şartname karşılığı

| Şartname maddesi | Uygulamadaki karşılığı |
|---|---|
| Haritada tıklayarak / ilan seçerek tahmin ve ilan ayrıntıları | **Parsel Değerleme**: haritadan tıkla, ilan noktası seç (ilan ayrıntıları tablosu) veya koordinat gir; tahmin + %80/%90 aralık |
| Makul fiyat kontrolü (±%15) | **Parsel Değerleme**: istenen fiyat / tahmin oranı → Ucuz (< 0,85), Makul, Pahalı (> 1,15) |
| Bütçe, alan, imara göre arama; en uygun değerliler haritada | **İlan Arama ve Filtreleme**: istenen/tahmin oranına göre sıralı liste ve harita |
| İmar ve değer sınıfına göre filtreleme | İlan Arama (imar + Ucuz/Makul/Pahalı); Değer Haritası (endeks sınıfı) |
| Senaryolar (emsal, metro/durak, park) | **What-If Senaryoları**: KAKS değişimi; haritaya tıklanan yeni durak/park ile çevre hücrelerdeki tahmin değişimi |
| Medyan = 100 fiyat endeksi haritası, açık gösterge | **Değer ve Endeks Haritası** + mahalle endeks tablosu |
| CSV/GeoJSON yükleme, sütun ve koordinat doğrulaması, açık hata mesajları | **Veri Yükle ve Yeniden Eğit**: şablon indirme; eksik sütun, sayı olmayan değer, geçersiz kategori, Türkiye/ilçe dışı koordinat için satır numaralı hata tablosu |
| Yeniden eğitim; güncelleme öncesi/sonrası doğruluk, sürüm, tarih | Aynı sayfa: yeni `models/vNNN`, ızgara yeniden üretilir; önceki/yeni sürüm, tarih, model, R², RMSE, n tablosu. Model Performansı sayfası da önceki sürümle karşılaştırır |
| Sonuçları indirme | İlgili sayfalarda CSV indirme düğmeleri (ızgara, değerleme sonucu, ilan listesi, senaryo, karşılaştırma) |
| Yasal uyarı | Her sayfanın üstünde: "…lisanslı bir değerleme uzmanının hazırladığı resmî ekspertiz DEĞİLDİR" |
| Her sayfada başlık, üyeler, danışman | `app/main.py` her sayfadan önce `ui.header()` basar; altbilgide canlı sistem, depo ve DOI |

### 6.3 Bağımsız arka uç

- Uygulama çalışırken GEE, Google Maps, Overpass veya başka bir veri servisine **istek yapılmaz**. Tüm öznitelikler, depodaki 8 raster (`data/raw_layers/rasters/*.tif`, 30 m, EPSG:32636) ve OSM vektör katmanından (`osm.gpkg`) yerel olarak hesaplanır; model `joblib` dosyasından yüklenir.
- Çevrimiçi altlık harita (OpenStreetMap karoları) her haritada **isteğe bağlı bir onay kutusudur ve varsayılan olarak kapalıdır**; kapalıyken harita yalnızca yerel ızgara görüntüsü, ilçe sınırı ve noktalarla çalışır.
- Doğrulama: `tests/test_compliance.py` çalışma zamanı kodunda dış servis kütüphanesi (`ee`, `requests`, `osmnx`, `googlemaps`, `urllib` …) bulunmadığını, altlığın varsayılan olarak kapalı olduğunu ve bir ilan için tahminin yerel katmanlarla üretildiğini test eder.
- Not: Harita bileşeni (Folium/Leaflet) JavaScript kütüphanelerini tarayıcıda CDN'den yükler; bu bir veri servisi değildir, ancak tamamen ağsız ortamda harita bileşeni görüntülenmeyebilir.
- Barındırılan sunucuda yüklenen veriler ve yeni model sürümleri uygulama yeniden başlatılınca kaybolur (uygulamada belirtilir).

### 6.4 Yasal uyarı

> Bu uygulamanın sonuçları yalnızca yol göstericidir; lisanslı bir değerleme uzmanının hazırladığı resmî ekspertiz DEĞİLDİR. Karar vermeden önce yetkili değerleme kuruluşuna danışın.

İlan fiyatları istenen fiyattır, gerçekleşen satış fiyatı değildir.

---

## 7. Bulgular

1. Kahramankazan'da arsa birim fiyatı güçlü biçimde mekânsal kümelenir (Moran's I = 0,74).
2. Birim fiyatı en çok parsel büyüklüğü, emsal, D750 aksına ve ana yollara yakınlık ile kentsel yapılaşma yoğunluğu belirler; tarım alanı payı ve yükseklik fiyatı düşürür.
3. 300 ilanla, mekânsal blok CV altında en iyi genelleşen model Ridge'dir (R² 0,477; RMSE 4.685 TL/m²). Ağaç tabanlı modeller bu veri büyüklüğünde bloklar arasında aşırı uyum gösterir.
4. Belirsizlik yüksektir (MdAPE %46,9; katlar arası R² negatif). Sistem fiyatın makullüğünü aralıkla birlikte değerlendirmek için kullanılmalıdır.
5. [EKLENECEK: Karar vericiler (alıcı, değerleme uzmanı, belediye, planlamacı) için grubun çıkarımları.]

## 8. Sınırlılıklar

- Fiyatlar istenen fiyattır; pazarlık payı ve gerçekleşen satış bilinmez.
- Koordinatlar ilan haritasından elle alınmıştır; konum hassasiyeti ilana göre değişir.
- 300 gözlem ve 7 imar sınıfı; "Diğer" sınıfında tek ilan vardır.
- Izgara haritası sabit bir tarla senaryosunu gösterir.
- ESA WorldCover 2021 ve SRTM 2000 ilan döneminden eskidir.
- SHAP nedensellik göstermez.

## 9. Yeniden Üretilebilirlik

```bash
python -m pip install -r requirements.txt           # uygulama + analiz
python src/features/03_extract_raster_features.py
python src/features/04_build_feature_matrix.py
python src/features/05_moran_lisa.py
python src/models/train_evaluate.py
python src/models/predict_grid.py
python -m streamlit run app/main.py
python -m pip install -r requirements-dev.txt        # testler ve not defteri
python -m pytest -q                                  # şartname uyum testleri
```

Ham ilan temizleme (`01_clean_anonymize.py`) özel veri gerektirir; GEE/OSM katmanlarını yeniden indirmek için `requirements-prep.txt` ve GEE hesabı gerekir; indirilmiş katmanlar depoda hazırdır. Özet not defteri: `notebooks/01_sonuc_ozeti.ipynb`.

---

## 10. GitHub Commit ve Katkı Özeti

Kaynak: `git shortlog -sn --all` ve `git log --numstat` (19.12.2026, yerel `main`; teslimden önce güncelleyin).

| Git yazar adı | Commit | Eklenen / silinen satır | Commit mesajlarından başlıca katkılar |
|---|---:|---:|---|
| Lütfullah Şener | 20 | +10.378 / −1.563 | İlk veri sözleşmesi (300 anonim value_points), GEE rasterları, ortak yapılandırma, Duan smearing ve imar bazlı performans, ızgara düzeltmeleri, öznitelik katmanı yükleme ve hızlı yeniden eğitim, bellek iyileştirmeleri |
| sla163 (Sıla USTA; aşağıdaki nota bakınız) | 21 | +2.734 / −418 | 7 sayfalık Streamlit uygulaması, yasal uyarı ve altbilgi, isteğe bağlı altlık, bağımlılık sabitleme, README, lisans, CITATION.cff, Zenodo üst verisi ve DOI; şartname uyum testleri, veri sözlüğü çözünürlük sütunu, sonuç not defteri ve bu rapor taslağı |
| Arif Öztürk | 9 | +2.809 / −209 | OSM vektör katmanları, öznitelik matrisi, ilk ML modeli ve ızgara tahmini; kurulum, metodoloji, kullanım kılavuzu ve veri kaynakları belgeleri |

Satır sayıları ikili dosyaları (model, raster) içermez ve katkının büyüklüğünü tek başına ölçmez.

**Yazar eşleşmesi notu:** `sla163` git kullanıcı adıdır. Bu adla yapılan son commit'ler Sıla USTA'nın çalışma bilgisayarındaki depodan (yerel `git config user.name = sla163`) atılmıştır. `CITATION.cff` ve `.zenodo.json`'da üye adları gerçek adlarla yazılıdır. [EKLENECEK: Sıla USTA eşleşmeyi onaylasın. İstenirse gelecekteki commit'ler için `git config user.name "Sıla USTA"` ayarlanabilir; geçmiş commit'ler değiştirilmemelidir.] [EKLENECEK: İlan toplama, koordinat belirleme gibi depoya commit olarak yansımayan katkıları üye bazında yazın.]

## 11. Zenodo Arşivi

- DOI: **10.5281/zenodo.25370508**; README'de DOI rozeti vardır.
- `.zenodo.json`: üç üye yazar (creators), danışman `Supervisor` katkıcısı, açıklamada "Danışman: Dr. Öğr. Üyesi Sohaib K. M. Abujayyab", MIT lisansı.
- [EKLENECEK: Zenodo kaydının deponun **son** sürümünü (son release/tag) arşivlediğini doğrulayın. Bu taslaktan sonra yapılan commit'ler için GitHub'da yeni bir release oluşturulmalı; Zenodo yeni sürüm DOI'si üretir (kavram DOI'si sabit kalır). Rapordaki DOI'nin hangisi olduğunu belirtin.]
- [EKLENECEK: Zenodo kayıt sayfasında yazar listesinin ve danışman ifadesinin göründüğünü ekran görüntüsüyle belgeleyin.]

---

## 12. Özel Rapor Eki (Açık Depoda Yayımlanmayacak Referanslar)

> **Bu bölüm yalnızca şablondur.** Doldurulmuş hâli **yalnızca danışmana teslim edilen rapora** eklenir; GitHub'a, Zenodo'ya veya canlı uygulamaya konmaz.
> Doldurulmuş dosyayı `docs/private/OZEL_RAPOR_EKI.md` (veya `.xlsx`) olarak saklayın: `docs/private/`, `*_OZEL_EK*` ve `*.xlsx` `.gitignore` kapsamındadır.
> Satıcı adı ve telefon numarası **bu ekte de yer almaz**.

Kaynak verinin özel kopyası: `data/private/value_points_private.csv` (gitignore; `01_clean_anonymize.py` tarafından üretilir).

| point_id | İlan No | İlan URL'si | İlan sitesi | İlan tarihi | Toplama tarihi | Toplayan üye |
|---|---|---|---|---|---|---|
| P001 | [EKLENECEK] | [EKLENECEK] | [EKLENECEK] | 2026-11-25 | [EKLENECEK] | [EKLENECEK] |
| P002 | [EKLENECEK] | [EKLENECEK] | [EKLENECEK] | 2026-11-18 | [EKLENECEK] | [EKLENECEK] |
| … | … | … | … | … | … | … |
| P300 | [EKLENECEK] | [EKLENECEK] | [EKLENECEK] | [EKLENECEK] | [EKLENECEK] | [EKLENECEK] |

Kontrol listesi:

- [ ] 300 satırın tamamı dolduruldu; `point_id` değerleri `data/processed/value_points.csv` ile birebir eşleşiyor.
- [ ] Hiçbir satırda satıcı adı veya telefon yok.
- [ ] Dosya `git status` çıktısında görünmüyor (gitignore çalışıyor).
- [ ] Ek, yalnızca teslim edilen PDF/Word raporuna eklendi.
