# Metro Video Watermarker 🎬🖼️

Toplu halde videolara **logo (filigran) ekleyen**, modern **Metro/Flat UI** görünümlü, **FFmpeg** tabanlı bir masaüstü uygulaması.  
Seçtiğin bir logoyu videoların **sağ alt, sol üst, sağ üst, sol alt veya orta** konumuna; **kenar boşluğu, saydamlık ve ölçek** ayarlarıyla hızlıca ekler.  
Python + Tkinter + ttkbootstrap ile geliştirilmiştir.

👉 GitHub Repo: https://github.com/ebubekirbastama/metro-video-watermarker

---

## ✨ Özellikler

- 🗂️ Toplu işleme (birden çok video)  
- 🧭 Esnek konumlandırma: Sol Üst / Sağ Üst / Sol Alt / Sağ Alt / Orta  
- ↔️ Kenar boşluğu (px)  
- 📐 Dinamik ölçekleme (logo yüksekliği = video yüksekliği * % oranı)  
- 🌫️ Saydamlık (0.1–1.0)  
- 🎚️ Kalite kontrolü (CRF 0–30, preset seçenekleri)  
- 🔊 Ses kopyalama (kalite kaybı olmadan)  
- 🚦 İlerleme çubuğu + log penceresi  
- 🧩 FFmpeg entegrasyonu (hızlı ve güvenilir)

---

## 🔧 Kurulum

1. Python 3.9+ kur (Windows için PATH’e eklemeyi unutma).  
2. FFmpeg kur ve PATH’e ekle:  
   - Windows: ffmpeg.org’dan indir → `bin` klasörünü PATH’e ekle  
   - macOS: `brew install ffmpeg`  
   - Linux: `sudo apt install ffmpeg`  
   Test: `ffmpeg -version` ve `ffprobe -version`

3. Repo’yu indir:
   ```
   git clone https://github.com/ebubekirbastama/metro-video-watermarker.git
   cd metro-video-watermarker
   ```

4. Sanal ortam (önerilir):
   ```
   python -m venv .venv
   .venv\Scripts\activate     # Windows
   source .venv/bin/activate  # macOS/Linux
   ```

5. Bağımlılıkları yükle:
   ```
   pip install -r requirements.txt
   ```

> requirements.txt içeriği:
```
ttkbootstrap>=1.10.1
```

Linux için ayrıca gerekirse:
```
sudo apt install python3-tk
```

---

## 🚀 Çalıştırma

```
python watermark_gui.py
```

---

## 🧭 Kullanım

1. Videoları ekle  
2. Logo seç (PNG önerilir)  
3. Çıktı klasörünü seç  
4. Konum, margin, ölçek, opaklık ayarlarını yap  
5. CRF ve preset ayarla  
6. İstersen sesi kopyala  
7. Başlat → işlemler başlar, log ekranından takip edebilirsin  

Çıkış dosyaları: `orijinalAd_wm.mp4`  

---

## 🩺 Sorun Giderme

- **FFmpeg bulunamadı** → PATH eklemesini kontrol et  
- **Çıkış dosyası oluşmuyor** → dosya adında boşluk/özel karakter kullanma, logo formatını PNG yap  
- **Performans yavaş** → preset’i `faster`, CRF’i 20–22 yap  
- **Ses uzun sürüyor** → sesi kopyala seçeneğini aç  

---

## 📜 Lisans

MIT License

---

## 🙏 Teşekkür

- FFmpeg  
- ttkbootstrap
