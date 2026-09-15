import customtkinter as ctk
from tkinter import messagebox, simpledialog as tk, simpledialog
import json
import webbrowser
import requests
import threading
import os
from core.database import Database,DATA_DIR
from core.fetcher import fetch_english_papers, RateLimitedError
from core.config import load_config, save_config


ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

class PaperPusherGUI:
    def __init__(self, master):
        self.master = master

        master.overrideredirect(True)
        master.geometry("440x650")
        master.attributes("-topmost", True)

        self.config_path = os.path.join(DATA_DIR, "config.json")
        self.config = load_config(self.config_path)
        screen_width = self.master.winfo_screenwidth()
        self.window_width = 440
        self.full_height = 680
        self.title_height = 0
        self.right_margin = 20
        self.top_margin = 0
        self.is_expanded = True
        self._collapse_after_id = None
        self._animating = False

        self.fixed_x = screen_width - self.window_width - self.right_margin
        self.fixed_y = self.top_margin
        self.master.geometry("480x650+{}+20".format(1735- 480 - 5))
        self.master.update_idletasks()

        self.master.bind("<Enter>", self._on_enter)
        self.master.bind("<Leave>", self._on_leave)
        self.candidate_pool = []
        self.build_ui()

        if self.config.get('directions'):
            self.dir_var.set(self.config['directions'][0])
        self.master.after(500, self.expand)
        self.master.after(0, self.safe_load_papers)

        self.title_frame.bind("<Button-1>", self.start_move)
        self.title_frame.bind("<B1-Motion>", self.on_move)

    def start_move(self, event):
        self.x = event.x
        self.y = event.y

    def _on_enter(self, event):
        self._cancel_collapse()
        if not self.is_expanded:
            self.expand()

    def _on_leave(self, event):
        try:
            widget_under = self.master.winfo_containing(event.x_root, event.y_root)
        except:
            widget_under = None
        if widget_under is None:
            self._schedule_collapse()

    def _schedule_collapse(self):
        self._cancel_collapse()
        self._collapse_after_id = self.master.after(200, self.collapse)

    def _cancel_collapse(self):
        if self._collapse_after_id:
            self.master.after_cancel(self._collapse_after_id)
            self._collapse_after_id = None

    def on_move(self, event):
        deltax = event.x - self.x
        deltay = event.y - self.y
        x = self.master.winfo_x() + deltax
        y = self.master.winfo_y() + deltay
        self.master.geometry(f"+{x}+{y}")

    def safe_load_papers(self):
        try:
            self.load_today_papers()
        except Exception as e:
            messagebox.showerror("启动加载错误", f"加载今日论文时出错：\n{str(e)}\n\n你可以手动点击'获取今日论文'重试。")

    def build_ui(self):
        main_frame = ctk.CTkFrame(self.master, corner_radius=0,fg_color="white")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.title_frame = ctk.CTkFrame(main_frame, height=35, fg_color="transparent")
        self.title_frame.pack(fill=tk.X, pady=(5, 0))
        self.title_frame.pack_propagate(False)

        title_left = ctk.CTkLabel(self.title_frame, text="论文推送",
                                  font=("微软雅黑", 15, "bold"))
        title_left.pack(side=tk.LEFT, padx=15)

        btn_frame = ctk.CTkFrame(self.title_frame, fg_color="transparent")
        btn_frame.pack(side=tk.RIGHT, padx=10)

        min_btn = ctk.CTkButton(btn_frame, text="✕", width=25, height=25,
                                corner_radius=8, fg_color="#FF5E5E", hover_color="#E04444",
                                text_color="black",command=self.master.quit)
        min_btn.pack(side=tk.RIGHT, padx=2)


        close_btn = ctk.CTkButton(btn_frame, text="—", width=25, height=25,
                                  corner_radius=8, fg_color="#DCDCDC", hover_color="#BFBFBF",
                                  text_color="black",command=self.master.iconify)
        close_btn.pack(side=tk.RIGHT, padx=2)
        add_btn = ctk.CTkButton(btn_frame, text="+ 添加", height=25, width=55,
                                corner_radius=8, fg_color="#F0F0F0",
                                text_color="#666666", hover_color="#E0E0E0",
                                command=self.add_new_direction)
        add_btn.pack(side=tk.RIGHT, padx=2)
        search_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        search_frame.pack(fill=tk.X, pady=10, padx=15)

        self.dir_var = ctk.StringVar()
        entry = ctk.CTkEntry(search_frame, textvariable=self.dir_var,
                             placeholder_text="输入研究方向...", height=25,
                             corner_radius=10)
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))

        fetch_btn = ctk.CTkButton(search_frame, text="获取", width=60, height=25,
                                  corner_radius=10, command=self.on_fetch_clicked)
        fetch_btn.pack(side=tk.LEFT)

        self.preset_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        self.preset_frame.pack(fill=tk.X, pady=5, padx=5)
        self.render_preset_buttons()

        self.list_container = ctk.CTkScrollableFrame(main_frame, corner_radius=10)
        self.list_container.pack(fill=tk.BOTH, expand=True, padx=15, pady=(10, 15))
        self.list_frame = self.list_container

        bottom_frame = ctk.CTkFrame(main_frame, height=35, fg_color="transparent")
        bottom_frame.pack(fill=tk.X, side=tk.BOTTOM, pady=(0, 10))
        bottom_frame.pack_propagate(False)

        fav_btn = ctk.CTkButton(bottom_frame, text="⭐ 查看收藏",
                                height=30, corner_radius=8,
                                fg_color="#E8E5F5", text_color="#5A4F8A",
                                hover_color="#D5CFE8",
                                command=self.show_favorites)
        fav_btn.pack(side=tk.LEFT, padx=15)
        settings_btn = ctk.CTkButton(bottom_frame, text="⚙ 设置",
                                     height=30, corner_radius=8,
                                     fg_color="#E8E5F5", text_color="#5A4F8A",
                                     hover_color="#D5CFE8",
                                     command=self.open_settings)
        settings_btn.pack(side=tk.LEFT, padx=15)

    def render_preset_buttons(self):
        for widget in self.preset_frame.winfo_children():
            widget.destroy()

        for d in self.config.get('directions', []):
            frame = ctk.CTkFrame(self.preset_frame, fg_color="transparent")
            frame.pack(side=tk.LEFT, padx=2)

            btn = ctk.CTkButton(frame, text=self.shorten_text(d),
                                width=40, height=22, corner_radius=10,
                                fg_color="#EDEBF7", text_color="#5A4F8A",
                                hover_color="#D5CFE8",
                                command=lambda val=d: self.set_direction_and_load(val))
            btn.pack(side=tk.LEFT)

            del_btn = ctk.CTkButton(frame, text="✕", width=15, height=15,
                                    corner_radius=10, fg_color="#F9F8FE",
                                    text_color="#B0AAC8", hover_color="#FFE5E5",
                                    command=lambda val=d: self.remove_direction(val))
            del_btn.pack(side=tk.LEFT, padx=(0, 2))

    def shorten_text(self, text):
        text = text.strip()
        if ' ' in text:
            parts = text.split()
            return ''.join([p[0].upper() for p in parts if p])
        else:
            return text[:5]

    def add_new_direction(self):
        new_dir = simpledialog.askstring("添加方向", "请输入新的研究方向：", parent=self.master)
        if new_dir and new_dir.strip():
            new_dir = new_dir.strip()
            if new_dir in self.config['directions']:
                messagebox.showinfo("提示", f"方向 '{new_dir}' 已存在！")
                return
            self.config['directions'].append(new_dir)
            save_config(self.config,self.config_path)
            self.render_preset_buttons()
            self.dir_var.set(new_dir)
            self.load_today_papers()

    def remove_direction(self, direction):
        if len(self.config['directions']) <= 1:
            messagebox.showwarning("无法删除", "至少保留一个研究方向！")
            return
        if messagebox.askyesno("确认删除", f"确定要删除方向 '{direction}' 吗？"):
            self.config['directions'].remove(direction)
            save_config(self.config,self.config_path)
            self.render_preset_buttons()
            if self.dir_var.get() == direction and self.config['directions']:
                self.dir_var.set(self.config['directions'][0])
                self.load_today_papers()

    def set_direction_and_load(self, direction):
        self.dir_var.set(direction)
        self.load_today_papers()

    def clear_list(self):
        for widget in self.list_frame.winfo_children():
            widget.destroy()

    def on_fetch_clicked(self):
        self.clear_list()
        loading_lbl = ctk.CTkLabel(self.list_frame, text="⏳ 正在获取论文，请稍候...",
                                   font=("微软雅黑", 12), text_color="#7C6FFF")
        loading_lbl.pack(pady=30)

        direction = self.dir_var.get().strip()
        if not direction:
            messagebox.showwarning("提示", "请先输入或选择一个研究方向！")
            self.clear_list()
            return

        def fetch_thread():
            db = Database()
            print(f"[DEBUG] 当前方向: {direction}")
            today_pushed = db.get_today_pushed_by_direction(direction)
            current_count = len(today_pushed)
            target_count = self.config['daily_count']
            print(f"[DEBUG] current_count={current_count}, target_count={target_count}")
            if current_count < target_count:
                needed = target_count - current_count
                print(f"[DEBUG] 需要补 {needed} 篇")
            try:
                today_pushed = db.get_today_pushed_by_direction(direction)
                existing_titles_today = {p[1] for p in today_pushed}
                current_count = len(today_pushed)
                target_count = self.config['daily_count']

                if current_count < target_count:
                    needed = target_count - current_count
                    candidates = fetch_english_papers(direction, 20)
                    if current_count < target_count:
                        needed = target_count - current_count
                    else:
                        self.master.after(0, lambda: self.render_papers(today_pushed))
                    if not candidates:
                        self.master.after(0,
                                          lambda: messagebox.showinfo("提示", f"未找到方向 '{direction}' 的相关论文"))
                        self.master.after(0, self.clear_list)
                        return

                    cursor = db.conn.cursor()
                    cursor.execute("SELECT title FROM papers WHERE direction = ?", (direction,))
                    all_existing_titles = {row[0] for row in cursor.fetchall()}

                    new_candidates = [p for p in candidates if p['title'] not in all_existing_titles]

                    to_save = new_candidates[:needed]
                    self.candidate_pool = new_candidates[needed:]
                    to_save = new_candidates[:needed]
                    saved = 0
                    for p in to_save:
                        if db.save_paper(p['title'], p['authors'], p['abstract'],
                                         p['url'], p['source'], direction):
                            print(f"[DEBUG] 当前方向: {direction}")
                            today_pushed = db.get_today_pushed_by_direction(direction)
                            current_count = len(today_pushed)
                            target_count = self.config['daily_count']
                            print(f"[DEBUG] current_count={current_count}, target_count={target_count}")
                            if current_count < target_count:
                                needed = target_count - current_count
                                print(f"[DEBUG] 需要补 {needed} 篇")
                            saved += 1
                    print(f"[补全] 成功存入 {saved} 篇新论文")
                    self.candidate_pool = new_candidates[needed:]
                    print(f"[缓存] 剩余 {len(self.candidate_pool)} 篇候选论文供补全")
                    today_pushed = db.get_today_pushed_by_direction(direction)

                self.master.after(0, lambda: self.render_papers(today_pushed))
            except Exception as e:
                error_msg = str(e)
                if isinstance(e, RateLimitedError):
                    self.master.after(0, lambda: self.render_papers([]))
                    self.master.after(0, lambda: messagebox.showwarning(
                        "请求频繁", "请求过于频繁，请稍后再试"))
                elif isinstance(e, requests.exceptions.RequestException):
                    self.master.after(0, lambda: self.render_papers([]))
                    self.master.after(0, lambda: messagebox.showwarning(
                        "网络错误", "网络未连接，请检查网络后重试"))
                else:
                    self.master.after(0, lambda: self.render_papers([]))
                    self.master.after(0, lambda: messagebox.showerror("抓取出错", error_msg))

            finally:
                db.conn.close()

        threading.Thread(target=fetch_thread, daemon=True).start()

    def load_today_papers(self):
            self.on_fetch_clicked()


    def render_papers(self, papers):
        self.clear_list()
        papers = papers[:self.config.get('daily_count', 5)]
        if not papers:
            ctk.CTkLabel(self.list_frame, text="📭 今日暂无推送",
                         font=("微软雅黑", 12), text_color="#B0AAC8").pack(pady=30)
            return

        for idx, paper in enumerate(papers):
            card = ctk.CTkFrame(self.list_frame, corner_radius=8, fg_color="#FFFFFF")
            card.pack(fill=tk.X, pady=4, ipady=4)

            text_frame = ctk.CTkFrame(card, fg_color="transparent")
            text_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10, pady=5)

            title_lbl = ctk.CTkLabel(text_frame, text=f"{idx + 1}. {paper[1]}",
                                     font=("微软雅黑", 12, "bold"), wraplength=270,
                                     justify="left", cursor="hand2", text_color="#333333")
            title_lbl.pack(anchor="w")
            title_lbl.bind("<Button-1>", lambda e, url=paper[4]: webbrowser.open(url))

            meta_lbl = ctk.CTkLabel(text_frame,
                                    text=f"{paper[2][:20]}...  |  {paper[5]}",
                                    font=("微软雅黑", 7), text_color="#999999")
            meta_lbl.pack(anchor="w")


            action_frame = ctk.CTkFrame(card, fg_color="transparent")
            action_frame.pack(side=tk.RIGHT, padx=8)

            fav_status = paper[8]
            fav_btn = ctk.CTkButton(action_frame,
                                    text="❤️" if fav_status == 1 else "🤍",
                                    width=20, height=20, corner_radius=2,
                                    fg_color="transparent",
                                    text_color="#FF6B6B" if fav_status == 1 else "#CCCCCC",
                                    command=lambda t=paper[1]: self.toggle_favorite(t))
            fav_btn.pack(side=tk.LEFT, padx=4)

            del_btn = ctk.CTkButton(action_frame, text="🗑️", width=20, height=20,
                                    corner_radius=2, fg_color="transparent",
                                    text_color="#D1D1D1", hover_color="#FFE5E5",
                                    command=lambda t=paper[1]: self.delete_paper(t))
            del_btn.pack(side=tk.LEFT, padx=4)


    def toggle_favorite(self, title):
        db = Database()
        db.toggle_favorite(title)
        db.conn.close()
        self.on_fetch_clicked()


    def delete_paper(self, title):
        if messagebox.askyesno("确认删除", f"确定要永久删除这篇论文吗？"):
            db = Database()
            deleted = db.delete_paper_by_title(title)
            db.conn.close()
            if deleted:
                if self.candidate_pool:
                    p = self.candidate_pool.pop(0)
                    db = Database()
                    db.save_paper(p['title'], p['authors'], p['abstract'],
                                  p['url'], p['source'], self.dir_var.get())
                    db.conn.close()
                    self.load_today_papers()
                else:
                    self.on_fetch_clicked()
            else:
                messagebox.showinfo("提示", "删除失败，可能该论文已不存在。")

    def show_favorites(self):
        direction = self.dir_var.get().strip()
        if not direction:
            messagebox.showinfo("提示", "请先输入方向以查看对应收藏")
            return
        db = Database()
        favs = db.get_favorites_by_direction(direction)
        db.conn.close()

        win = ctk.CTkToplevel(self.master)
        win.title(f"⭐ 收藏夹 - {direction}")
        win.geometry("440x400")
        win.attributes("-topmost", True)

        listbox = ctk.CTkScrollableFrame(win, corner_radius=10)
        listbox.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

        if not favs:
            ctk.CTkLabel(listbox, text="暂无收藏论文", text_color="#999").pack(pady=20)
            return

        for f in favs:
            label = ctk.CTkLabel(
                listbox,
                text=f"{f[1]}",
                font=("微软雅黑", 9),
                wraplength=380,
                justify="left",
                cursor="hand2",
                text_color="#333333"
            )
            label.pack(anchor="w", pady=2, padx=5)
            label.bind("<Button-1>", lambda e, url=f[4]: webbrowser.open(url))

    def open_settings(self):
        win = ctk.CTkToplevel(self.master)
        win.title("设置")
        win.geometry("360x240")
        win.attributes("-topmost", True)
        win.grab_set()

        ctk.CTkLabel(win, text="每日推送篇数：", font=("微软雅黑", 13)).pack(pady=(30, 5))
        daily_var = ctk.StringVar(value=str(self.config.get('daily_count', 5)))
        ctk.CTkEntry(win, textvariable=daily_var, width=200, height=30).pack(pady=5)

        def save_settings():
            try:
                count = int(daily_var.get())
            except ValueError:
                messagebox.showerror("错误", "请输入数字！", parent=win)
                return
            if count <= 0:
                messagebox.showerror("错误", "篇数必须大于 0！", parent=win)
                return
            self.config['daily_count'] = count
            save_config(self.config, self.config_path)
            win.destroy()

        ctk.CTkButton(win, text="保存", command=save_settings,
                      width=120, height=30).pack(pady=20)

    def expand(self):
        if self._animating:
            return
        self._animating = True
        current_height = self.master.winfo_height()
        target_height = self.full_height
        if current_height == target_height:
            self._animating = False
            self.is_expanded = True
            return
        steps = 8
        step_height = (target_height - current_height) / steps
        self._slide_to(target_height, step_height, steps)

    def collapse(self):
        if self._animating:
            return
        self._animating = True
        current_height = self.master.winfo_height()
        target_height = self.title_height
        if current_height == target_height:
            self._animating = False
            self.is_expanded = False
            return
        steps = 8
        step_height = (current_height - target_height) / steps
        self._slide_to(target_height, -step_height, steps)

    def _slide_to(self, target_height, step_height, remaining):
        if remaining <= 0:
            self.master.geometry(f"{self.window_width}x{target_height}+{self.master.winfo_x()}+0")
            self._animating = False
            self.is_expanded = (target_height == self.full_height)
            return

        current_height = self.master.winfo_height()
        new_height = current_height + step_height
        self.master.update_idletasks()

        if (step_height > 0 and new_height > target_height) or (step_height < 0 and new_height < target_height):
            new_height = target_height

        self.master.geometry(f"{self.window_width}x{int(new_height)}+{self.master.winfo_x()}+0")
        self.master.update_idletasks()
        self.master.after(16, self._slide_to, target_height, step_height, remaining - 1)

if __name__ == "__main__":
    root = ctk.CTk()
    app = PaperPusherGUI(root)
    root.mainloop()