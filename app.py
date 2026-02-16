import os
import uuid
import time
import threading
import customtkinter as ctk
from tkinter import messagebox, filedialog
import yt_dlp

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

def start_modern_app():
    app = ctk.CTk()
    app.title("YouTube Downloader Pro")
    app.geometry("600x450")

    main_frame = ctk.CTkFrame(master=app)
    main_frame.pack(pady=20, padx=20, fill="both", expand=True)

    label_head = ctk.CTkLabel(master=main_frame, text="Video Downloader", font=("Roboto", 24))
    label_head.pack(pady=15)

    url_var = ctk.StringVar()
    entry_url = ctk.CTkEntry(master=main_frame, placeholder_text="YouTube URL をここにペースト...", width=450, height=35)
    entry_url.pack(pady=10)

    status_label = ctk.CTkLabel(master=main_frame, text="準備完了", text_color="gray")
    status_label.pack(pady=5)

    info_storage = {}

    def run_analysis():
        target_url = entry_url.get()
        if not target_url:
            messagebox.showwarning("Error", "URLが空です")
            return

        btn_analyze.configure(state="disabled", text="分析中...")
        status_label.configure(text="動画情報を取得しています...", text_color="#3B8ED0")

        def work():
            try:
                y_opts = {'quiet': True, 'no_warnings': True}
                with yt_dlp.YoutubeDL(y_opts) as ydl:
                    res = ydl.extract_info(target_url, download=False)
                    info_storage['raw'] = res
                    
                    fmt_list = []
                    info_storage['map'] = {}
                    for f in res.get('formats', []):
                        if f.get('acodec') != 'none' and f.get('vcodec') != 'none':
                            name = f"{f.get('format_note','-')} ({f.get('ext')})"
                            fmt_list.append(name)
                            info_storage['map'][name] = f['format_id']
                    
                    def update():
                        combo_fmt.configure(values=fmt_list)
                        if fmt_list: combo_fmt.set(fmt_list[0])
                        btn_dl.configure(state="normal")
                        status_label.configure(text="分析成功！", text_color="#2FA572")
                        btn_analyze.configure(state="normal", text="解析する")

                    app.after(0, update)
            except Exception as e:
                app.after(0, lambda: status_label.configure(text=f"失敗: {str(e)}", text_color="red"))
                app.after(0, lambda: btn_analyze.configure(state="normal", text="解析する"))

        threading.Thread(target=work, daemon=True).start()

    btn_analyze = ctk.CTkButton(master=main_frame, text="解析する", command=run_analysis, height=35)
    btn_analyze.pack(pady=10)

    combo_fmt = ctk.CTkComboBox(master=main_frame, width=400, height=35, values=["先に解析してください"])
    combo_fmt.pack(pady=10)

    mode_var = ctk.StringVar(value="video")
    radio_frame = ctk.CTkFrame(master=main_frame, fg_color="transparent")
    radio_frame.pack(pady=10)

    radio_v = ctk.CTkRadioButton(master=radio_frame, text="動画 (.mp4)", variable=mode_var, value="video")
    radio_v.pack(side="left", padx=20)
    radio_a = ctk.CTkRadioButton(master=radio_frame, text="音声 (.mp3)", variable=mode_var, value="audio")
    radio_a.pack(side="left", padx=20)

    def start_dl():
        dir_path = filedialog.askdirectory()
        if not dir_path:
            return

        btn_dl.configure(state="disabled", text="保存中...")
        status_label.configure(text="ダウンロード中... ブラウザを閉じないでください", text_color="orange")

        def download_work():
            u = entry_url.get()
            f_id = info_storage['map'].get(combo_fmt.get())
            m = mode_var.get()
            
            f_name = f"download_{int(time.time())}"
            out_path = os.path.join(dir_path, f"{f_name}.%(ext)s")

            opts = {
                'format': f_id,
                'outtmpl': out_path,
                'nocheckcertificate': True,
            }

            if m == "audio":
                opts['format'] = 'bestaudio/best'
                opts['postprocessors'] = [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }]

            try:
                with yt_dlp.YoutubeDL(opts) as ydl:
                    ydl.download([u])
                app.after(0, lambda: messagebox.showinfo("Done", "保存が完了しました！"))
            except Exception as e:
                app.after(0, lambda: messagebox.showerror("Error", f"失敗: {e}"))
            finally:
                app.after(0, lambda: btn_dl.configure(state="normal", text="ダウンロード"))
                app.after(0, lambda: status_label.configure(text="完了", text_color="green"))

        threading.Thread(target=download_work, daemon=True).start()

    btn_dl = ctk.CTkButton(master=main_frame, text="ダウンロード", command=start_dl, state="disabled", fg_color="#2FA572", hover_color="#106A43", height=45)
    btn_dl.pack(pady=20)

    app.mainloop()

if __name__ == "__main__":
    start_modern_app()