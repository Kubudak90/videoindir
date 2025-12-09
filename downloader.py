import customtkinter as ctk
from tkinter import filedialog, messagebox
import yt_dlp
import threading
import os
import imageio_ffmpeg

# Tema ayarları
ctk.set_appearance_mode("Dark")  # Modes: "System" (standard), "Dark", "Light"
ctk.set_default_color_theme("blue")  # Themes: "blue" (standard), "green", "dark-blue"

class YouTubeDownloaderApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Video İndirici (YouTube, Instagram, TikTok vb.)")
        self.geometry("700x550")
        self.resizable(False, False)

        # Grid layout konfigürasyonu
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure((0, 1, 2, 3, 4, 5), weight=1)

        # Başlık
        self.header_label = ctk.CTkLabel(self, text="Video İndirici", font=ctk.CTkFont(size=24, weight="bold"))
        self.header_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        # URL Girişi
        self.url_frame = ctk.CTkFrame(self)
        self.url_frame.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        self.url_frame.grid_columnconfigure(0, weight=1)

        self.url_entry = ctk.CTkEntry(self.url_frame, placeholder_text="Video URL'sini buraya yapıştırın...")
        self.url_entry.grid(row=0, column=0, padx=(20, 10), pady=20, sticky="ew")

        self.fetch_button = ctk.CTkButton(self.url_frame, text="Bilgileri Getir", command=self.start_fetch_info_thread, width=120)
        self.fetch_button.grid(row=0, column=1, padx=(0, 20), pady=20)

        # Ayarlar Frame (Çözünürlük ve Klasör)
        self.settings_frame = ctk.CTkFrame(self)
        self.settings_frame.grid(row=2, column=0, padx=20, pady=10, sticky="ew")
        self.settings_frame.grid_columnconfigure(1, weight=1)

        # Çözünürlük Seçimi
        self.format_label = ctk.CTkLabel(self.settings_frame, text="Kalite:")
        self.format_label.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")
        
        self.format_combobox = ctk.CTkComboBox(self.settings_frame, values=["Önce URL girin"], state="readonly", width=300)
        self.format_combobox.grid(row=0, column=1, padx=20, pady=(20, 10), sticky="ew")
        self.formats_data = {}

        # Klasör Seçimi
        self.folder_label = ctk.CTkLabel(self.settings_frame, text="Kayıt Yeri:")
        self.folder_label.grid(row=1, column=0, padx=20, pady=(10, 20), sticky="w")

        self.folder_path = ctk.StringVar(value=os.getcwd())
        self.folder_entry = ctk.CTkEntry(self.settings_frame, textvariable=self.folder_path, state="readonly")
        self.folder_entry.grid(row=1, column=1, padx=(20, 10), pady=(10, 20), sticky="ew")
        
        self.browse_button = ctk.CTkButton(self.settings_frame, text="Gözat", command=self.browse_folder, width=80)
        self.browse_button.grid(row=1, column=2, padx=(0, 20), pady=(10, 20))

        # İndirme Butonu ve İlerleme
        self.action_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.action_frame.grid(row=3, column=0, padx=20, pady=10, sticky="ew")
        self.action_frame.grid_columnconfigure(0, weight=1)

        self.download_button = ctk.CTkButton(self.action_frame, text="İNDİR", command=self.start_download_thread, height=50, font=ctk.CTkFont(size=16, weight="bold"), state="disabled")
        self.download_button.grid(row=0, column=0, padx=20, pady=10, sticky="ew")

        self.progress_bar = ctk.CTkProgressBar(self.action_frame)
        self.progress_bar.grid(row=1, column=0, padx=20, pady=(10, 5), sticky="ew")
        self.progress_bar.set(0)

        self.status_label = ctk.CTkLabel(self.action_frame, text="Hazır", text_color="gray")
        self.status_label.grid(row=2, column=0, padx=20, pady=5)

        # FFmpeg yolu
        try:
            self.ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
            print(f"FFmpeg bulundu: {self.ffmpeg_path}")
        except Exception as e:
            self.ffmpeg_path = None
            messagebox.showwarning("Uyarı", "FFmpeg bulunamadı. Yüksek kaliteli indirmeler birleştirilemeyebilir.")

    def browse_folder(self):
        folder_selected = filedialog.askdirectory()
        if folder_selected:
            self.folder_path.set(folder_selected)

    def start_fetch_info_thread(self):
        url = self.url_entry.get()
        if not url:
            messagebox.showerror("Hata", "Lütfen bir URL girin.")
            return
        
        self.fetch_button.configure(state="disabled")
        self.status_label.configure(text="Video bilgileri alınıyor...", text_color="orange")
        self.format_combobox.set('Yükleniyor...')
        self.formats_data = {}
        
        thread = threading.Thread(target=self.fetch_info, args=(url,))
        thread.start()

    def fetch_info(self, url):
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
        }
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                formats = info.get('formats', [])
                
                # Formatları filtrele ve düzenle
                unique_formats = []
                seen_resolutions = set()
                
                # En iyiden en kötüye sırala
                formats.sort(key=lambda x: (x.get('height') or 0, x.get('tbr') or 0), reverse=True)

                for f in formats:
                    if f.get('vcodec') != 'none':
                        resolution = f.get('resolution') or f"{f.get('width')}x{f.get('height')}"
                        ext = f.get('ext')
                        note = f.get('format_note', '')
                        filesize = f.get('filesize_approx') or f.get('filesize')
                        
                        size_str = f"{filesize / 1024 / 1024:.1f} MB" if filesize else "Bilinmiyor"
                        
                        display_str = f"{resolution} ({ext}) - {note} - {size_str}"
                        format_id = f['format_id']
                        
                        if resolution not in seen_resolutions or 'premium' in note.lower():
                             unique_formats.append((display_str, format_id))
                             # seen_resolutions.add(resolution)

                # Ses seçenekleri
                unique_formats.append(("Sadece Ses (MP3 - En İyi)", "bestaudio/best"))

                self.after(0, lambda: self.update_combobox(unique_formats))
                self.after(0, lambda: self.status_label.configure(text="Bilgiler alındı. Format seçin.", text_color="green"))

        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Hata", f"Bilgi alma hatası: {str(e)}"))
            self.after(0, lambda: self.status_label.configure(text="Hata oluştu", text_color="red"))
            self.after(0, lambda: self.fetch_button.configure(state="normal"))
            self.after(0, lambda: self.format_combobox.set('Hata'))

    def update_combobox(self, formats_list):
        values = [f[0] for f in formats_list]
        self.format_combobox.configure(values=values)
        if values:
            self.format_combobox.set(values[0])
            self.download_button.configure(state="normal")
        
        self.formats_data = {f[0]: f[1] for f in formats_list}
        self.fetch_button.configure(state="normal")

    def start_download_thread(self):
        url = self.url_entry.get()
        selected_text = self.format_combobox.get()
        
        if not url or not selected_text or selected_text == "Önce URL girin":
            return
            
        format_id = self.formats_data.get(selected_text)
        
        self.download_button.configure(state="disabled")
        self.fetch_button.configure(state="disabled")
        self.status_label.configure(text="İndiriliyor...", text_color="orange")
        self.progress_bar.set(0)
        
        thread = threading.Thread(target=self.download_video, args=(url, format_id))
        thread.start()

    def progress_hook(self, d):
        if d['status'] == 'downloading':
            try:
                p = d.get('_percent_str', '0%').replace('%', '')
                progress = float(p) / 100
                self.progress_bar.set(progress)
                self.status_label.configure(text=f"İndiriliyor: {d.get('_percent_str', '0%')} - {d.get('_eta_str', '')} kaldı")
            except ValueError:
                pass
        elif d['status'] == 'finished':
            self.status_label.configure(text="İndirme bitti, birleştiriliyor...", text_color="blue")
            self.progress_bar.set(1)

    def download_video(self, url, format_id):
        ydl_opts = {
            'outtmpl': os.path.join(self.folder_path.get(), '%(title)s.%(ext)s'),
            'progress_hooks': [self.progress_hook],
            'noplaylist': True,
            'ffmpeg_location': self.ffmpeg_path,
        }

        if format_id == "bestaudio/best":
             ydl_opts['format'] = "bestaudio/best"
             ydl_opts['postprocessors'] = [{
                 'key': 'FFmpegExtractAudio',
                 'preferredcodec': 'mp3',
                 'preferredquality': '192',
             }]
        else:
            ydl_opts['format'] = f"{format_id}+bestaudio/best"
            ydl_opts['merge_output_format'] = 'mp4'

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            
            self.after(0, lambda: messagebox.showinfo("Başarılı", "İndirme tamamlandı!"))
            self.after(0, lambda: self.status_label.configure(text="Tamamlandı", text_color="green"))
            
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Hata", f"İndirme hatası: {str(e)}"))
            self.after(0, lambda: self.status_label.configure(text="Hata oluştu", text_color="red"))
        
        finally:
            self.after(0, lambda: self.download_button.configure(state="normal"))
            self.after(0, lambda: self.fetch_button.configure(state="normal"))

if __name__ == "__main__":
    app = YouTubeDownloaderApp()
    app.mainloop()
