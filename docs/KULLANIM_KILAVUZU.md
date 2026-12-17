
# Kullanım Kılavuzu

Bu doküman, Kahramankazan Arsa Değerleme ve Karar Destek Sistemi'nin kullanıcı arayüzünü ve temel işlevlerini açıklamaktadır.

## 1. Uygulamaya Erişim

Uygulamaya herhangi bir kurulum gerektirmeden aşağıdaki bağlantı üzerinden erişilebilir:

https://kahramankazan-land-valuation-dss.streamlit.app/

Uygulamanın yerel bilgisayarda çalıştırılması için KURULUM.md dosyası incelenebilir.

## 2. Uygulama Arayüzü

Uygulama yedi temel modülden oluşmaktadır. Kullanıcılar navigasyon menüsü üzerinden ilgili modüllere erişebilir.

## 3. Değer ve Endeks Haritası

Bu modül, Kahramankazan ilçesindeki tahmini arazi değerlerinin mekânsal dağılımını incelemek amacıyla kullanılmaktadır.

Kullanıcılar:

- Tahmini birim fiyatların mekânsal dağılımını inceleyebilir.
- Bölgeler arasındaki göreli fiyat farklılıklarını karşılaştırabilir.
- Harita üzerinde grid tabanlı değerleme sonuçlarını görüntüleyebilir.
- Seçili grid tahminlerini CSV formatında indirebilir.

Fiyat endeksinin 100 olması referans medyan değeri ifade etmektedir. 100 üzerindeki değerler referans değerin üzerinde, 100 altındaki değerler ise referans değerin altında kalan bölgeleri göstermektedir.

## 4. Parsel Değerleme ve Fiyat Kontrolü

Bu modül, belirli bir konumdaki parselin tahmini değerini hesaplamak ve ilan fiyatını model tahminiyle karşılaştırmak amacıyla kullanılmaktadır.

### Kullanım Adımları

1. Parselin konumunu belirleyin.
2. Haritadan konum seçme, mevcut ilan noktası seçme veya koordinat girme yöntemlerinden birini kullanın.
3. Parselin ilgili özelliklerini girin.
4. Model tarafından hesaplanan tahmini fiyatı inceleyin.
5. Mevcut ilan fiyatını tahmini değer ile karşılaştırın.
6. İhtiyaç duyulması halinde sonucu CSV formatında indirin.

Tahmin sonuçları, parselin konumsal ve fiziksel özellikleri dikkate alınarak hesaplanmaktadır.

## 5. Model Performansı ve SHAP

Bu modül, makine öğrenmesi modellerinin performansını ve tahminlerin açıklanabilirliğini incelemek amacıyla kullanılmaktadır.

Kullanıcılar:

- Aktif model sürümünü görüntüleyebilir.
- Model performans metriklerini inceleyebilir.
- Farklı regresyon modellerinin sonuçlarını karşılaştırabilir.
- SHAP analizleri üzerinden özniteliklerin tahminlere olan etkisini değerlendirebilir.
- Model karşılaştırma tablosunu CSV formatında indirebilir.

Performans metrikleri değerlendirilirken R² değerinin yüksek, hata metriklerinin ise düşük olması genel olarak tercih edilmektedir.

## 6. Veri ve Metodoloji

Bu modül, sistemin veri kaynakları ve değerleme yaklaşımı hakkında bilgi sunmaktadır.

Modül kapsamında veri hazırlama, coğrafi veri kullanımı, mekânsal analiz ve makine öğrenmesi süreçlerine ilişkin bilgiler incelenebilir.

Daha ayrıntılı teknik açıklamalar için METODOLOJI.md dosyasına başvurulabilir.

## 7. İlan Arama ve Filtreleme

Bu modül, kullanıcıların belirli kriterlere uygun ilanları incelemesini sağlamaktadır.

### Filtreleme Seçenekleri

- Azami bütçe
- Parsel alanı
- İmar durumu
- Değer sınıfı

Değer sınıfları:

| Sınıf | Açıklama |
|---|---|
| Ucuz | Modelin fiyat değerlendirmesine göre düşük fiyatlı ilan |
| Makul | Modelin fiyat değerlendirmesine göre uygun fiyatlı ilan |
| Pahalı | Modelin fiyat değerlendirmesine göre yüksek fiyatlı ilan |

Bu sınıflandırma, ilan fiyatının model tahminleriyle karşılaştırılmasına dayanmaktadır.

Filtrelenen ilanlar harita ve liste üzerinden incelenebilir. Elde edilen sonuçlar CSV formatında indirilebilir.

## 8. What-If Senaryoları

Bu modül, parsel özelliklerinde veya çevresel koşullarda meydana gelebilecek varsayımsal değişikliklerin tahmini arazi değerleri üzerindeki etkisini incelemek amacıyla geliştirilmiştir.

### Desteklenen Senaryolar

| Senaryo | Açıklama |
|---|---|
| Emsal (KAKS) artışı | Yapılaşma hakkındaki değişimin tahmini fiyata etkisi |
| Yeni metro veya durak | Ulaşım erişilebilirliğindeki değişimin tahmini etkisi |
| Yeni park | Yeşil alan erişilebilirliğindeki değişimin tahmini etkisi |

Kullanıcılar ilgili senaryoyu seçerek gerekli parametreleri belirleyebilir ve tahmini fiyat değişimlerini inceleyebilir.

Senaryo sonuçları CSV formatında dışa aktarılabilir.

Senaryo analizleri model tabanlı varsayımsal tahminlerdir ve gelecekte gerçekleşecek fiyat değişimlerini garanti etmez.

## 9. Veri Yükleme ve Yeniden Eğitim

Bu modül, sistemin yeni verilerle güncellenebilmesini sağlamaktadır.

### Kullanım Adımları

1. İlan veya öznitelik veri şablonunu indirin.
2. Yeni verileri ilgili şablona uygun şekilde hazırlayın.
3. CSV veya GeoJSON formatındaki dosyayı yükleyin.
4. Öznitelik verisi yükleniyorsa ilgili coğrafi katmanı seçin.
5. Uygun model eğitim modunu belirleyin.
6. Modeli güncelleme ve yeniden eğitim işlemini başlatın.
7. Eğitim tamamlandıktan sonra yeni model çıktılarını inceleyin.

Yeni grid tahminleri CSV formatında indirilebilir.

Model eğitiminin süresi, veri miktarına, seçilen eğitim moduna ve mevcut donanım kaynaklarına bağlı olarak değişebilir.

Veri yükleme işlemlerinde kişisel bilgiler ve paylaşım izni bulunmayan ham ilan verileri kullanılmamalıdır.

## 10. Sonuçların Dışa Aktarılması

Uygulamanın ilgili modüllerinde aşağıdaki çıktılar CSV formatında indirilebilmektedir:

- Grid tabanlı değerleme sonuçları
- Parsel değerleme sonuçları
- Model karşılaştırma sonuçları
- Filtrelenmiş ilan listeleri
- Senaryo analizi sonuçları
- Yeni modelin grid tahminleri

İndirilen dosyalar elektronik tablo uygulamalarında veya diğer veri analiz araçlarında incelenebilir.

## 11. Sonuçların Yorumlanması

Sistem, coğrafi bilgi sistemleri ve makine öğrenmesi yöntemlerini bir araya getiren akademik bir karar destek uygulamasıdır.

Üretilen fiyat tahminleri, mekânsal analizler ve senaryo sonuçları kullanıcıların değerlendirme süreçlerini desteklemek amacıyla sunulmaktadır.

Uygulama resmi taşınmaz değerleme veya ekspertiz raporu yerine geçmemektedir.
