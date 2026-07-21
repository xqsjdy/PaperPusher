import customtkinter as ctk
from tkinter import messagebox, simpledialog as tk, simpledialog
import json
import webbrowser
import threading
import requests
import xml.etree.ElementTree as ET
import sqlite3
import datetime
import os
import sys

# ---------- CustomTkinter 全局设置 ----------
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

# ============ 数据库类 ============
class Database:
    def __init__(self, db_path="papers.db"):
        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()
        self.create_tables()

    def create_tables(self):
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS papers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT UNIQUE,
                authors TEXT,
                abstract TEXT,
                url TEXT,
                source TEXT,
                direction TEXT,
                push_date TEXT,
                is_favorite INTEGER DEFAULT 0,
                deleted INTEGER DEFAULT 0
            )
        ''')
        self.conn.commit()

    def get_today_pushed_by_direction(self, direction):
        today = datetime.date.today().isoformat()
        self.cursor.execute(
            "SELECT * FROM papers WHERE push_date = ? AND direction = ? AND deleted = 0",
            (today, direction)
        )
        return self.cursor.fetchall()

    def save_paper(self, title, authors, abstract, url, source, direction):
        today = datetime.date.today().isoformat()
        try:
            self.cursor.execute('''
                INSERT INTO papers (title, authors, abstract, url, source, direction, push_date)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (title, authors, abstract, url, source, direction, today))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def toggle_favorite(self, title):
        self.cursor.execute("UPDATE papers SET is_favorite = 1 - is_favorite WHERE title = ?", (title,))
        self.conn.commit()

    def delete_paper_by_title(self, title):
        self.cursor.execute("UPDATE papers SET deleted = 1 WHERE title = ?", (title,))
        self.conn.commit()
        return self.cursor.rowcount > 0


    def delete_paper(self, title):
        if messagebox.askyesno("确认删除", f"确定要永久删除这篇论文吗？"):
            db = Database()
            deleted = db.delete_paper_by_title(title)
            db.conn.close()
            if deleted:
                direction = self.dir_var.get().strip()
                if direction:
                    self._fetch_one_paper_and_refresh(direction)  # 这里调用了补全
                else:
                    self.load_today_papers()
            else:
                messagebox.showinfo("提示", "删除失败，可能该论文已不存在。")

    def get_favorites_by_direction(self, direction):
        self.cursor.execute(
            "SELECT * FROM papers WHERE direction LIKE ? AND is_favorite = 1",
            ('%' + direction + '%',)
        )
        return self.cursor.fetchall()

