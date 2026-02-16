import os
import sys
import threading
import requests
import webbrowser
from io import BytesIO
import customtkinter as ctk
from tkinter import messagebox, filedialog
from PIL import Image
import yt_dlp

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

def get_resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

def start_modern_app():
    app = ctk.CTk()
    app.title("YouTube Downloader")
    app.geometry("700x750")

    main_frame = ctk.CTkFrame(master=app)
    main_frame.pack(pady=20, padx=20, fill="both", expand=True)

    label_head = ctk.CTkLabel(master=main_frame, text="YouTube ダウンローダー", font=("Roboto", 24))
    label_head.pack(pady=15)

    entry_url = ctk.CTkEntry(master=main_frame, placeholder_text="URLを貼り付けてね...", width=500, height=35)
    entry_url.pack(pady=10)

    info_storage = {}

    thumb_label = ctk.CTkLabel(master=main_frame, text="")
    thumb_label.pack(pady=10)

    video_info_label = ctk.CTkLabel(master=main_frame, text="", font=("Roboto", 14), justify="left")
    video_info_label.pack(pady=5)

    def run_analysis():
        target_url = entry_url.get()
        if not target_url:
            messagebox.showwarning("エラー", "URLが空だよ！")
            return

        btn_analyze.configure(state="disabled", text="解析中...")
        video_info_label.configure(text="動画を調べています...", text_color="#3B8ED0")

        def work():
            try:
                y_opts = {'quiet': True, 'no_warnings': True}
                with yt_dlp.YoutubeDL(y_opts) as ydl:
                    res = ydl.extract_info(target_url, download=False)
                    info_storage['raw'] = res
                    
                    title = res.get('title', '不明')
                    uploader = res.get('uploader', '不明')
                    duration = res.get('duration', 0)
                    thumbnail_url = res.get('thumbnail')
                    
                    mins, secs = divmod(duration, 60)
                    time_str = f"{mins}:{secs:02d}"
                    
                    info_text = f"タイトル: {title}\nチャンネル: {uploader}\n再生時間: {time_str}"
                    
                    if thumbnail_url:
                        response = requests.get(thumbnail_url)
                        img_data = Image.open(BytesIO(response.content))
                        img_data = img_data.resize((240, 135))
                        ctk_img = ctk.CTkImage(light_image=img_data, dark_image=img_data, size=(240, 135))
                    
                    fmt_list = []
                    info_storage['map'] = {}
                    info_storage['needs_ffmpeg'] = []
                    
                    for f in res.get('formats', []):
                        vcodec = f.get('vcodec')
                        acodec = f.get('acodec')
                        height = f.get('height')
                        
                        if vcodec == 'none' or height is None:
                            continue
                            
                        display_name = f"{height}p ({f.get('ext')})"
                        
                        if display_name not in fmt_list:
                            fmt_list.append(display_name)
                            info_storage['map'][display_name] = f['format_id']
                            if acodec == 'none':
                                info_storage['needs_ffmpeg'].append(display_name)
                    
                    fmt_list.sort(key=lambda x: int(x.split('p')[0]) if 'p' in x else 0, reverse=True)

                    def update():
                        video_info_label.configure(text=info_text, text_color="white")
                        if thumbnail_url:
                            thumb_label.configure(image=ctk_img)
                            thumb_label.image = ctk_img
                        
                        combo_fmt.configure(values=fmt_list)
                        combo_fmt.set(fmt_list[0] if fmt_list else "best")
                        btn_dl.configure(state="normal")
                        btn_analyze.configure(state="normal", text="解析する")

                    app.after(0, update)
            except Exception as e:
                app.after(0, lambda: video_info_label.configure(text=f"失敗: {str(e)}", text_color="red"))
                app.after(0, lambda: btn_analyze.configure(state="normal", text="解析する"))

        threading.Thread(target=work, daemon=True).start()

    btn_analyze = ctk.CTkButton(master=main_frame, text="解析する", command=run_analysis, height=35)
    btn_analyze.pack(pady=10)

    combo_fmt = ctk.CTkComboBox(master=main_frame, width=400, height=35, values=["先に解析してね"])
    combo_fmt.pack(pady=10)

    mode_var = ctk.StringVar(value="video")
    radio_frame = ctk.CTkFrame(master=main_frame, fg_color="transparent")
    radio_frame.pack(pady=10)

    ctk.CTkRadioButton(radio_frame, text="動画保存", variable=mode_var, value="video").pack(side="left", padx=20)
    ctk.CTkRadioButton(radio_frame, text="音のみ", variable=mode_var, value="audio").pack(side="left", padx=20)

    def start_dl():
        dir_path = filedialog.askdirectory()
        if not dir_path:
            return

        btn_dl.configure(state="disabled", text="保存中...")

        def download_work():
            u = entry_url.get()
            selected_fmt = combo_fmt.get()
            f_id = info_storage['map'].get(selected_fmt, "best")
            
            current_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
            ffmpeg_exe = os.path.join(current_dir, "ffmpeg.exe")

            opts = {
                'outtmpl': os.path.join(dir_path, "%(title)s.%(ext)s"),
                'nocheckcertificate': True,
                'updatetime': False,  # ★ここを追加！投稿日ではなく保存した日の時間にする
                'ffmpeg_location': ffmpeg_exe if os.path.exists(ffmpeg_exe) else None,
            }
            
            if mode_var.get() == "video":
                if selected_fmt in info_storage.get('needs_ffmpeg', []):
                    opts['format'] = f"{f_id}+bestaudio/best"
                else:
                    opts['format'] = f_id
            else:
                opts['format'] = 'bestaudio/best'
                opts['postprocessors'] = [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '192'}]

            try:
                with yt_dlp.YoutubeDL(opts) as ydl:
                    ydl.download([u])
                app.after(0, lambda: messagebox.showinfo("完了", "保存が終わったよ！"))
            except Exception as e:
                app.after(0, lambda: messagebox.showerror("エラー", str(e)))
            finally:
                app.after(0, lambda: btn_dl.configure(state="normal", text="ダウンロード"))

        threading.Thread(target=download_work, daemon=True).start()

    btn_dl = ctk.CTkButton(master=main_frame, text="ダウンロード", command=start_dl, state="disabled", fg_color="#2FA572", height=45)
    btn_dl.pack(pady=20)

    notice_label = ctk.CTkLabel(master=main_frame, text="1080p以上・音声保存にはFFmpegが必要です。", font=("Roboto", 11), text_color="gray")
    notice_label.pack(pady=0)

    def open_link(event):
        webbrowser.open_new("https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-full.zip")

    link_label = ctk.CTkLabel(master=main_frame, text="FFmpeg (zip形式) をダウンロード", font=("Roboto", 11, "underline"), text_color="#3B8ED0", cursor="hand2")
    link_label.pack(pady=5)
    link_label.bind("<Button-1>", open_link)

    app.mainloop()

if __name__ == "__main__":
    start_modern_app()
