import os
import sys
import threading
import subprocess
import shutil
import queue
from tkinter import filedialog, StringVar, IntVar, DoubleVar, Text, END
import tkinter as tk
from ttkbootstrap import Style
from ttkbootstrap.constants import *
from ttkbootstrap.widgets import Button, Entry, Label, Frame, Progressbar, Combobox, Checkbutton

# --------- Yardımcılar ---------
def has_ffmpeg():
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None

def quote(p):
    return f'"{p}"' if " " in p else p

# --------- FFmpeg Komut Üretici ---------
def build_ffmpeg_cmd(input_video, logo_path, output_path, position, margin, scale_pct, opacity, crf, preset, copy_audio):
    """
    position: 'Sol Üst', 'Sağ Üst', 'Sol Alt', 'Sağ Alt', 'Orta'
    margin: px (int)
    scale_pct: 0.0-1.0 (logo yüksekliği = video yüksekliği * scale_pct)
    opacity: 0.0-1.0 (logo şeffaflığı)
    """
    # Overlay koordinatları
    M = margin
    if position == "Sol Üst":
        x = f"{M}"
        y = f"{M}"
    elif position == "Sağ Üst":
        x = f"main_w-w-{M}"
        y = f"{M}"
    elif position == "Sol Alt":
        x = f"{M}"
        y = f"main_h-h-{M}"
    elif position == "Sağ Alt":
        x = f"main_w-w-{M}"
        y = f"main_h-h-{M}"
    else:  # Orta
        x = f"(main_w-w)/2"
        y = f"(main_h-h)/2"

    # filter_complex:
    # 1) Logoyu referans video yüksekliğinin scale_pct oranında ölçekle
    # 2) Saydamlık uygula
    # 3) Overlay ile konumlandır
    # Not: scale2ref ile [wm][base] üretiyoruz; base = [0:v]
    filter_complex = (
        f"[1:v][0:v]scale2ref=h=ih*{scale_pct}:w=oh*mdar[wm][base];"
        f"[wm]format=rgba,colorchannelmixer=aa={opacity}[wm2];"
        f"[base][wm2]overlay=x={x}:y={y}:eval=init"
    )

    cmd = [
        "ffmpeg", "-y",
        "-i", input_video,
        "-i", logo_path,
        "-filter_complex", filter_complex,
        "-map", "0:a?",  # varsa sesi al
        "-map", "[vout]?"]  # güvenlik; ama overlay zaten ana video üzerinde çalışıyor
    # Not: Bazı ffmpeg sürümlerinde [vout] çıkışı gerekmiyorsa map edilmez.
    # Overlay çıktısı varsayılan video çıkışı olduğundan map belirtmesek de olur.
    # Daha sade kullanım:
    cmd = [
        "ffmpeg", "-y",
        "-i", input_video,
        "-i", logo_path,
        "-filter_complex", filter_complex,
    ]

    # Video codec/kalite
    cmd += ["-c:v", "libx264", "-crf", str(crf), "-preset", preset]

    # Ses
    if copy_audio:
        cmd += ["-c:a", "copy"]
    else:
        cmd += ["-c:a", "aac", "-b:a", "192k"]

    cmd += ["-movflags", "+faststart", output_path]
    return cmd

