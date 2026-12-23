"""小狗工作台 GUI：卡片墙 + 全局搜索 + 快速启动条 + 内置模块窗口。

学 Quicker 动作面板 / uTools·Raycast 搜索框 / PowerToys 模块集。
快捷键：Ctrl+K 聚焦搜索、Alt+Space 呼出快速启动条（应用内；系统级全局热键需 OS 权限，后续版）、
Ctrl+D 深浅切换、按键 1-9/0/q-y 快速打开 16 个模块（输入框未聚焦时）。
v1.1：拼音/模糊搜索、文本片段、组合动作、区域截图拖拽选区、贴图悬浮、取色器、分类筛选。
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from . import core

LIGHT = {"bg": "#f4f6f8", "card": "#ffffff", "text": "#1c2430", "muted": "#66707d",
         "accent": "#2f7cf6", "bar": "#e8edf2"}
DARK = {"bg": "#171b21", "card": "#222833", "text": "#e8edf2", "muted": "#9aa6b4",
        "accent": "#5ea0ff", "bar": "#10141a"}


class SuiteApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.settings = core.Settings()
        self.palette = DARK if self.settings.data.get("theme") == "dark" else LIGHT
        self.notes = core.Notes()
        self.clip = core.ClipboardHistory()
        self.snippets = core.Snippets()
        self.actions = core.Actions()
        self.filter_kind = "all"  # all/external/builtin/favorites
        self._search_after = None
        self._last_clip = ""
        root.title("小狗工作台 puppy-suite")
        root.geometry("1120x720")
        root.minsize(760, 520)
        self._build()
        self._apply_theme()
        self._poll_clipboard()
        root.bind_all("<Control-k>", lambda e: self.search_entry.focus_set())
        root.bind_all("<Control-d>", lambda e: self.toggle_theme())
        root.bind_all("<Alt-space>", lambda e: self.quick_bar())
        for i, key in enumerate("1234567890qwerty"):  # 16 模块全键盘直达
            root.bind_all(f"<Key-{key}>", lambda e, i=i: self._number_key(i + 1))

    # ------------------------------------------------ 主界面
    def _build(self):
        top = tk.Frame(self.root)
        top.pack(fill="x", padx=14, pady=(12, 6))
        tk.Label(top, text="🐶 小狗工作台", font=("", 20, "bold")).pack(side="left")
        tk.Label(top, text="一个入口，全部软件 · 无广告无会员").pack(side="left", padx=10)
        tk.Button(top, text="深/浅 (Ctrl+D)", command=self.toggle_theme).pack(side="right")
        tk.Button(top, text="⚡组合动作", command=self.open_actions).pack(side="right", padx=6)
        tk.Button(top, text="✂️文本片段", command=self.open_snippets).pack(side="right")
        tk.Button(top, text="快速启动 (Alt+空格)", command=self.quick_bar).pack(side="right", padx=6)

        bar = tk.Frame(self.root)
        bar.pack(fill="x", padx=14, pady=4)
        tk.Label(bar, text="🔍").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(bar, textvariable=self.search_var, font=("", 13))
        self.search_entry.pack(side="left", fill="x", expand=True, padx=6)
        self.search_entry.bind("<Return>", lambda e: self.do_search())
        self.search_var.trace_add("write", lambda *_: self._live_search())  # 输入即搜
        tk.Label(bar, text="试试拼音 xgllq / 算式 2^10 / 换算 10 km to mi").pack(side="left", padx=6)
        tk.Button(bar, text="搜索 (Ctrl+K)", command=self.do_search).pack(side="left")
        self.results = tk.Listbox(self.root, height=5)
        self.results.pack(fill="x", padx=14, pady=2)
        self.results.bind("<Double-Button-1>", lambda e: self.open_result())
        self._result_items = []

        chips = tk.Frame(self.root)
        chips.pack(fill="x", padx=14, pady=2)
        tk.Label(chips, text="筛选：").pack(side="left")
        self._chip_btns = {}
        for label, kind in [("全部 16", "all"), ("独立软件 11", "external"),
                            ("内置工具 5", "builtin"), ("⭐收藏", "favorites")]:
            b = tk.Button(chips, text=label, command=lambda k=kind: self._set_filter(k))
            b.pack(side="left", padx=3)
            self._chip_btns[kind] = b
        self.status = tk.Label(self.root, text="就绪：点卡片打开，右键收藏，按键 1-9/0/q-y 直达 16 模块；搜索支持拼音首字母",
                               anchor="w", relief="sunken")
        self.status.pack(side="bottom", fill="x")
        canvas = tk.Canvas(self.root, highlightthickness=0)
        scroll = ttk.Scrollbar(self.root, orient="vertical", command=canvas.yview)
        self.cards = tk.Frame(canvas)
        self.cards.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.cards, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True, padx=(14, 0), pady=8)
        canvas.bind_all("<MouseWheel>",
                        lambda e: canvas.yview_scroll(int(-e.delta / 120) or (1 if e.delta < 0 else -1), "units"))
        canvas.bind_all("<Button-4>", lambda e: canvas.yview_scroll(-1, "units"))
        canvas.bind_all("<Button-5>", lambda e: canvas.yview_scroll(1, "units"))
        scroll.pack(side="right", fill="y", pady=8)
        self._build_cards()

    def _ordered_modules(self):
        favs = self.settings.data.get("favorites", [])
        recent = self.settings.data.get("recent", [])
        rank = {m["id"]: (0 if m["id"] in favs else 1,
                          recent.index(m["id"]) if m["id"] in recent else 99)
                for m in core.MODULES}
        mods = sorted(core.MODULES, key=lambda m: rank[m["id"]])
        if self.filter_kind == "favorites":
            mods = [m for m in mods if m["id"] in favs]
        elif self.filter_kind in ("external", "builtin"):
            mods = [m for m in mods if m["kind"] == self.filter_kind]
        return mods

    def _set_filter(self, kind):
        self.filter_kind = kind
        self._build_cards()
        self.set_status(f"筛选：{kind}，共 {len(self._ordered_modules())} 个模块")

    def _build_cards(self):
        for w in self.cards.winfo_children():
            w.destroy()
        favs = set(self.settings.data.get("favorites", []))
        mods = self._ordered_modules()
        if not mods:
            tk.Label(self.cards, text="这里还没有模块：右键任意卡片即可收藏到这里。",
                     font=("", 13)).pack(padx=20, pady=30)
        keys = "1234567890qwerty"
        for idx, m in enumerate(mods):
            info = core.find_external(m["id"])
            state = "● 内置工具" if info.get("builtin") else (
                "● 已就绪" if info["found"] else "○ 未找到·点开看说明")
            card = tk.Frame(self.cards, relief="groove", borderwidth=1, width=258, height=122)
            card._theme_role = "card"
            card.grid(row=idx // 4, column=idx % 4, padx=6, pady=6, sticky="nsew")
            card.grid_propagate(False)
            star = "⭐" if m["id"] in favs else ""
            key_hint = keys[idx] if self.filter_kind == "all" and idx < len(keys) else ""
            tk.Label(card, text=f"{m.get('icon','')} {star}{m['name']}  [{key_hint}]" if key_hint
                     else f"{m.get('icon','')} {star}{m['name']}",
                     font=("", 13, "bold"), anchor="w").pack(fill="x", padx=10, pady=(8, 2))
            tk.Label(card, text=m["desc"], anchor="w", justify="left", wraplength=235).pack(fill="x", padx=10)
            tk.Label(card, text=f"{m.get('category','')} · {state}", anchor="w").pack(fill="x", padx=10, pady=2)
            btn = tk.Button(card, text="打开", command=lambda mid=m["id"]: self.open_module(mid))
            btn.pack(side="bottom", fill="x", padx=10, pady=8)
            for w in (card, btn):
                w.bind("<Button-3>", lambda e, mid=m["id"]: self._fav(mid))
        self._apply_theme()

    def _fav(self, mid):
        on = self.settings.toggle_favorite(mid)
        self.set_status(f"{'已收藏' if on else '已取消收藏'}：{core.get_module(mid)['name']}")
        self._build_cards()

    def _number_key(self, i):
        focus = self.root.focus_get()
        if focus is not None and focus.winfo_class() in ("Entry", "Text", "TEntry"):
            return  # 正在打字时不抢键（修 v1.0 笔记里打数字误开模块）
        mods = self._ordered_modules()
        if i <= len(mods):
            self.open_module(mods[i - 1]["id"])

    def set_status(self, text):
        self.status.config(text=text)

    def toggle_theme(self):
        dark = self.palette is LIGHT
        self.palette = DARK if dark else LIGHT
        self.settings.data["theme"] = "dark" if dark else "light"
        self.settings.save()
        self._apply_theme()

    def _apply_theme(self):
        p = self.palette

        def walk(w):
            try:
                cls = w.winfo_class()
                if cls in ("Frame", "Canvas", "Toplevel"):
                    w.config(bg=p["card"] if getattr(w, "_theme_role", "") == "card" else p["bg"])
                elif cls == "Label":
                    parent = w.master
                    bg = p["card"] if getattr(parent, "_theme_role", "") == "card" else p["bg"]
                    w.config(bg=bg, fg=p["text"])
                elif cls == "Button":
                    w.config(bg=p["card"], fg=p["text"], activebackground=p["bar"])
                elif cls in ("Entry", "Listbox", "Text"):
                    w.config(bg=p["card"], fg=p["text"], insertbackground=p["text"])
            except tk.TclError:
                pass
            for c in w.winfo_children():
                walk(c)
        walk(self.root)

    # ------------------------------------------------ 搜索/启动
    def _live_search(self):
        if self._search_after:
            self.root.after_cancel(self._search_after)
        self._search_after = self.root.after(250, self.do_search)

    def do_search(self):
        q = self.search_var.get()
        if not q.strip():
            self.results.delete(0, "end"); self._result_items = []
            return
        self._result_items = core.global_search(q, notes=self.notes,
                                                snippets=self.snippets, actions=self.actions)
        self.results.delete(0, "end")
        for r in self._result_items:
            self.results.insert("end", f"[{r['type']}] {r['title']}  {r['detail']}")
        self.set_status(f"搜索「{q}」：{len(self._result_items)} 条结果，双击打开")

    def open_result(self):
        sel = self.results.curselection()
        if not sel:
            return
        r = self._result_items[sel[0]]
        if r["type"] == "module":
            self.open_module(r["id"])
        elif r["type"] == "note":
            self.open_notes(r["id"])
        elif r["type"] == "file":
            self.open_files(str(Path(r["id"]).parent), preview=r["id"])
        elif r["type"] == "snippet":
            text = self.snippets.expand(r["id"])
            self.root.clipboard_clear(); self.root.clipboard_append(text)
            self._last_clip = text
            self.set_status(f"片段「{r['id']}」已展开并复制：{text[:50]}")
        elif r["type"] == "action":
            self.run_action(r["id"])
        elif r["type"] == "quicklink":
            import webbrowser
            url = core.Quicklinks().resolve(r["id"])
            webbrowser.open(url); self.set_status(f"已打开快速链接：{url}")
        elif r["type"] == "calc":
            self.root.clipboard_clear(); self.root.clipboard_append(r["title"][2:])
            self.set_status(f"结果已复制：{r['title']}")

    def open_module(self, mid):
        self.settings.touch_recent(mid)
        m = core.get_module(mid)
        if m["kind"] == "external":
            r = core.launch_external(mid)
            if r.get("launched"):
                self.set_status(f"已启动 {m['name']}（pid {r['pid']}）")
            else:
                messagebox.showinfo(m["name"], r.get("hint", "启动失败"))
                self.set_status(f"{m['name']} 未启动：未找到程序")
            self._build_cards()
            return r
        r = {"launched": True, "builtin": True}
        {"shot": self.open_shot, "notes": self.open_notes,
         "clipboard": self.open_clipboard, "files": self.open_files,
         "vault": self.open_vault}[mid]()
        self._build_cards()
        return r

    def run_action(self, name):
        results = self.actions.run(name, launcher=lambda mid: self.open_module(mid) or {})
        ok = sum(1 for r in results if r.get("launched"))
        self.set_status(f"组合动作「{name}」：{ok}/{len(results)} 已打开")
        return results

    def quick_bar(self):
        """快速启动条：置顶小窗，输入即筛模块/笔记/计算，回车打开第一条。"""
        win = tk.Toplevel(self.root)
        win.title("快速启动")
        win.attributes("-topmost", True)
        win.geometry("560x320")
        var = tk.StringVar()
        entry = tk.Entry(win, textvariable=var, font=("", 15))
        entry.pack(fill="x", padx=10, pady=10)
        box = tk.Listbox(win)
        box.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        items = []

        def refresh(*_):
            nonlocal items
            q = var.get().strip()
            items = core.global_search(q, notes=self.notes, snippets=self.snippets, actions=self.actions) if q else [
                {"type": "module", "id": m["id"], "title": m["name"], "detail": m["desc"]}
                for m in self._ordered_modules()]
            box.delete(0, "end")
            for r in items:
                box.insert("end", f"{r['title']}  {r['detail']}")
            if items:
                box.selection_set(0)

        def go(*_):
            sel = box.curselection() or (0,)
            if not items:
                return
            r = items[sel[0]]
            win.destroy()
            self._result_items = [r]
            self.results.delete(0, "end"); self.results.insert("end", r["title"])
            self.results.selection_set(0)
            self.open_result()

        var.trace_add("write", refresh)
        entry.bind("<Return>", go)
        entry.bind("<Down>", lambda e: (box.focus_set(), box.selection_set(0)))
        box.bind("<Return>", go); box.bind("<Double-Button-1>", go)
        win.bind("<Escape>", lambda e: win.destroy())
        refresh(); entry.focus_set()

    # ------------------------------------------------ 剪贴板轮询
    def _poll_clipboard(self):
        try:
            text = self.root.clipboard_get()
            if text and text != self._last_clip:
                self._last_clip = text
                self.clip.add(text)
        except tk.TclError:
            pass
        self.root.after(1200, self._poll_clipboard)

    # ------------------------------------------------ 内置模块窗口
    def _win(self, title, size="760x520"):
        win = tk.Toplevel(self.root)
        win.title(title); win.geometry(size)
        win.after(50, self._apply_theme)  # 新窗口跟随深/浅色
        return win

    def open_snippets(self):
        """文本片段（学 Raycast/Alfred Snippets）：常用语一键展开复制。"""
        win = self._win("✂️ 文本片段", "720x480")
        tk.Label(win, text="常用语/模板一键复制。占位符：{date} {time} {datetime} {clipboard} {cursor}",
                 anchor="w").pack(fill="x", padx=10, pady=8)
        var = tk.StringVar()
        tk.Entry(win, textvariable=var).pack(fill="x", padx=10)
        box = tk.Listbox(win); box.pack(fill="both", expand=True, padx=10, pady=8)
        items = []

        def refresh(*_):
            nonlocal items
            items = self.snippets.search(var.get())
            box.delete(0, "end")
            for i in items:
                box.insert("end", f"{i['name']}  [{i['keyword']}]  "
                                  f"{i['content'][:70].replace(chr(10), ' ')}")
            if not items:
                box.insert("end", "（还没有片段，点「新增」建第一条，如：地址/邮箱/常用回复）")

        def copy_sel(*_):
            sel = box.curselection()
            if sel and items:
                try:
                    clip = self.root.clipboard_get()
                except tk.TclError:
                    clip = ""
                text = self.snippets.expand(items[sel[0]]["name"], clipboard=clip)
                self.root.clipboard_clear(); self.root.clipboard_append(text)
                self._last_clip = text
                self.set_status(f"片段已复制：{text[:60]}")
                refresh()

        def add():
            name = simpledialog.askstring("新增片段", "名称（如：收货地址）：", parent=win)
            if not name:
                return
            content = simpledialog.askstring("新增片段", "内容（可用 {date} 等占位符）：", parent=win)
            if not content:
                return
            keyword = simpledialog.askstring("新增片段", "搜索关键词/拼音（可空）：", parent=win) or ""
            try:
                self.snippets.add(name, content, keyword)
            except Exception as e:
                messagebox.showerror("片段", str(e)); return
            refresh()

        def delete():
            sel = box.curselection()
            if sel and items:
                self.snippets.delete(items[sel[0]]["name"]); refresh()

        bar = tk.Frame(win); bar.pack(fill="x", padx=10, pady=8)
        for label, cmd in [("展开并复制", copy_sel), ("新增", add), ("删除", delete)]:
            tk.Button(bar, text=label, command=cmd).pack(side="left", padx=4)
        var.trace_add("write", refresh)
        box.bind("<Double-Button-1>", copy_sel)
        refresh()

    def open_actions(self):
        """组合动作（学 Quicker）：一键串起多个模块。"""
        win = self._win("⚡ 组合动作", "680x460")
        tk.Label(win, text="一键启动多个模块，如「开工组合」=办公+笔记+文件。只启动模块，不跑任意命令。",
                 anchor="w", wraplength=640).pack(fill="x", padx=10, pady=8)
        box = tk.Listbox(win); box.pack(fill="both", expand=True, padx=10)
        items = []

        def refresh():
            nonlocal items
            items = self.actions.list()
            box.delete(0, "end")
            for a in items:
                names = " → ".join(core.get_module(s)["name"] for s in a["steps"])
                box.insert("end", f"{'预置' if a.get('preset') else '自建'}  {a['name']}：{names}")

        def run_sel(*_):
            sel = box.curselection()
            if sel:
                self.run_action(items[sel[0]]["name"])

        def add():
            name = simpledialog.askstring("新建组合", "动作名（如：直播组合）：", parent=win)
            if not name:
                return
            ids = ", ".join(m["id"] for m in core.MODULES)
            steps = simpledialog.askstring(
                "新建组合", f"模块 id 逗号分隔（可选：{ids}）：", parent=win)
            if not steps:
                return
            try:
                self.actions.add(name, steps.split(","))
            except Exception as e:
                messagebox.showerror("组合动作", str(e)); return
            refresh()

        def delete():
            sel = box.curselection()
            if sel and not self.actions.delete(items[sel[0]]["name"]):
                messagebox.showinfo("组合动作", "预置动作不可删除")
            refresh()

        bar = tk.Frame(win); bar.pack(fill="x", padx=10, pady=8)
        for label, cmd in [("运行选中", run_sel), ("新建", add), ("删除自建", delete)]:
            tk.Button(bar, text=label, command=cmd).pack(side="left", padx=4)
        box.bind("<Double-Button-1>", run_sel)
        refresh()

    def open_notes(self, name=None):
        win = self._win("小狗笔记")
        left = tk.Frame(win); left.pack(side="left", fill="y", padx=8, pady=8)
        box = tk.Listbox(left, width=26); box.pack(fill="y", expand=True)
        right = tk.Frame(win); right.pack(side="right", fill="both", expand=True, padx=8, pady=8)
        title_var = tk.StringVar(value=name or "")
        tk.Entry(right, textvariable=title_var).pack(fill="x")
        text = tk.Text(right, wrap="word"); text.pack(fill="both", expand=True, pady=6)
        status = tk.Label(right, text="Markdown 本地保存，#标签 可打标签", anchor="w")
        status.pack(fill="x")

        def refresh():
            box.delete(0, "end")
            for n in self.notes.list():
                box.insert("end", n["name"])

        def load(*_):
            sel = box.curselection()
            if sel:
                n = box.get(sel[0]); title_var.set(n)
                text.delete("1.0", "end"); text.insert("1.0", self.notes.read(n))

        def save():
            if not title_var.get().strip():
                messagebox.showwarning("笔记", "先写标题"); return
            self.notes.save(title_var.get(), text.get("1.0", "end-1c"))
            refresh(); status.config(text=f"已保存 {title_var.get()}（{len(text.get('1.0','end-1c'))} 字）")

        def search():
            q = simpledialog.askstring("搜笔记", "关键词：", parent=win)
            if q:
                hits = self.notes.search(q)
                status.config(text=f"找到 {len(hits)} 篇：" + "、".join(h["name"] for h in hits))

        def _del_note():
            try:
                self.notes.delete(title_var.get()); refresh()
                status.config(text="已删除")
            except Exception as e:
                messagebox.showerror("笔记", f"删除失败：{e}")

        for label, cmd in [("保存", save), ("全文搜索", search),
                           ("删除", lambda: _del_note())]:
            tk.Button(left, text=label, command=cmd).pack(fill="x", pady=3)
        box.bind("<<ListboxSelect>>", load)
        refresh()
        if name:
            text.insert("1.0", self.notes.read(name))

    def open_clipboard(self):
        win = self._win("剪贴板历史")
        var = tk.StringVar()
        tk.Entry(win, textvariable=var).pack(fill="x", padx=10, pady=8)
        box = tk.Listbox(win); box.pack(fill="both", expand=True, padx=10)
        items = []

        def refresh(*_):
            nonlocal items
            items = self.clip.search(var.get())
            box.delete(0, "end")
            for i in items:
                box.insert("end", ("📌 " if i["pinned"] else "") + i["text"][:100].replace("\n", " "))

        def act(kind):
            sel = box.curselection()
            if kind == "clear":
                self.clip.clear()
            elif sel:
                t = items[sel[0]]["text"]
                if kind == "copy":
                    self.root.clipboard_clear(); self.root.clipboard_append(t)
                    self._last_clip = t
                elif kind == "pin":
                    self.clip.pin(t, not items[sel[0]]["pinned"])
                elif kind == "delete":
                    self.clip.delete(t)
            refresh()

        bar = tk.Frame(win); bar.pack(fill="x", padx=10, pady=8)
        for label, kind in [("复制回剪贴板", "copy"), ("固定/取消", "pin"),
                            ("删除", "delete"), ("清空未固定", "clear")]:
            tk.Button(bar, text=label, command=lambda k=kind: act(k)).pack(side="left", padx=4)
        tk.Button(bar, text="✂️文本片段", command=self.open_snippets).pack(side="left", padx=4)
        var.trace_add("write", refresh)
        box.bind("<Double-Button-1>", lambda e: act("copy"))
        refresh()

    def open_files(self, start=None, preview=None):
        win = self._win("文件管理（双栏）", "980x560")
        panes = []
        preview_box = tk.Text(win, height=8, wrap="word")
        preview_box.pack(side="bottom", fill="x", padx=10, pady=8)

        def make_pane(side, initial):
            frame = tk.Frame(win); frame.pack(side=side, fill="both", expand=True, padx=6, pady=8)
            path_var = tk.StringVar(value=initial or str(Path.home()))
            tk.Entry(frame, textvariable=path_var).pack(fill="x")
            box = tk.Listbox(frame); box.pack(fill="both", expand=True, pady=4)
            state = {"items": []}

            def refresh():
                try:
                    state["items"] = core.list_dir(path_var.get())
                except Exception as e:
                    messagebox.showerror("文件", str(e)); return
                box.delete(0, "end")
                for i in state["items"]:
                    box.insert("end", ("📁 " if i["is_dir"] else "📄 ") + i["name"])

            def selected():
                sel = box.curselection()
                return state["items"][sel[0]] if sel else None

            def enter(*_):
                it = selected()
                if it and it["is_dir"]:
                    path_var.set(it["path"]); refresh()
                elif it:
                    show_preview(it["path"])

            box.bind("<Double-Button-1>", enter)
            box.bind("<<ListboxSelect>>", lambda e: selected() and show_preview(selected()["path"]))
            bar = tk.Frame(frame); bar.pack(fill="x")
            tk.Button(bar, text="上级", command=lambda: (path_var.set(str(Path(path_var.get()).parent)), refresh())).pack(side="left")
            tk.Button(bar, text="刷新", command=refresh).pack(side="left", padx=4)
            tk.Button(bar, text="重命名", command=lambda: rename()).pack(side="left")

            def rename():
                it = selected()
                if it:
                    new = simpledialog.askstring("重命名", "新名字：", initialvalue=it["name"], parent=win)
                    if new:
                        try:
                            core.rename_item(it["path"], new); refresh()
                        except Exception as e:
                            messagebox.showerror("重命名", str(e))
            refresh()
            pane = {"path": path_var, "selected": selected, "refresh": refresh}
            panes.append(pane)
            return pane

        def show_preview(path):
            try:
                text = core.preview_file(path)["text"]
            except Exception as e:
                text = f"预览失败: {e}"
            preview_box.delete("1.0", "end"); preview_box.insert("1.0", text)

        left = make_pane("left", start)
        right = make_pane("right", str(Path.home()))
        mid = tk.Frame(win); mid.pack(side="left", fill="y", pady=120)

        def transfer(src_pane, dst_pane, move):
            it = src_pane["selected"]()
            if not it:
                return
            try:
                (core.move_item if move else core.copy_item)(it["path"], dst_pane["path"].get())
                src_pane["refresh"](); dst_pane["refresh"]()
            except Exception as e:
                messagebox.showerror("文件", str(e))

        tk.Button(mid, text="复制 →", command=lambda: transfer(left, right, False)).pack(pady=4)
        tk.Button(mid, text="移动 →", command=lambda: transfer(left, right, True)).pack(pady=4)
        tk.Button(mid, text="← 复制", command=lambda: transfer(right, left, False)).pack(pady=4)
        tk.Button(mid, text="← 移动", command=lambda: transfer(right, left, True)).pack(pady=4)
        if preview:
            show_preview(preview)

    def open_vault(self):
        win = self._win("小狗密码箱", "640x480")
        tk.Label(win, text="本地加密存储，主密码丢失无法恢复。标准库加密实现，强度说明见 README。",
                 wraplength=600).pack(padx=10, pady=8)
        vault = core.Vault()
        pw_var = tk.StringVar()
        row = tk.Frame(win); row.pack(fill="x", padx=10)
        tk.Label(row, text="主密码").pack(side="left")
        tk.Entry(row, textvariable=pw_var, show="•").pack(side="left", fill="x", expand=True, padx=6)
        box = tk.Listbox(win); box.pack(fill="both", expand=True, padx=10, pady=8)
        entries = []

        def unlock():
            nonlocal entries
            try:
                if not vault.exists():
                    vault.create(pw_var.get())
                    messagebox.showinfo("密码箱", "已创建新密码箱，请记牢主密码")
                entries = vault.unlock(pw_var.get())
            except Exception as e:
                messagebox.showerror("密码箱", str(e)); return
            box.delete(0, "end")
            for e in entries:
                box.insert("end", f"{e['name']}  账号:{e['username']}")

        def add():
            name = simpledialog.askstring("添加", "名称（如：邮箱）：", parent=win)
            if not name:
                return
            user = simpledialog.askstring("添加", "账号：", parent=win) or ""
            secret = simpledialog.askstring("添加", "密码（留空自动生成）：", parent=win)
            if not secret:
                secret = core.generate_password(16)
            try:
                vault.add(pw_var.get(), name, user, secret); unlock()
            except Exception as e:
                messagebox.showerror("密码箱", str(e))

        def copy_secret():
            sel = box.curselection()
            if sel:
                self.root.clipboard_clear()
                self.root.clipboard_append(entries[sel[0]]["secret"])
                self.set_status("密码已复制到剪贴板，用完请覆盖复制别的内容")

        bar = tk.Frame(win); bar.pack(fill="x", padx=10, pady=8)
        def delete_entry():
            sel = box.curselection()
            if sel:
                try:
                    vault.delete(pw_var.get(), entries[sel[0]]["name"]); unlock()
                except Exception as e:
                    messagebox.showerror("密码箱", str(e))

        for label, cmd in [("解锁/创建", unlock), ("添加", add), ("复制选中密码", copy_secret),
                           ("删除选中", delete_entry),
                           ("生成强密码", lambda: messagebox.showinfo("强密码", core.generate_password(16)))]:
            tk.Button(bar, text=label, command=cmd).pack(side="left", padx=4)

    def open_shot(self):
        """截图标注 v1.1：区域拖拽选区 + 贴图悬浮 + 取色器（学 Snipaste/PowerToys）。"""
        win = self._win("截图标注 · 贴图 · 取色", "860x640")
        tk.Label(win, text="先全屏截图（或打开已有图片），在图上拖拽框选区域裁剪；"
                           "点「取色模式」后点图任意处取色；「贴图悬浮」把图钉在最上层对照。",
                 wraplength=820, anchor="w").pack(fill="x", padx=10, pady=8)
        state = {"path": None, "scale": 1.0, "orig": (0, 0), "photo": None,
                 "mode": "region", "drag": None, "rect": None, "colors": []}
        label = tk.Label(win, text="还没截图", anchor="w")
        label.pack(fill="x", padx=10)
        canvas = tk.Canvas(win, width=820, height=420, highlightthickness=1)
        canvas.pack(padx=10, pady=6)

        def show(path):
            try:
                from PIL import Image, ImageTk
            except ImportError:
                messagebox.showerror("截图", "需要 Pillow：pip install Pillow"); return
            with Image.open(path) as im:
                state["orig"] = im.size
                scale = min(820 / im.width, 420 / im.height, 1.0)
                state["scale"] = scale
                thumb = im.convert("RGB").resize(
                    (max(1, int(im.width * scale)), max(1, int(im.height * scale))))
            state["photo"] = ImageTk.PhotoImage(thumb)
            canvas.delete("all")
            canvas.create_image(0, 0, anchor="nw", image=state["photo"])
            state["path"] = str(path)
            label.config(text=f"当前图: {path}（{state['orig'][0]}×{state['orig'][1]}）"
                              f"模式：{'取色' if state['mode'] == 'color' else '区域框选'}")

        def full():
            import time as _t
            out = core.data_dir() / "shots" / f"shot-{int(_t.time())}.png"
            try:
                show(core.capture_full(out))
            except Exception as e:
                messagebox.showerror("截图", str(e))

        def open_img():
            path = filedialog.askopenfilename(
                parent=win, filetypes=[("图片", "*.png *.jpg *.jpeg *.bmp *.webp")])
            if path:
                show(path)

        def on_press(e):
            if not state["path"]:
                return
            if state["mode"] == "color":
                x, y = int(e.x / state["scale"]), int(e.y / state["scale"])
                try:
                    c = core.color_at_image(state["path"], x, y)
                except Exception as ex:
                    messagebox.showerror("取色", str(ex)); return
                state["colors"].insert(0, c["hex"])
                self.root.clipboard_clear(); self.root.clipboard_append(c["hex"])
                self._last_clip = c["hex"]
                label.config(text=f"取色 ({x},{y})：{c['hex']}  {c['rgb_text']}  {c['hsl_text']}"
                                  f"（HEX 已复制）历史：{' '.join(state['colors'][:6])}")
                canvas.create_oval(e.x - 5, e.y - 5, e.x + 5, e.y + 5,
                                   outline=c["hex"], width=2)
            else:
                state["drag"] = (e.x, e.y)

        def on_drag(e):
            if state["mode"] != "region" or not state["drag"]:
                return
            if state["rect"]:
                canvas.delete(state["rect"])
            x0, y0 = state["drag"]
            state["rect"] = canvas.create_rectangle(x0, y0, e.x, e.y,
                                                    outline="#ff2828", width=2)

        def on_release(e):
            if state["mode"] != "region" or not state["drag"] or not state["path"]:
                return
            x0, y0 = state["drag"]; state["drag"] = None
            try:
                box = core.scale_box((x0, y0, e.x, e.y), state["scale"], state["orig"])
            except ValueError:
                label.config(text="选区太小，拖大一点再松手"); return
            src = state["path"]
            dst = str(Path(src).with_name(Path(src).stem + "-region.png"))
            try:
                core.crop_image(src, dst, box)
            except Exception as ex:
                messagebox.showerror("区域截图", str(ex)); return
            show(dst)
            label.config(text=f"区域截图已保存: {dst}（{box[2]-box[0]}×{box[3]-box[1]}）")

        canvas.bind("<ButtonPress-1>", on_press)
        canvas.bind("<B1-Motion>", on_drag)
        canvas.bind("<ButtonRelease-1>", on_release)

        def annotate(kind):
            if not state["path"]:
                messagebox.showwarning("截图", "先截图或打开图片"); return
            src = state["path"]
            dst = str(Path(src).with_name(Path(src).stem + f"-{kind}.png"))
            try:
                from PIL import Image
                with Image.open(src) as im:
                    w, h = im.size
                box = (w // 4, h // 4, w * 3 // 4, h * 3 // 4)
                if kind == "rect":
                    core.annotate_image(src, dst, rects=[box])
                elif kind == "arrow":
                    core.annotate_image(src, dst, arrows=[box])
                elif kind == "mosaic":
                    core.annotate_image(src, dst, mosaics=[box])
                show(dst)
            except Exception as e:
                messagebox.showerror("标注", str(e))

        def pin_image():
            """贴图悬浮（学 Snipaste F3）：置顶、可拖动、透明度可调、Esc/双击关闭。"""
            if not state["path"]:
                messagebox.showwarning("贴图", "先截图或打开图片"); return
            try:
                from PIL import Image, ImageTk
            except ImportError:
                messagebox.showerror("贴图", "需要 Pillow：pip install Pillow"); return
            pin = tk.Toplevel(self.root)
            pin.title("贴图（拖动移动 · Esc 关闭）")
            pin.attributes("-topmost", True)
            with Image.open(state["path"]) as im:
                im = im.convert("RGB")
                scale = min(640 / im.width, 480 / im.height, 1.0)
                thumb = im.resize((max(1, int(im.width * scale)),
                                   max(1, int(im.height * scale))))
            photo = ImageTk.PhotoImage(thumb)
            lbl = tk.Label(pin, image=photo)
            lbl.image = photo
            lbl.pack()
            bar = tk.Frame(pin); bar.pack(fill="x")
            tk.Label(bar, text="透明度").pack(side="left")
            alpha = tk.Scale(bar, from_=30, to=100, orient="horizontal",
                             command=lambda v: pin.attributes("-alpha", int(v) / 100))
            alpha.set(100); alpha.pack(side="left", fill="x", expand=True)
            tk.Button(bar, text="关闭", command=pin.destroy).pack(side="right")
            drag = {}
            lbl.bind("<ButtonPress-1>", lambda e: drag.update(x=e.x, y=e.y))
            lbl.bind("<B1-Motion>", lambda e: pin.geometry(
                f"+{pin.winfo_x() + e.x - drag.get('x', 0)}+{pin.winfo_y() + e.y - drag.get('y', 0)}"))
            lbl.bind("<Double-Button-1>", lambda e: pin.destroy())
            pin.bind("<Escape>", lambda e: pin.destroy())
            self.set_status("贴图已悬浮置顶，拖动移动，Esc/双击关闭")

        def set_mode(mode):
            state["mode"] = mode
            label.config(text=f"模式：{'取色（点图任意处）' if mode == 'color' else '区域框选（拖拽松手裁剪）'}")

        bar = tk.Frame(win); bar.pack(fill="x", padx=10, pady=6)
        for text, cmd in [("📸 全屏截图", full), ("打开图片", open_img),
                          ("区域框选模式", lambda: set_mode("region")),
                          ("🎨 取色模式", lambda: set_mode("color")),
                          ("📌 贴图悬浮", pin_image)]:
            tk.Button(bar, text=text, command=cmd).pack(side="left", padx=3)
        bar2 = tk.Frame(win); bar2.pack(fill="x", padx=10, pady=2)
        for text, cmd in [("画红框（中央）", lambda: annotate("rect")),
                          ("画箭头", lambda: annotate("arrow")),
                          ("马赛克（中央）", lambda: annotate("mosaic")),
                          ("打开截图文件夹",
                           lambda: self.open_files(str(core.data_dir() / "shots")))]:
            tk.Button(bar2, text=text, command=cmd).pack(side="left", padx=3)

def run_gui():
    root = tk.Tk()
    SuiteApp(root)
    root.mainloop()
