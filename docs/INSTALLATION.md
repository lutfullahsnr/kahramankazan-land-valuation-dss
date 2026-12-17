
# Kurulum ve Çalıştırma Rehberi

Bu doküman, Kahramankazan Arsa Değerleme ve Karar Destek Sistemi'nin yerel bilgisayarda kurulması ve çalıştırılması için gerekli adımları açıklamaktadır.

## 1. Sistem Gereksinimleri

- Python 3.14.3 
- Git veya GitHub Desktop
- Windows, Linux veya macOS
- Bağımlılıkların kurulması için internet bağlantısı

## 2. Projenin İndirilmesi

GitHub Desktop üzerinden File > Clone Repository seçeneği kullanılarak aşağıdaki depo klonlanabilir:

https://github.com/lutfullahsnr/kahramankazan-land-valuation-dss

Alternatif olarak terminal üzerinden:

```bash
git clone https://github.com/lutfullahsnr/kahramankazan-land-valuation-dss.git
cd kahramankazan-land-valuation-dss
```

## 3. Sanal Ortam Oluşturulması

Projenin ana dizininde aşağıdaki komut çalıştırılır:

```bash
python -m venv .venv
```

### Windows (PowerShell)

```powershell
.\.venv\Scripts\Activate.ps1
```

### Windows (CMD)

```cmd
.venv\Scripts\activate.bat
```

### Linux / macOS

```bash
source .venv/bin/activate
```

## 4. Bağımlılıkların Kurulması

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Veri toplama ve ön hazırlık işlemleri gerçekleştirilecekse Earth Engine API, OSMnx ve Requests kütüphanelerinin de kurulması gerekir.

```bash
python -m pip install earthengine-api osmnx requests
```

Yalnızca mevcut web uygulamasını çalıştırmak için bu ek kütüphanelerin kurulması gerekli değildir.

## 5. Uygulamanın Başlatılması

Projenin ana dizininde aşağıdaki komut çalıştırılır:

```bash
python -m streamlit run app/main.py
```

Uygulama varsayılan olarak aşağıdaki adreste açılır:

http://localhost:8501

## 6. Veri ve Model Dosyaları

Uygulamanın tam işlevsellikle çalışabilmesi için aşağıdaki dizinlerin korunması gerekir:

| Dizin | İçerik |
|---|---|
| config/ | Proje yapılandırmaları |
| data/processed/ | İşlenmiş parsel verileri |
| data/raw_layers/ | Raster ve vektör katmanları |
| data/grid/ | Mekânsal tahmin sonuçları |
| models/ | Eğitilmiş modeller ve model çıktıları |
| src/ | Veri işleme ve modelleme kaynak kodları |

Mevcut eğitilmiş model dosyaları kullanılarak uygulama çalıştırılabilir. İlk kullanımda modelin yeniden eğitilmesi zorunlu değildir.

## 7. Model Sürümü Uyumluluğu

Eğitilmiş modeller scikit-learn 1.9.1 kullanılarak kaydedilmiştir.

Model dosyalarının doğru yüklenebilmesi için requirements.txt içerisinde belirtilen kütüphane sürümlerinin korunması önerilir.

Model yüklenemediğinde uygulama IDW tabanlı DEMO moduna geçebilir. Bu durumda gösterilen sonuçlar eğitilmiş makine öğrenmesi modelinin sonuçları değildir.

## 8. Yaygın Sorunlar ve Çözümleri

### Python komutu bulunamıyor

Python kurulumunu ve PATH ortam değişkenini kontrol edin.

### ModuleNotFoundError hatası

Sanal ortamın etkin olduğunu kontrol edin ve bağımlılıkları yeniden yükleyin.

```bash
python -m pip install -r requirements.txt
```

### Model yüklenemiyor

Model dosyalarının mevcut olduğunu ve scikit-learn sürümünün requirements.txt ile uyumlu olduğunu kontrol edin.

### Veri katmanları yüklenemiyor

Data dizinindeki dosyaların eksiksiz olduğunu ve config/paths.yaml içerisinde tanımlanan dosya yollarını kontrol edin.

### 8501 portu kullanımda

Uygulamayı farklı bir port üzerinden başlatın:

```bash
python -m streamlit run app/main.py --server.port 8502
```

## 9. Çevrimiçi Kullanım

Yerel kurulum yapmak istemeyen kullanıcılar, Streamlit Community Cloud üzerinde barındırılan uygulamaya aşağıdaki bağlantıdan erişebilir:

https://kahramankazan-land-valuation-dss.streamlit.app/