class PaperPusherGUI:
    def __init__(self, master):
        self.master = master

        # 无边框窗口
        master.overrideredirect(True)
        master.geometry("440x650")
        master.attributes("-topmost", True)

        # 配置加载
        self.config_path = "config.json"
        self.load_config()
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
        # self.master.after(300, self.safe_load_papers)

        # 构建 UI
        self.build_ui()

        # 自动加载
        if self.config.get('directions'):
            self.dir_var.set(self.config['directions'][0])
        self.master.after(500, self.expand)
        self.master.after(0, self.safe_load_papers)

        # 窗口拖动
        self.title_frame.bind("<Button-1>", self.start_move)
        self.title_frame.bind("<B1-Motion>", self.on_move)

    # ---------- 窗口拖动 ----------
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

    # ---------- 配置加载 ----------
    def load_config(self):
        default_config = {
            "daily_count": 5,
            "directions": ["multimodal", "deep learning", "computer vision"]
        }
        if not os.path.exists(self.config_path):
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(default_config, f, ensure_ascii=False, indent=4)
            self.config = default_config
            return

        with open(self.config_path, "r", encoding="utf-8") as f:
            try:
                self.config = json.load(f)
            except:
                self.config = default_config
                self.save_config()

        if 'daily_count' not in self.config:
            self.config['daily_count'] = 3
        if 'directions' not in self.config or not self.config['directions']:
            self.config['directions'] = []
        self.save_config()

    def save_config(self):
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self.config, f, ensure_ascii=False, indent=4)

    def safe_load_papers(self):
        try:
            self.load_today_papers()
        except Exception as e:
            messagebox.showerror("启动加载错误", f"加载今日论文时出错：\n{str(e)}\n\n你可以手动点击'获取今日论文'重试。")

    def build_ui(self):
        # 主容器
        main_frame = ctk.CTkFrame(self.master, corner_radius=0,fg_color="white")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # ---- 1. 标题栏 ----
        self.title_frame = ctk.CTkFrame(main_frame, height=35, fg_color="transparent")
        self.title_frame.pack(fill=tk.X, pady=(5, 0))
        self.title_frame.pack_propagate(False)

        title_left = ctk.CTkLabel(self.title_frame, text="论文推送",
                                  font=("微软雅黑", 15, "bold"))
        title_left.pack(side=tk.LEFT, padx=15)

        btn_frame = ctk.CTkFrame(self.title_frame, fg_color="transparent")
        btn_frame.pack(side=tk.RIGHT, padx=10)

        # 最小化按钮
        min_btn = ctk.CTkButton(btn_frame, text="✕", width=25, height=25,
                                corner_radius=8, fg_color="#FF5E5E", hover_color="#E04444",
                                text_color="black",command=self.master.quit)
        min_btn.pack(side=tk.RIGHT, padx=2)

        # 关闭按钮
        close_btn = ctk.CTkButton(btn_frame, text="—", width=25, height=25,
                                  corner_radius=8, fg_color="#DCDCDC", hover_color="#BFBFBF",
                                  text_color="black",command=self.master.iconify)
        close_btn.pack(side=tk.RIGHT, padx=2)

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

        add_btn = ctk.CTkButton(self.preset_frame, text="+ 添加", height=20,
                                corner_radius=15, fg_color="#F0F0F0",
                                text_color="#666666", hover_color="#E0E0E0",
                                command=self.add_new_direction)
        add_btn.pack(side=tk.LEFT, padx=5)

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
            self.save_config()
            self.render_preset_buttons()
            self.dir_var.set(new_dir)
            self.load_today_papers()

    def remove_direction(self, direction):
        if len(self.config['directions']) <= 1:
            messagebox.showwarning("无法删除", "至少保留一个研究方向！")
            return
        if messagebox.askyesno("确认删除", f"确定要删除方向 '{direction}' 吗？"):
            self.config['directions'].remove(direction)
            self.save_config()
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

        # ---------- 抓取逻辑 ----------

    def fetch_english_papers(self, keyword, count):
        import urllib.parse
        import time
        papers = []
        try:
            encoded = urllib.parse.quote(keyword)
            url = f"https://export.arxiv.org/api/query?search_query=all:{encoded}&start=0&max_results={count}&sortBy=relevance&sortOrder=descending"
            print(f"[抓取] 请求: {url}")
            response = requests.get(url, timeout=20, headers={'User-Agent': 'Mozilla/5.0'})
            if response.status_code != 200:
                print(f"[抓取] 状态码异常: {response.status_code}")
                return []

            root = ET.fromstring(response.content)
            ns = {'atom': 'http://www.w3.org/2005/Atom'}
            entries = root.findall('atom:entry', ns)
            print(f"[抓取] 原始返回 {len(entries)} 篇")

            for entry in entries:
                title = entry.find('atom:title', ns).text or "无标题"
                authors = [a.find('atom:name', ns).text for a in entry.findall('atom:author', ns) if
                           a.find('atom:name', ns) is not None]
                authors_str = ", ".join(authors)
                summary = entry.find('atom:summary', ns).text or ""
                link = entry.find("atom:link[@type='text/html']", ns)
                if link is None:
                    link = entry.find('atom:link', ns)
                url_link = link.get('href') if link is not None else ''
                papers.append({
                    "title": title.replace('\n', ' '),
                    "authors": authors_str,
                    "abstract": summary[:200] + "..." if summary else "",
                    "url": url_link,
                    "source": "arXiv"
                })
            print(f"[抓取] 成功抽取 {len(papers)} 篇")
        except Exception as e:
            print(f"[抓取] 失败: {e}")
        return papers

        # ---------- 按钮 ----------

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
                # ... 补全代码
            try:
                today_pushed = db.get_today_pushed_by_direction(direction)
                existing_titles_today = {p[1] for p in today_pushed}
                current_count = len(today_pushed)
                target_count = self.config['daily_count']

                if current_count < target_count:
                    needed = target_count - current_count
                    candidates = self.fetch_english_papers(direction, 20)
                    if current_count < target_count:
                        needed = target_count - current_count
                        # ... 抓取并保存 ...
                    else:
                        # 数量足够，直接显示
                        self.master.after(0, lambda: self.render_papers(today_pushed))
                    if not candidates:
                        self.master.after(0,
                                          lambda: messagebox.showinfo("提示", f"未找到方向 '{direction}' 的相关论文"))
                        self.master.after(0, self.clear_list)
                        return

                    cursor = db.conn.cursor()
                    cursor.execute("SELECT title FROM papers WHERE direction = ?", (direction,))
                    all_existing_titles = {row[0] for row in cursor.fetchall()}

                    # 过滤掉所有已存在的标题
                    new_candidates = [p for p in candidates if p['title'] not in all_existing_titles]

                    # 保存需要的数量
                    to_save = new_candidates[:needed]
                    # 剩余进入候选池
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
                                # ... 补全代码
                            saved += 1
                    print(f"[补全] 成功存入 {saved} 篇新论文")
                    self.candidate_pool = new_candidates[needed:]
                    print(f"[缓存] 剩余 {len(self.candidate_pool)} 篇候选论文供补全")
                    today_pushed = db.get_today_pushed_by_direction(direction)

                self.master.after(0, lambda: self.render_papers(today_pushed))
            except Exception as e:
                self.master.after(0, lambda: self.render_papers([]))
                self.master.after(0, lambda: messagebox.showerror("抓取出错", str(e)))
            finally:
                db.conn.close()

        threading.Thread(target=fetch_thread, daemon=True).start()

    def load_today_papers(self):
            self.on_fetch_clicked()


    def render_papers(self, papers):
        self.clear_list()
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


    # ---------- 收藏和删除 ----------
    def toggle_favorite(self, title):
        db = Database()
        db.toggle_favorite(title)
        db.conn.close()
        self.on_fetch_clicked()

    def _fetch_one_paper_and_refresh(self, direction):
        def fetch_and_save():
            print("===== 补全线程启动 =====")
            db = Database()
            try:
                cursor = db.conn.cursor()
                cursor.execute("SELECT title FROM papers WHERE direction = ?", (direction,))
                existing_titles = {row[0] for row in cursor.fetchall()}
                print(f"现有标题数量: {len(existing_titles)}")
                print(f"现有标题: {list(existing_titles)[:5]}...")  # 只打印前5个

                for attempt in range(3):
                    new_papers = self.fetch_english_papers(direction, 10)
                    print(f"第 {attempt + 1} 次抓取，得到 {len(new_papers)} 篇")
                    if not new_papers:
                        break
                    for p in new_papers:
                        print(f"检查标题: {p['title']}")
                        if p['title'] not in existing_titles:
                            print(" -> 新标题，尝试保存")
                            if db.save_paper(...):
                                print(" -> 保存成功！")
                                self.master.after(0, self.load_today_papers)
                                return
                        else:
                            print(" -> 已存在，跳过")
                    import time
                    time.sleep(2)
                print("补全失败，无法找到新论文")
                self.master.after(0, lambda: messagebox.showinfo("提示", "暂时无法补全新论文"))
            except Exception as e:
                print(f"补全异常: {e}")
                self.master.after(0, lambda: messagebox.showerror("补全出错", str(e)))
            finally:
                db.conn.close()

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