# --------- GUI ---------
class WatermarkApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Toplu Video Logo Ekleme – Metro UI")
        self.root.geometry("900x620")
        self.style = Style(theme="flatly")  # modern/metro hissiyatı
        self.queue = queue.Queue()

        # Değişkenler
        self.video_list = []
        self.logo_path = StringVar()
        self.output_dir = StringVar()
        self.position = StringVar(value="Sağ Alt")
        self.margin = IntVar(value=24)
        self.scale_pct = DoubleVar(value=0.12)  # videonun yüksekliğinin %12'si
        self.opacity = DoubleVar(value=0.90)    # %90 görünürlük
        self.crf = IntVar(value=18)
        self.preset = StringVar(value="medium")
        self.copy_audio = IntVar(value=1)
        self.running = False
        self.stop_flag = False

        self.build_ui()
        if not has_ffmpeg():
            self.log("UYARI: FFmpeg / FFprobe bulunamadı. Lütfen kurup PATH'e ekleyin.")

    def build_ui(self):
        # Üst başlık
        header = Frame(self.root, padding=15)
        header.pack(fill=X)
        Label(header, text="Toplu Video Logo Ekleme", bootstyle="primary", font="-size 16 -weight bold").pack(side=LEFT)
        Button(header, text="FFmpeg İndir (Yardım)", bootstyle="info-outline", command=self.ffmpeg_help).pack(side=RIGHT, padx=5)

        # Seçim alanları
        main = Frame(self.root, padding=15)
        main.pack(fill=BOTH, expand=YES)

        # Sol panel (dosyalar)
        left = Frame(main)
        left.pack(side=LEFT, fill=Y, padx=(0,10))

        Label(left, text="Videolar", bootstyle="secondary").pack(anchor="w")
        self.video_box = Text(left, width=48, height=18)
        self.video_box.pack(fill=Y)
        btnrow = Frame(left)
        btnrow.pack(fill=X, pady=6)
        Button(btnrow, text="Videoları Ekle", bootstyle="primary", command=self.add_videos).pack(side=LEFT, padx=4)
        Button(btnrow, text="Listeyi Temizle", bootstyle="secondary", command=self.clear_videos).pack(side=LEFT, padx=4)

        # Sağ panel (ayarlar)
        right = Frame(main)
        right.pack(side=LEFT, fill=BOTH, expand=YES)

        # Logo ve Çıktı
        row1 = Frame(right)
        row1.pack(fill=X, pady=4)
        Label(row1, text="Logo:", width=14).pack(side=LEFT)
        Entry(row1, textvariable=self.logo_path).pack(side=LEFT, fill=X, expand=YES, padx=4)
        Button(row1, text="Seç", command=self.pick_logo, bootstyle="primary").pack(side=LEFT)

        row2 = Frame(right)
        row2.pack(fill=X, pady=4)
        Label(row2, text="Çıktı Klasörü:", width=14).pack(side=LEFT)
        Entry(row2, textvariable=self.output_dir).pack(side=LEFT, fill=X, expand=YES, padx=4)
        Button(row2, text="Seç", command=self.pick_output, bootstyle="primary").pack(side=LEFT)

        # Konum / margin / ölçek / opaklık
        grid = Frame(right)
        grid.pack(fill=X, pady=8)
        Label(grid, text="Konum:", width=14).grid(row=0, column=0, sticky="w")
        Combobox(grid, values=["Sol Üst","Sağ Üst","Sol Alt","Sağ Alt","Orta"],
                 textvariable=self.position, state="readonly", width=14).grid(row=0, column=1, sticky="w")

        Label(grid, text="Kenar Boşluğu (px):", width=18).grid(row=0, column=2, sticky="w", padx=(12,0))
        Entry(grid, textvariable=self.margin, width=10).grid(row=0, column=3, sticky="w")

        Label(grid, text="Logo Ölçeği (0.05–0.35):", width=18).grid(row=1, column=0, sticky="w", pady=4)
        Entry(grid, textvariable=self.scale_pct, width=10).grid(row=1, column=1, sticky="w", pady=4)

        Label(grid, text="Saydamlık (0.1–1.0):", width=18).grid(row=1, column=2, sticky="w", padx=(12,0))
        Entry(grid, textvariable=self.opacity, width=10).grid(row=1, column=3, sticky="w")

        # Kalite
        row3 = Frame(right)
        row3.pack(fill=X, pady=8)
        Label(row3, text="CRF (0-30):", width=14).pack(side=LEFT)
        Entry(row3, textvariable=self.crf, width=8).pack(side=LEFT)
        Label(row3, text="Preset:", width=10).pack(side=LEFT, padx=(12,0))
        Combobox(row3, values=["ultrafast","superfast","veryfast","faster","fast","medium","slow","slower","veryslow"],
                 textvariable=self.preset, state="readonly", width=12).pack(side=LEFT)
        Checkbutton(row3, text="Sesi Kopyala (Kalite kaybı yok)", variable=self.copy_audio, bootstyle="success-round-toggle").pack(side=LEFT, padx=12)

        # Başlat / Durdur
        action = Frame(right)
        action.pack(fill=X, pady=10)
        self.start_btn = Button(action, text="Başlat", bootstyle="success", command=self.start)
        self.start_btn.pack(side=LEFT, padx=4)
        self.stop_btn = Button(action, text="Durdur", bootstyle="danger-outline", command=self.stop, state=DISABLED)
        self.stop_btn.pack(side=LEFT, padx=4)

        # Progress + Log
        self.progress = Progressbar(right, bootstyle="info-striped", mode="determinate")
        self.progress.pack(fill=X, pady=(8,4))
        Label(right, text="Kayıt / Log:", bootstyle="secondary").pack(anchor="w")
        self.log_box = Text(right, height=10)
        self.log_box.pack(fill=BOTH, expand=YES)

        # Zemin butonu (sabit) – metro his
        bottom = Frame(self.root, padding=(15,10))
        bottom.pack(fill=X)
        Button(bottom, text="Ayarları Varsayılana Sıfırla", bootstyle="secondary-outline", command=self.reset_defaults).pack(side=LEFT)

        self.root.after(100, self.process_queue)

    def log(self, text):
        self.log_box.insert(END, text + "\n")
        self.log_box.see(END)
        self.root.update_idletasks()

    def process_queue(self):
        try:
            while True:
                msg = self.queue.get_nowait()
                self.log(msg)
        except queue.Empty:
            pass
        finally:
            self.root.after(100, self.process_queue)

    # ---- Callbacks ----
    def add_videos(self):
        files = filedialog.askopenfilenames(title="Videoları Seçin",
                                            filetypes=[("Video Dosyaları","*.mp4 *.mov *.mkv *.avi *.m4v *.webm"), ("Tümü","*.*")])
        if files:
            for f in files:
                if f not in self.video_list:
                    self.video_list.append(f)
                    self.video_box.insert(END, f + "\n")

    def clear_videos(self):
        self.video_list.clear()
        self.video_box.delete("1.0", END)

    def pick_logo(self):
        f = filedialog.askopenfilename(title="Logo Seç",
                                       filetypes=[("Resim Dosyaları","*.png *.webp *.jpg *.jpeg *.bmp"), ("Tümü","*.*")])
        if f:
            self.logo_path.set(f)

    def pick_output(self):
        d = filedialog.askdirectory(title="Çıktı Klasörü Seç")
        if d:
            self.output_dir.set(d)

    def reset_defaults(self):
        self.position.set("Sağ Alt")
        self.margin.set(24)
        self.scale_pct.set(0.12)
        self.opacity.set(0.90)
        self.crf.set(18)
        self.preset.set("medium")
        self.copy_audio.set(1)
        self.log("Ayarlar varsayılana döndürüldü.")

    def ffmpeg_help(self):
        self.log("FFmpeg gerekli. İndir: https://ffmpeg.org/ ve sistem PATH'ine ekleyin.")
        self.log("Windows için: ffmpeg.exe ve ffprobe.exe içeren bin klasörünün yolunu Ortam Değişkenlerine ekleyin.")

    def start(self):
        if self.running:
            return
        if not self.video_list:
            self.log("Lütfen en az bir video seçin.")
            return
        if not self.logo_path.get():
            self.log("Lütfen logo dosyası seçin (PNG önerilir).")
            return
        if not self.output_dir.get():
            self.log("Lütfen bir çıktı klasörü seçin.")
            return
        if not has_ffmpeg():
            self.log("FFmpeg bulunamadı. Lütfen kurun ve PATH'e ekleyin.")
            return

        # Parametre kontrolleri
        try:
            sp = float(self.scale_pct.get())
            if not (0.05 <= sp <= 0.35):
                self.log("Logo Ölçeği 0.05 ile 0.35 arasında olmalı (ör. 0.12).")
                return
            op = float(self.opacity.get())
            if not (0.1 <= op <= 1.0):
                self.log("Saydamlık 0.1 ile 1.0 arasında olmalı (ör. 0.9).")
                return
            crf_val = int(self.crf.get())
            if not (0 <= crf_val <= 30):
                self.log("CRF 0-30 aralığında olmalı (0 = kayıpsız, dosya büyür). Öneri: 18.")
                return
        except Exception as e:
            self.log(f"Girdi hatası: {e}")
            return

        self.progress.configure(maximum=len(self.video_list), value=0)
        self.running = True
        self.stop_flag = False
        self.start_btn.configure(state=DISABLED)
        self.stop_btn.configure(state=NORMAL)
        t = threading.Thread(target=self.worker, daemon=True)
        t.start()

    def stop(self):
        if self.running:
            self.stop_flag = True
            self.log("Durdurma isteği alındı; mevcut iş bittikten sonra duracak.")

    def worker(self):
        total = len(self.video_list)
        done = 0
        for vid in self.video_list:
            if self.stop_flag:
                break
            base = os.path.basename(vid)
            name, ext = os.path.splitext(base)
            out = os.path.join(self.output_dir.get(), f"{name}_wm{ext}")

            try:
                cmd = build_ffmpeg_cmd(
                    input_video=vid,
                    logo_path=self.logo_path.get(),
                    output_path=out,
                    position=self.position.get(),
                    margin=int(self.margin.get()),
                    scale_pct=float(self.scale_pct.get()),
                    opacity=float(self.opacity.get()),
                    crf=int(self.crf.get()),
                    preset=self.preset.get(),
                    copy_audio=bool(self.copy_audio.get()),
                )
                self.queue.put(f"İşleniyor: {base}")
                # FFmpeg çalıştır
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
                for line in proc.stdout:
                    if "frame=" in line or "time=" in line:
                        # Çok ayrıntı log basmamak için filtreleyebilirdik; temel geçiş:
                        pass
                ret = proc.wait()
                if ret == 0 and os.path.exists(out):
                    self.queue.put(f"Tamamlandı: {out}")
                else:
                    self.queue.put(f"HATA: {base} işlenemedi (kod {ret}).")

            except Exception as e:
                self.queue.put(f"Hata: {e}")

            done += 1
            self.progress.configure(value=done)

        self.queue.put("Bitti." if not self.stop_flag else "Kullanıcı tarafından durduruldu.")
        self.running = False
        self.start_btn.configure(state=NORMAL)
        self.stop_btn.configure(state=DISABLED)

# --------- Çalıştır ---------
if __name__ == "__main__":
    root = tk.Tk()
    app = WatermarkApp(root)
    root.mainloop()
