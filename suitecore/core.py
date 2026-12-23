"""小狗工作台核心：模块注册/启动、全局搜索(拼音/模糊)、笔记、剪贴板、文本片段、组合动作、文件管理、密码箱、截图/贴图/取色。

设计学自 Quicker/uTools/PowerToys/Raycast/Alfred/Listary/Flow Launcher/Wox：
一个入口搜全部、键盘优先、剪贴板历史、计算器、模块化工具集。
纯标准库优先；截图/标注用可选 Pillow，缺失时给明确提示。
无广告、无会员、无捆绑。
"""
from __future__ import annotations

import ast
import base64
import hashlib
import hmac
import json
import math
import operator
import os
import urllib.parse
import re
import secrets
import shutil
import string
import subprocess
import sys
import tarfile
import time
import zipfile
from pathlib import Path

# ---------------------------------------------------------------- 数据目录
def data_dir() -> Path:
    env = os.environ.get("PUPPY_SUITE_DATA")
    p = Path(env) if env else Path.home() / ".puppy-suite"
    p.mkdir(parents=True, exist_ok=True)
    return p


# ---------------------------------------------------------------- 模块注册表
# kind: external=独立软件（一键启动）；builtin=套件内置模块
# icon/category/pinyin：卡片墙分组与拼音搜索（学 Listary/Flow 的中文拼音检索）
MODULES = [
    {"id": "xunyu", "name": "迅羽下载", "desc": "多线程/BT/HLS/ed2k 下载与资源库",
     "keywords": "download bt magnet 下载 磁力", "kind": "external", "icon": "⬇️",
     "category": "独立软件", "pinyin": "xunyuxiazai xyxz", "repo": "xunyu",
     "dir": "xunyu", "entry": "main.py", "exe": ["xunyu.exe", "xunyu", "迅羽.exe"]},
    {"id": "zip", "name": "小狗压缩", "desc": "压缩/解压/修复/图片预览转换",
     "keywords": "zip 7z rar compress 压缩 解压", "kind": "external", "icon": "🗜️",
     "category": "独立软件", "pinyin": "xiaogouyasuo xgys", "repo": "zip-tool",
     "dir": "zip-tool", "entry": "zip_tool.py", "exe": ["zip-tool.exe", "zip_tool.exe", "小狗压缩工具.exe"]},
    {"id": "cleaner", "name": "小狗磁盘清理", "desc": "空间分析/垃圾清理/卸载残留",
     "keywords": "clean disk 磁盘 清理 垃圾 残留", "kind": "external", "icon": "🧹",
     "category": "独立软件", "pinyin": "xiaogoucipanqingli xgcpql", "repo": "puppy-cleaner",
     "dir": "disk-cleaner", "entry": "disk_cleaner.py", "exe": ["puppy-cleaner.exe", "disk-cleaner.exe"]},
    {"id": "transfer", "name": "小狗传文件", "desc": "局域网文件/文字互传、手机网页互传",
     "keywords": "transfer send 局域网 传文件 手机", "kind": "external", "icon": "📤",
     "category": "独立软件", "pinyin": "xiaogouchuanwenjian xgcwj", "repo": "puppy-transfer",
     "dir": "puppy-transfer", "entry": "puppy_transfer.py", "exe": ["puppy-transfer.exe"]},
    {"id": "office", "name": "小狗办公", "desc": "PDF 工具箱/文档/表格/演示",
     "keywords": "pdf office word excel ppt 办公 文档", "kind": "external", "icon": "📄",
     "category": "独立软件", "pinyin": "xiaogoubangong xgbg", "repo": "puppy-office",
     "dir": "puppy-office", "entry": "puppy_office.py", "exe": ["puppy-office.exe"]},
    {"id": "music", "name": "小狗音乐", "desc": "步进音序器/合成器/导出 WAV·MIDI",
     "keywords": "music daw midi wav 音乐 作曲", "kind": "external", "icon": "🎵",
     "category": "独立软件", "pinyin": "xiaogouyinyue xgyy", "repo": "puppy-music",
     "dir": "puppy-music", "entry": "puppy_music.py", "exe": ["puppy-music.exe"]},
    {"id": "browser", "name": "小狗浏览器", "desc": "无广告浏览器：拦截/多标签/阅读模式/无痕",
     "keywords": "browser web chrome 网页 上网 标签 书签", "kind": "external", "icon": "🌐",
     "category": "独立软件", "pinyin": "xiaogouliulanqi xgllq", "repo": "puppy-browser",
     "dir": "puppy-browser", "entry": "puppy_browser.py",
     "exe": ["puppy-browser.exe", "puppy_browser.exe", "小狗浏览器.exe"]},
    {"id": "remote", "name": "小狗远程", "desc": "局域网远程桌面：设备码+验证码+本机确认",
     "keywords": "remote desktop 远程桌面 协助 控制", "kind": "external", "icon": "🖥️",
     "category": "独立软件", "pinyin": "xiaogouyuancheng xgyc", "repo": "puppy-remote",
     "dir": "puppy-remote", "entry": "puppy_remote.py",
     "exe": ["puppy-remote.exe", "puppy_remote.exe", "小狗远程.exe"]},
    {"id": "3d", "name": "小狗三维", "desc": "三维场景/关键帧动画/模型导出（软件渲染）",
     "keywords": "3d blender model animation 三维 建模 动画 渲染", "kind": "external", "icon": "🧊",
     "category": "独立软件", "pinyin": "xiaogousanwei xgsw", "repo": "puppy-3d",
     "dir": "puppy-3d", "entry": "puppy_3d.py",
     "exe": ["puppy-3d.exe", "puppy_3d.exe", "小狗三维.exe"]},
    {"id": "engine", "name": "小狗游戏引擎", "desc": "2D 游戏引擎+场景编辑器，导出独立游戏包",
     "keywords": "game engine godot unity 游戏 引擎 场景", "kind": "external", "icon": "🎮",
     "category": "独立软件", "pinyin": "xiaogouyouxiyinqing xgyxyq", "repo": "puppy-engine",
     "dir": "puppy-engine", "entry": "puppy_engine.py",
     "exe": ["puppy-engine.exe", "puppy_engine.exe", "小狗游戏引擎.exe"]},
    {"id": "ai", "name": "小狗AI", "desc": "本地大模型运行器：聊天/知识库/OpenAI兼容API",
     "keywords": "ai llm chat model 大模型 聊天 知识库 本地", "kind": "external", "icon": "🤖",
     "category": "独立软件", "pinyin": "xiaogouai xgai", "repo": "puppy-ai",
     "dir": "puppy-ai", "entry": "puppy_ai.py",
     "exe": ["puppy-ai.exe", "puppy_ai.exe", "小狗AI.exe"]},
    {"id": "shot", "name": "截图标注", "desc": "区域/全屏截图、贴图悬浮、取色、画框箭头马赛克",
     "keywords": "screenshot snip 截图 标注 贴图 取色 color", "kind": "builtin", "icon": "📸",
     "category": "内置工具", "pinyin": "jietubiaozhu jtbz tietu quse"},
    {"id": "notes", "name": "小狗笔记", "desc": "本地 Markdown 笔记、全文搜索、标签",
     "keywords": "note markdown 笔记 备忘", "kind": "builtin", "icon": "📝",
     "category": "内置工具", "pinyin": "xiaogoubiji xgbj"},
    {"id": "clipboard", "name": "剪贴板历史", "desc": "复制历史、文本片段、搜索、固定常用",
     "keywords": "clipboard copy paste snippet 剪贴板 复制 片段 常用语", "kind": "builtin", "icon": "📋",
     "category": "内置工具", "pinyin": "jiantiebanlishi jtbls wenbenpianduan wbpd"},
    {"id": "files", "name": "文件管理", "desc": "双栏浏览、复制移动、快速预览",
     "keywords": "file manager explorer 文件 双栏 预览", "kind": "builtin", "icon": "🗂️",
     "category": "内置工具", "pinyin": "wenjianguanli wjgl"},
    {"id": "vault", "name": "小狗密码箱", "desc": "本地加密存密码、强密码生成",
     "keywords": "password vault 密码 加密", "kind": "builtin", "icon": "🔐",
     "category": "内置工具", "pinyin": "xiaogoumimaxiang xgmmx"},
]


def get_module(mid: str) -> dict:
    for m in MODULES:
        if m["id"] == mid:
            return m
    raise KeyError(f"未知模块: {mid}（可选: {', '.join(m['id'] for m in MODULES)}）")


def _search_roots(extra_roots=None) -> list[Path]:
    roots: list[Path] = []
    if extra_roots:
        roots += [Path(r) for r in extra_roots]
    env = os.environ.get("PUPPY_SUITE_APPS")
    if env:
        roots += [Path(p) for p in env.split(os.pathsep) if p]
    here = Path(__file__).resolve()
    exe_dir = Path(sys.executable).resolve().parent
    candidates = [
        Path.cwd(), exe_dir, here.parents[2], here.parents[2].parent,
        Path.home() / "workspace" / "your_files",
        Path.home() / "PuppySuite", Path.home() / "小狗工作台",
    ]
    for c in candidates:
        if c not in roots:
            roots.append(c)
    return roots


def find_external(mid: str, extra_roots=None) -> dict:
    """定位已有软件：同目录 exe 优先，其次兄弟目录源码入口。找不到如实说明。"""
    m = get_module(mid)
    if m["kind"] != "external":
        return {"found": True, "builtin": True, "path": None, "how": "内置模块"}
    searched = []
    for root in _search_roots(extra_roots):
        # root 本身、root/<dir>、root 的父级兄弟目录
        for base in (root, root / m["dir"], root.parent / m["dir"]):
            if base in searched:
                continue
            searched.append(base)
            for exe in m["exe"]:
                p = base / exe
                if p.is_file():
                    return {"found": True, "builtin": False, "path": str(p),
                            "how": "exe", "searched": [str(s) for s in searched]}
            entry = base / m["entry"]
            if entry.is_file() and (base / "README.md").exists():
                return {"found": True, "builtin": False, "path": str(entry),
                        "how": "python", "searched": [str(s) for s in searched]}
    return {"found": False, "builtin": False, "path": None, "how": None,
            "searched": [str(s) for s in searched],
            "hint": (f"没找到「{m['name']}」。请把它的 exe（{'/'.join(m['exe'])}）或源码目录（{m['dir']}，"
                     f"入口 {m['entry']}）放到工作台同目录/上级目录，或设置环境变量 "
                     f"PUPPY_SUITE_APPS 指向存放目录。源码仓库: "
                     f"https://github.com/LANGLZQ/{m.get('repo', m['dir'])}")}


def launch_external(mid: str, extra_roots=None, dry_run: bool = False) -> dict:
    info = find_external(mid, extra_roots)
    if info.get("builtin"):
        return {**info, "launched": False, "note": "内置模块，请在工作台内打开"}
    if not info["found"]:
        return {**info, "launched": False}
    cmd = [sys.executable, info["path"]] if info["how"] == "python" else [info["path"]]
    if dry_run:
        return {**info, "launched": False, "cmd": cmd, "note": "dry-run 未真正启动"}
    proc = subprocess.Popen(cmd, cwd=str(Path(info["path"]).parent),
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return {**info, "launched": True, "cmd": cmd, "pid": proc.pid}


# ---------------------------------------------------------------- 设置/收藏/最近
class Settings:
    def __init__(self, path=None):
        self.path = Path(path) if path else data_dir() / "settings.json"
        self.data = {"theme": "light", "favorites": [], "recent": [], "usage": {}}
        if self.path.exists():
            try:
                self.data.update(json.loads(self.path.read_text("utf-8")))
            except Exception:
                pass

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), "utf-8")

    def toggle_favorite(self, mid: str) -> bool:
        favs = self.data["favorites"]
        if mid in favs:
            favs.remove(mid); on = False
        else:
            favs.append(mid); on = True
        self.save(); return on

    def touch_recent(self, mid: str):
        r = [x for x in self.data["recent"] if x != mid]
        r.insert(0, mid)
        self.data["recent"] = r[:12]
        self.record_usage(mid, save=False)
        self.save()

    def record_usage(self, mid: str, when: float | None = None, save: bool = True):
        """学 Lume/Alfred 的使用学习：记次数+最近时间，供 frecency 排序。"""
        import time as _t
        u = self.data.setdefault("usage", {}).setdefault(mid, {"count": 0, "last": 0})
        u["count"] = int(u.get("count", 0)) + 1
        u["last"] = when if when is not None else _t.time()
        if save:
            self.save()
        return u

    def usage_ranking(self, now: float | None = None) -> list[dict]:
        import time as _t
        now = now if now is not None else _t.time()
        rows = [{"id": k, "count": v.get("count", 0), "last": v.get("last", 0),
                 "frecency": frecency_score(v.get("count", 0), v.get("last", 0), now)}
                for k, v in (self.data.get("usage") or {}).items()]
        return sorted(rows, key=lambda r: -r["frecency"])


def frecency_score(count: int, last_ts: float, now: float) -> float:
    """频次×时近衰减（半衰期约7天）：常用且最近用的排前面。"""
    if count <= 0:
        return 0.0
    age_days = max(0.0, (now - (last_ts or now)) / 86400)
    return round(count * (0.5 ** (age_days / 7)), 3)


# ---------------------------------------------------------------- 计算器（学 PowerToys/Raycast）
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod, ast.Pow: operator.pow, ast.USub: operator.neg,
        ast.UAdd: operator.pos}
_FUNCS = {"sqrt": math.sqrt, "abs": abs, "round": round, "min": min, "max": max,
          "sin": math.sin, "cos": math.cos, "tan": math.tan, "log": math.log,
          "log10": math.log10, "floor": math.floor, "ceil": math.ceil}
_CONSTS = {"pi": math.pi, "e": math.e}


def calc(expr: str) -> float:
    expr = expr.strip().replace("×", "*").replace("÷", "/").replace("^", "**")
    if not expr or len(expr) > 200:
        raise ValueError("表达式为空或过长")
    tree = ast.parse(expr, mode="eval")

    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.Name) and node.id in _CONSTS:
            return _CONSTS[node.id]
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            if isinstance(node.op, ast.Pow):
                base, exp = ev(node.left), ev(node.right)
                if abs(exp) > 1000 or (abs(base) > 1 and abs(exp) * math.log10(abs(base)) > 300):
                    raise ValueError("指数/结果过大")
                return base ** exp
            return _OPS[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.operand))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id in _FUNCS and not node.keywords:
            return _FUNCS[node.func.id](*[ev(a) for a in node.args])
        raise ValueError(f"不支持的表达式: {expr}")

    return ev(tree)


# ---------------------------------------------------------------- 笔记
class Notes:
    def __init__(self, folder=None):
        self.folder = Path(folder) if folder else data_dir() / "notes"
        self.folder.mkdir(parents=True, exist_ok=True)

    def _path(self, name: str) -> Path:
        safe = re.sub(r'[\\/:*?"<>|]', "_", name.strip())
        if not safe:
            raise ValueError("笔记名不能为空")
        return self.folder / (safe if safe.endswith(".md") else safe + ".md")

    def create(self, name: str, content: str = "") -> Path:
        p = self._path(name)
        if p.exists():
            raise FileExistsError(f"笔记已存在: {p.name}")
        p.write_text(content, "utf-8")
        return p

    def save(self, name: str, content: str) -> Path:
        p = self._path(name)
        p.write_text(content, "utf-8")
        return p

    def read(self, name: str) -> str:
        return self._path(name).read_text("utf-8")

    def delete(self, name: str):
        self._path(name).unlink()

    def list(self) -> list[dict]:
        out = []
        for p in sorted(self.folder.glob("*.md"), key=lambda x: -x.stat().st_mtime):
            text = p.read_text("utf-8", errors="replace")
            out.append({"name": p.stem, "path": str(p), "chars": len(text),
                        "tags": sorted(set(re.findall(r"#([\w\u4e00-\u9fff-]+)", text))),
                        "mtime": p.stat().st_mtime})
        return out

    def search(self, query: str) -> list[dict]:
        q = query.lower()
        hits = []
        for n in self.list():
            text = Path(n["path"]).read_text("utf-8", errors="replace")
            if q in n["name"].lower() or q in text.lower():
                idx = text.lower().find(q)
                snippet = text[max(0, idx - 30):idx + 60].replace("\n", " ") if idx >= 0 else ""
                hits.append({**n, "snippet": snippet})
        return hits


# ---------------------------------------------------------------- 剪贴板历史
class ClipboardHistory:
    def __init__(self, path=None, cap: int = 200):
        self.path = Path(path) if path else data_dir() / "clipboard.json"
        self.cap = cap
        self.items: list[dict] = []
        if self.path.exists():
            try:
                self.items = json.loads(self.path.read_text("utf-8"))
            except Exception:
                self.items = []

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.items, ensure_ascii=False), "utf-8")

    def add(self, text: str) -> bool:
        text = (text or "").strip("\x00")
        if not text.strip():
            return False
        for it in self.items:
            if it["text"] == text:
                it["time"] = time.time()
                self.items.sort(key=lambda x: (not x["pinned"], -x["time"]))
                self._save(); return False
        self.items.insert(0, {"text": text, "time": time.time(), "pinned": False})
        pinned = [i for i in self.items if i["pinned"]]
        rest = [i for i in self.items if not i["pinned"]][:max(0, self.cap - len(pinned))]
        self.items = pinned + rest
        self.items.sort(key=lambda x: (not x["pinned"], -x["time"]))
        self._save(); return True

    def search(self, query: str = "") -> list[dict]:
        q = query.lower()
        return [i for i in self.items if q in i["text"].lower()]

    def pin(self, text: str, on: bool = True):
        for i in self.items:
            if i["text"] == text:
                i["pinned"] = on
        self.items.sort(key=lambda x: (not x["pinned"], -x["time"]))
        self._save()

    def delete(self, text: str):
        self.items = [i for i in self.items if i["text"] != text]
        self._save()

    def clear(self):
        self.items = [i for i in self.items if i["pinned"]]
        self._save()


# ---------------------------------------------------------------- 文件管理
def list_dir(path) -> list[dict]:
    p = Path(path).expanduser()
    if not p.is_dir():
        raise NotADirectoryError(f"不是文件夹: {p}")
    out = []
    for child in p.iterdir():
        try:
            st = child.stat()
            out.append({"name": child.name, "path": str(child),
                        "is_dir": child.is_dir(),
                        "size": 0 if child.is_dir() else st.st_size,
                        "mtime": st.st_mtime})
        except OSError:
            continue
    out.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))
    return out


def _no_overwrite(dst: Path) -> Path:
    if dst.exists():
        raise FileExistsError(f"目标已存在，不覆盖: {dst}")
    return dst


def copy_item(src, dst_dir) -> str:
    s, d = Path(src), Path(dst_dir) / Path(src).name
    _no_overwrite(d)
    if s.is_dir():
        shutil.copytree(s, d)
    else:
        shutil.copy2(s, d)
    return str(d)


def move_item(src, dst_dir) -> str:
    s, d = Path(src), Path(dst_dir) / Path(src).name
    _no_overwrite(d)
    shutil.move(str(s), str(d))
    return str(d)


def rename_item(src, new_name: str) -> str:
    s = Path(src)
    if "/" in new_name or "\\" in new_name or not new_name.strip():
        raise ValueError("新名字不合法")
    d = _no_overwrite(s.parent / new_name.strip())
    s.rename(d)
    return str(d)


_IMG_EXT = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}
_TEXT_EXT = {".txt", ".md", ".py", ".json", ".csv", ".log", ".ini", ".toml",
             ".yaml", ".yml", ".html", ".css", ".js", ".xml", ".sh", ".bat"}


def preview_file(path, max_chars: int = 4000) -> dict:
    p = Path(path)
    if p.is_dir():
        items = list_dir(p)
        return {"kind": "dir", "text": f"文件夹，共 {len(items)} 项\n" +
                "\n".join(("📁 " if i["is_dir"] else "📄 ") + i["name"] for i in items[:100])}
    ext = p.suffix.lower()
    if ext in _IMG_EXT:
        info = {"kind": "image", "size": p.stat().st_size}
        try:
            from PIL import Image
            with Image.open(p) as im:
                info.update({"format": im.format, "width": im.width, "height": im.height})
        except Exception as e:
            info["note"] = f"无法解析图片尺寸（{e}），装 Pillow 后可看"
        info["text"] = (f"图片 {info.get('format','')} {info.get('width','?')}×"
                        f"{info.get('height','?')}，{info['size']} 字节")
        return info
    if ext == ".zip":
        with zipfile.ZipFile(p) as z:
            names = z.namelist()
        return {"kind": "archive", "text": f"ZIP 共 {len(names)} 项\n" + "\n".join(names[:100])}
    if ext in (".tar", ".tgz") or p.name.endswith(".tar.gz"):
        with tarfile.open(p) as t:
            names = t.getnames()
        return {"kind": "archive", "text": f"TAR 共 {len(names)} 项\n" + "\n".join(names[:100])}
    raw = p.read_bytes()[:65536]
    if b"\x00" in raw[:4096] and ext not in _TEXT_EXT:
        return {"kind": "binary", "text": f"二进制文件，{p.stat().st_size} 字节，不预览内容"}
    text = raw.decode("utf-8", errors="replace")
    return {"kind": "text", "text": text[:max_chars]}


# ---------------------------------------------------------------- 密码箱
# 标准库实现：PBKDF2-HMAC-SHA256 派生密钥 + HMAC 计数器流加密 + Encrypt-then-MAC。
# 诚实说明：这不是 AES/ChaCha 标准算法，强度依赖主密码与迭代次数；
# 后续版本计划引入 cryptography 的 AES-GCM/Argon2。主密码丢失无法恢复。
class Vault:
    ITERATIONS = 390_000

    def __init__(self, path=None):
        self.path = Path(path) if path else data_dir() / "vault.json"

    def exists(self) -> bool:
        return self.path.exists()

    @staticmethod
    def _derive(password: str, salt: bytes, iterations: int) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt,
                                   iterations, dklen=64)

    @staticmethod
    def _crypt(key: bytes, nonce: bytes, data: bytes) -> bytes:
        out = bytearray()
        counter = 0
        while len(out) < len(data):
            out += hmac.new(key[:32], nonce + counter.to_bytes(4, "big"),
                            hashlib.sha256).digest()
            counter += 1
        return bytes(a ^ b for a, b in zip(data, out))

    def _write(self, password: str, entries: list[dict]):
        salt, nonce = secrets.token_bytes(16), secrets.token_bytes(16)
        key = self._derive(password, salt, self.ITERATIONS)
        plain = json.dumps(entries, ensure_ascii=False).encode("utf-8")
        cipher = self._crypt(key, nonce, plain)
        tag = hmac.new(key[32:], salt + nonce + cipher, hashlib.sha256).hexdigest()
        blob = {"version": 1, "kdf": "pbkdf2-hmac-sha256",
                "iterations": self.ITERATIONS,
                "salt": base64.b64encode(salt).decode(),
                "nonce": base64.b64encode(nonce).decode(),
                "cipher": base64.b64encode(cipher).decode(), "tag": tag}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(blob), "utf-8")
        tmp.replace(self.path)

    def create(self, password: str):
        if len(password) < 8:
            raise ValueError("主密码至少 8 位，建议用一句话")
        if self.exists():
            raise FileExistsError("密码箱已存在")
        self._write(password, [])

    def unlock(self, password: str) -> list[dict]:
        if not self.exists():
            raise FileNotFoundError("密码箱还没创建")
        blob = json.loads(self.path.read_text("utf-8"))
        salt = base64.b64decode(blob["salt"]); nonce = base64.b64decode(blob["nonce"])
        cipher = base64.b64decode(blob["cipher"])
        key = self._derive(password, salt, int(blob["iterations"]))
        tag = hmac.new(key[32:], salt + nonce + cipher, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(tag, blob["tag"]):
            raise ValueError("主密码不对，或密码箱文件已损坏")
        return json.loads(self._crypt(key, nonce, cipher).decode("utf-8"))

    def add(self, password: str, name: str, username: str, secret: str, note: str = ""):
        entries = self.unlock(password)
        if any(e["name"] == name for e in entries):
            raise ValueError(f"已存在同名条目: {name}")
        entries.append({"name": name, "username": username, "secret": secret,
                        "note": note, "time": time.time()})
        self._write(password, entries)

    def delete(self, password: str, name: str):
        entries = [e for e in self.unlock(password) if e["name"] != name]
        self._write(password, entries)


def generate_password(length: int = 16, symbols: bool = True) -> str:
    if length < 8:
        raise ValueError("长度至少 8")
    alphabet = string.ascii_letters + string.digits + ("!@#$%^&*-_=+" if symbols else "")
    while True:
        pw = "".join(secrets.choice(alphabet) for _ in range(length))
        if (any(c.islower() for c in pw) and any(c.isupper() for c in pw)
                and any(c.isdigit() for c in pw)):
            return pw


# ---------------------------------------------------------------- 截图/标注
def capture_full(out_path) -> str:
    """全屏截图：优先 Pillow ImageGrab，其次系统工具。失败给明确原因。"""
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    errors = []
    try:
        from PIL import ImageGrab
        img = ImageGrab.grab()
        img.save(out)
        return str(out)
    except Exception as e:
        errors.append(f"Pillow ImageGrab: {e}")
    tools = []
    if sys.platform == "darwin":
        tools = [["screencapture", "-x", str(out)]]
    elif sys.platform.startswith("linux"):
        tools = [["scrot", str(out)], ["gnome-screenshot", "-f", str(out)],
                 ["grim", str(out)], ["import", "-window", "root", str(out)]]
    for cmd in tools:
        if shutil.which(cmd[0]):
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if r.returncode == 0 and out.exists():
                return str(out)
            errors.append(f"{cmd[0]}: {r.stderr.strip()[:200]}")
    raise RuntimeError("截图失败（无可用方式）：" + "；".join(errors) +
                       "。请安装 Pillow，或系统截图工具（Linux: scrot/gnome-screenshot/grim）")


def crop_image(src, dst, box) -> str:
    from PIL import Image
    with Image.open(src) as im:
        x0, y0, x1, y1 = box
        x0, x1 = sorted((max(0, x0), min(im.width, x1)))
        y0, y1 = sorted((max(0, y0), min(im.height, y1)))
        if x1 - x0 < 2 or y1 - y0 < 2:
            raise ValueError("区域太小")
        im.crop((x0, y0, x1, y1)).save(dst)
    return str(dst)


def annotate_image(src, dst, rects=(), arrows=(), texts=(), mosaics=(),
                   color=(255, 40, 40), width: int = 3) -> str:
    """标注：rects/arrows/mosaics 为 (x0,y0,x1,y1)，texts 为 (x,y,文字)。"""
    from PIL import Image, ImageDraw
    with Image.open(src) as im:
        im = im.convert("RGB")
        for (x0, y0, x1, y1) in mosaics:  # 马赛克遮挡
            region = im.crop((x0, y0, x1, y1))
            small = region.resize((max(1, (x1 - x0) // 12), max(1, (y1 - y0) // 12)))
            im.paste(small.resize(region.size, Image.NEAREST), (x0, y0))
        d = ImageDraw.Draw(im)
        for box in rects:
            d.rectangle(box, outline=color, width=width)
        for (x0, y0, x1, y1) in arrows:
            d.line((x0, y0, x1, y1), fill=color, width=width)
            ang = math.atan2(y1 - y0, x1 - x0)
            for da in (2.6, -2.6):
                d.line((x1, y1, x1 + 14 * math.cos(ang + da),
                        y1 + 14 * math.sin(ang + da)), fill=color, width=width)
        for (x, y, text) in texts:
            d.text((x, y), text, fill=color)
        im.save(dst)
    return str(dst)


# ---------------------------------------------------------------- 拼音/模糊搜索
# 学 Listary/Flow Launcher 及中文启动器（LovelyLauncher/Velo 等 GitHub 项目）：
# 输入全拼或首字母即可命中中文名，如 xgllq / liulanqi → 小狗浏览器。
# 内置常用字拼音表（无第三方依赖）；表外汉字退化为原字匹配，不假装全覆盖。
_PINYIN_SRC = (
    "小xiao 狗gou 迅xun 羽yu 下xia 载zai 压ya 缩suo 磁ci 盘pan 清qing 理li 传chuan 文wen 件jian "
    "办ban 公gong 音yin 乐yue 浏liu 览lan 器qi 远yuan 程cheng 三san 维wei 游you 戏xi 引yin 擎qing "
    "截jie 图tu 标biao 注zhu 笔bi 记ji 剪jian 贴tie 板ban 历li 史shi 管guan 密mi 码ma 箱xiang "
    "工gong 作zuo 台tai 搜sou 索suo 快kuai 速su 启qi 动dong 设she 置zhi 帮bang 助zhu 关guan 于yu "
    "会hui 议yi 菜cai 谱pu 购gou 物wu 清qing 单dan 买mai 卖mai 账zhang 号hao 邮you 电dian 话hua "
    "地di 址zhi 时shi 间jian 日ri 期qi 周zhou 月yue 年nian 今jin 明ming 昨zuo 天tian 上shang 午wu "
    "下xia 晚wan 夜ye 学xue 习xi 资zi 料liao 课ke 程cheng 考kao 试shi 论lun 毕bi 业ye 项xiang 目mu "
    "报bao 告gao 总zong 结jie 计ji 划hua 任ren 务wu 待dai 办ban 备bei 忘wang 录lu 照zhao 片pian "
    "视shi 频pin 影ying 片pian 书shu 籍ji 小xiao 说shuo 漫man 画hua 设she 计ji 图tu 纸zhi 模mo 型xing "
    "动dong 画hua 渲xuan 染ran 场chang 景jing 角jiao 色se 关guan 卡ka 代dai 码ma 程cheng 序xu 软ruan "
    "硬ying 驱qu 备bei 份fen 恢hui 复fu 同tong 步bu 云yun 服fu 务wu 客ke 户hu 端duan 网wang 络luo "
    "安an 全quan 防fang 火huo 墙qiang 病bing 毒du 查cha 杀sha 优you 化hua 加jia 速su 监jian 控kong "
    "性xing 能neng 温wen 度du 风feng 扇shan 显xian 卡ka 主zhu 机ji 键jian 鼠shu 标biao 屏ping 幕mu "
    "桌zhuo 面mian 壁bi 纸zhi 主zhu 题ti 字zi 体ti 输shu 入ru 法fa 翻fan 译yi 词ci 典dian 天tian 气qi "
    "新xin 闻wen 股gu 票piao 基ji 金jin 银yin 行hang 支zhi 付fu 宝bao 微wei 信xin 聊liao 天tian 群qun "
    "朋peng 友you 家jia 人ren 公gong 司si 学xue 校xiao 医yi 院yuan 健jian 康kang 运yun 动dong 旅lv 行xing "
    "酒jiu 店dian 机ji 票piao 火huo 车che 地di 铁tie 公gong 交jiao 导dao 航hang 地di 图tu 餐can 厅ting "
    "外wai 卖mai 快kuai 递di 物wu 流liu 仓cang 库ku 发fa 货huo 订ding 单dan 客ke 服fu 售shou 后hou "
    "维wei 修xiu 保bao 养yang 洗xi 车che 停ting 车che 充chong 电dian 加jia 油you 路lu 线xian 交jiao 通tong "
    "重zhong 要yao 紧jin 急ji 普pu 通tong 草cao 稿gao 定ding 稿gao 版ban 本ben 历li 史shi 归gui 档dang "
    "收shou 藏cang 分fen 类lei 标biao 签qian 摘zhai 要yao 全quan 文wen 预yu 览lan 编bian 辑ji 导dao 出chu "
    "导dao 入ru 打da 印yin 扫sao 描miao 识shi 别bie 语yu 音yin 录lu 制zhi 剪jian 辑ji 合he 成cheng 转zhuan 换huan "
    "格ge 式shi 批pi 量liang 重chong 命ming 名ming 替ti 换huan 查cha 找zhao 统tong 计ji 分fen 析xi 图tu 表biao "
    "数shu 据ju 库ku 备bei 份fen 迁qian 移yi 升sheng 级ji 更geng 新xin 修xiu 复fu 检jian 测ce 诊zhen 断duan "
    "日ri 志zhi 错cuo 误wu 警jing 告gao 提ti 示shi 通tong 知zhi 提ti 醒xing 闹nao 钟zhong 计ji 时shi 秒miao 表biao "
    "日ri 历li 行xing 程cheng 纪ji 念nian 生sheng 日ri 节jie 日ri 假jia 期qi 倒dao 计ji 时shi 便bian 签qian "
    "清qing 单dan 清qing 洁jie 整zheng 理li 收shou 纳na 搬ban 家jia 装zhuang 修xiu 家jia 具ju 电dian 器qi"
)
PINYIN = {}
for _tok in _PINYIN_SRC.split():
    if len(_tok) >= 2:
        PINYIN[_tok[0]] = _tok[1:]


def pinyin_of(text: str) -> tuple[str, str]:
    """返回 (全拼连写, 首字母连写)；非汉字原样小写保留。"""
    full, initials = [], []
    for ch in text:
        py = PINYIN.get(ch)
        if py:
            full.append(py); initials.append(py[0])
        elif ch.isalnum():
            full.append(ch.lower()); initials.append(ch.lower())
    return "".join(full), "".join(initials)


def _subsequence(needle: str, hay: str) -> bool:
    it = iter(hay)
    return all(c in it for c in needle)


def match_score(query: str, *texts: str) -> int:
    """匹配打分：0=不匹配。直含>拼音全拼>首字母>模糊子序列（学 Flow/Wox）。"""
    q = query.strip().lower().replace(" ", "")
    if not q:
        return 0
    best = 0
    for text in texts:
        if not text:
            continue
        t = text.lower()
        if q in t.replace(" ", ""):
            best = max(best, 100 if t.startswith(q) else 80)
        full, initials = pinyin_of(text)
        if q.isascii() and q.isalpha():
            if q in full:
                best = max(best, 70)
            elif q in initials:
                best = max(best, 60)
            elif len(q) >= 3 and _subsequence(q, full):
                best = max(best, 40)
        if len(q) >= 2 and _subsequence(q, t.replace(" ", "")):
            best = max(best, 30)
    return best


# ---------------------------------------------------------------- 文本片段
# 学 Raycast/Alfred Snippets：常用语一键复制，支持 {date}/{time}/{datetime}/
# {clipboard}/{cursor} 占位符。本地 JSON，无账号无同步。
class Snippets:
    def __init__(self, path=None):
        self.path = Path(path) if path else data_dir() / "snippets.json"
        self.items: list[dict] = []
        if self.path.exists():
            try:
                self.items = json.loads(self.path.read_text("utf-8"))
            except Exception:
                self.items = []

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.items, ensure_ascii=False, indent=2), "utf-8")

    def add(self, name: str, content: str, keyword: str = "") -> dict:
        name, content = name.strip(), content
        if not name or not content.strip():
            raise ValueError("片段名和内容都不能为空")
        if any(i["name"] == name for i in self.items):
            raise ValueError(f"已存在同名片段: {name}")
        item = {"name": name, "content": content, "keyword": keyword.strip(),
                "time": time.time(), "uses": 0}
        self.items.insert(0, item)
        self._save()
        return item

    def delete(self, name: str) -> bool:
        before = len(self.items)
        self.items = [i for i in self.items if i["name"] != name]
        self._save()
        return len(self.items) < before

    def search(self, query: str = "") -> list[dict]:
        if not query.strip():
            return list(self.items)
        scored = [(match_score(query, i["name"], i["keyword"], i["content"]), i)
                  for i in self.items]
        return [i for s, i in sorted(scored, key=lambda x: -x[0]) if s > 0]

    def expand(self, name: str, clipboard: str = "") -> str:
        for i in self.items:
            if i["name"] == name:
                i["uses"] = i.get("uses", 0) + 1
                self._save()
                return expand_snippet(i["content"], clipboard)
        raise KeyError(f"没有这个片段: {name}")


def expand_snippet(content: str, clipboard: str = "") -> str:
    now = time.localtime()
    out = (content.replace("{datetime}", time.strftime("%Y-%m-%d %H:%M", now))
           .replace("{date}", time.strftime("%Y-%m-%d", now))
           .replace("{time}", time.strftime("%H:%M", now))
           .replace("{clipboard}", clipboard)
           .replace("{cursor}", ""))
    return out


# ---------------------------------------------------------------- 组合动作
# 学 Quicker 动作：把多个模块串成一键组合（如「开工」=办公+笔记+文件）。
# 只启动模块，不执行任意 shell 命令——安全边界写死。
PRESET_ACTIONS = [
    {"name": "开工组合", "steps": ["office", "notes", "files"], "preset": True},
    {"name": "上网组合", "steps": ["browser", "ai"], "preset": True},
    {"name": "创作组合", "steps": ["3d", "engine", "music"], "preset": True},
    {"name": "整理组合", "steps": ["cleaner", "zip", "files"], "preset": True},
]


class Actions:
    def __init__(self, path=None):
        self.path = Path(path) if path else data_dir() / "actions.json"
        self.custom: list[dict] = []
        if self.path.exists():
            try:
                self.custom = json.loads(self.path.read_text("utf-8"))
            except Exception:
                self.custom = []

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.custom, ensure_ascii=False, indent=2), "utf-8")

    def list(self) -> list[dict]:
        return [dict(a) for a in PRESET_ACTIONS] + [dict(a) for a in self.custom]

    def add(self, name: str, steps: list[str]) -> dict:
        name = name.strip()
        steps = [s.strip() for s in steps if s.strip()]
        if not name:
            raise ValueError("动作名不能为空")
        if not (1 <= len(steps) <= 10):
            raise ValueError("组合动作需 1-10 步")
        for s in steps:
            try:
                get_module(s)
            except KeyError:
                raise ValueError(f"未知模块 id: {s}（可选: {', '.join(m['id'] for m in MODULES)}）")
        if any(a["name"] == name for a in self.list()):
            raise ValueError(f"已存在同名动作: {name}")
        item = {"name": name, "steps": steps, "preset": False}
        self.custom.append(item)
        self._save()
        return item

    def delete(self, name: str) -> bool:
        before = len(self.custom)
        self.custom = [a for a in self.custom if a["name"] != name]
        self._save()
        return len(self.custom) < before

    def run(self, name: str, launcher=None) -> list[dict]:
        """依次启动每步；launcher(mid)->dict 可注入（GUI 打开内置模块/测试 dry-run）。"""
        for a in self.list():
            if a["name"] == name:
                results = []
                for mid in a["steps"]:
                    if launcher is not None:
                        r = launcher(mid)
                    elif get_module(mid)["kind"] == "builtin":
                        r = {"id": mid, "launched": False, "builtin": True,
                             "note": "内置模块需在工作台内打开"}
                    else:
                        r = launch_external(mid)
                    results.append({"id": mid, **(r or {})})
                return results
        raise KeyError(f"没有这个组合动作: {name}")


# ---------------------------------------------------------------- 取色器
# 学 PowerToys Color Picker / Snipaste 取色：HEX/RGB/HSL 三格式 + 历史在 GUI 侧。
def format_color(rgb) -> dict:
    r, g, b = (max(0, min(255, int(c))) for c in rgb[:3])
    import colorsys
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    return {"rgb": (r, g, b), "hex": f"#{r:02X}{g:02X}{b:02X}",
            "rgb_text": f"rgb({r}, {g}, {b})",
            "hsl_text": f"hsl({round(h * 360)}, {round(s * 100)}%, {round(l * 100)}%)"}


def parse_color(text: str) -> dict:
    t = text.strip().lstrip("#")
    if re.fullmatch(r"[0-9a-fA-F]{6}", t):
        return format_color(tuple(int(t[i:i + 2], 16) for i in (0, 2, 4)))
    m = re.fullmatch(r"rgb\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)\s*\)", text.strip(), re.I)
    if m:
        return format_color(tuple(int(x) for x in m.groups()))
    raise ValueError(f"认不出颜色格式: {text}（支持 #RRGGBB 或 rgb(r,g,b)）")


def color_at_image(path, x: int, y: int) -> dict:
    from PIL import Image
    with Image.open(path) as im:
        im = im.convert("RGB")
        if not (0 <= x < im.width and 0 <= y < im.height):
            raise ValueError(f"坐标 ({x},{y}) 超出图片 {im.width}×{im.height}")
        return {**format_color(im.getpixel((x, y))), "x": x, "y": y}


def scale_box(box, scale: float, orig_size) -> tuple:
    """画布选区坐标 → 原图坐标（区域截图用），自动钳制到图内。"""
    if scale <= 0:
        raise ValueError("缩放比必须为正")
    w, h = orig_size
    x0, y0, x1, y1 = (round(v / scale) for v in box)
    x0, x1 = sorted((max(0, min(w, x0)), max(0, min(w, x1))))
    y0, y1 = sorted((max(0, min(h, y0)), max(0, min(h, y1))))
    if x1 - x0 < 2 or y1 - y0 < 2:
        raise ValueError("选区太小")
    return (x0, y0, x1, y1)


# ---------------------------------------------------------------- 单位换算（搜索框内）
# 学 PowerToys Run：输入 "10 km to mi" / "100 c to f" / "1 gb to mb" 直接出结果。
_UNITS = {  # 单位 -> (类别, 换算到基准的倍率)
    "mm": ("len", 0.001), "cm": ("len", 0.01), "m": ("len", 1.0), "km": ("len", 1000.0),
    "in": ("len", 0.0254), "ft": ("len", 0.3048), "mi": ("len", 1609.344),
    "g": ("mass", 0.001), "kg": ("mass", 1.0), "lb": ("mass", 0.45359237), "t": ("mass", 1000.0),
    "b": ("data", 1.0), "kb": ("data", 1024.0), "mb": ("data", 1024.0 ** 2),
    "gb": ("data", 1024.0 ** 3), "tb": ("data", 1024.0 ** 4),
    "s": ("time", 1.0), "min": ("time", 60.0), "h": ("time", 3600.0), "day": ("time", 86400.0),
}
_UNIT_ALIAS = {"公里": "km", "米": "m", "厘米": "cm", "毫米": "mm", "英里": "mi",
               "千克": "kg", "公斤": "kg", "克": "g", "斤": None, "磅": "lb",
               "小时": "h", "分钟": "min", "秒": "s", "天": "day"}


def convert_unit(expr: str) -> str | None:
    m = re.fullmatch(r"\s*(-?[\d.]+)\s*([a-zA-Z]+|公里|厘米|毫米|英里|千克|公斤|小时|分钟|米|克|磅|秒|天)"
                     r"\s*(?:to|->|=|转|换算成?)\s*([a-zA-Z]+|公里|厘米|毫米|英里|千克|公斤|小时|分钟|米|克|磅|秒|天)\s*",
                     expr.strip())
    if not m or (m.group(2).lower() in ("c", "f") and m.group(3).lower() in ("c", "f")):
        # 温度单独处理
        m2 = re.fullmatch(r"\s*(-?[\d.]+)\s*°?([cfCF])\s*(?:to|->|=|转)\s*°?([cfCF])\s*", expr.strip())
        if not m2:
            return None
        v, a, b = float(m2.group(1)), m2.group(2).lower(), m2.group(3).lower()
        if a == b:
            return f"{v:g}°{a.upper()} = {v:g}°{b.upper()}"
        out = v * 9 / 5 + 32 if a == "c" else (v - 32) * 5 / 9
        return f"{v:g}°{a.upper()} = {out:.2f}°{b.upper()}"
    v = float(m.group(1))
    a = _UNIT_ALIAS.get(m.group(2), m.group(2).lower())
    b = _UNIT_ALIAS.get(m.group(3), m.group(3).lower())
    if a not in _UNITS or b not in _UNITS or _UNITS[a][0] != _UNITS[b][0]:
        return None
    out = v * _UNITS[a][1] / _UNITS[b][1]
    return f"{v:g} {m.group(2)} = {out:.6g} {m.group(3)}"


# ---------------------------------------------------------------- 快速链接（学 Raycast Quicklinks / Flow 关键词）
class Quicklinks:
    """常用网址/路径一键开：名称+关键词+目标（http/https 或本地路径），可含 {query} 占位。只打开，不执行命令。"""
    def __init__(self, path=None):
        self.path = Path(path) if path else data_dir() / "quicklinks.json"
    def _load(self) -> list[dict]:
        try: return json.loads(self.path.read_text(encoding="utf-8"))
        except Exception: return []
    def _save(self, items):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    @staticmethod
    def _check_target(target: str) -> str:
        t = str(target).strip()
        if not t: raise ValueError("目标不能为空")
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", t) and not t.lower().startswith(("http://", "https://")) and not re.match(r"^[a-zA-Z]:[\\/]", t):
            raise ValueError("只允许 http/https 链接或本地路径（防危险协议）")
        return t
    def add(self, name: str, target: str, keyword: str = "") -> dict:
        name = str(name).strip()
        if not name: raise ValueError("名称不能为空")
        item = {"name": name, "target": self._check_target(target), "keyword": str(keyword).strip()}
        items = [i for i in self._load() if i["name"] != name] + [item]
        self._save(items); return item
    def list(self) -> list[dict]: return self._load()
    def delete(self, name: str) -> bool:
        items = self._load(); kept = [i for i in items if i["name"] != name]
        if len(kept) == len(items): return False
        self._save(kept); return True
    def search(self, query: str) -> list[dict]:
        q = query.strip().lower()
        if not q: return self.list()
        return [i for i in self.list() if match_score(q, i["name"], i["keyword"], i["target"])
                or q in i["name"].lower() or q == i["keyword"].lower()]
    def resolve(self, name_or_keyword: str, query: str = "") -> str:
        for i in self.list():
            if name_or_keyword in (i["name"], i["keyword"]) and name_or_keyword:
                return i["target"].replace("{query}", urllib.parse.quote(query))
        raise ValueError(f"没找到快速链接：{name_or_keyword}")

# ---------------------------------------------------------------- 文件索引（学 Everything/Flow：先建索引再秒搜）
class FileIndex:
    """有界文件名索引：指定目录递归（跳隐藏/依赖目录、限条数），缓存 JSON，搜索走缓存不再全盘走。"""
    SKIP = {"node_modules", "__pycache__", ".venv", ".git", "dist", "build"}
    def __init__(self, path=None):
        self.path = Path(path) if path else data_dir() / "file-index.json"
    def build(self, roots, max_files: int = 50000, max_depth: int = 6) -> dict:
        entries = []
        for root in roots:
            root = Path(root).expanduser()
            if not root.exists(): continue
            for dirpath, dirnames, filenames in os.walk(root):
                depth = len(Path(dirpath).relative_to(root).parts) if dirpath != str(root) else 0
                if depth >= max_depth: dirnames[:] = []
                dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in self.SKIP]
                for name in filenames:
                    p = Path(dirpath) / name
                    try: size = p.stat().st_size
                    except OSError: size = 0
                    entries.append({"name": name, "path": str(p), "size": size})
                    if len(entries) >= max_files: break
                if len(entries) >= max_files: break
        data = {"built_at": time.strftime("%Y-%m-%d %H:%M:%S"), "roots": [str(r) for r in roots], "entries": entries}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return {"count": len(entries), "built_at": data["built_at"], "roots": data["roots"]}
    def _load(self) -> dict:
        try: return json.loads(self.path.read_text(encoding="utf-8"))
        except Exception: return {"entries": []}
    def stats(self) -> dict:
        d = self._load(); return {"count": len(d.get("entries", [])), "built_at": d.get("built_at", ""), "roots": d.get("roots", [])}
    def search(self, query: str, limit: int = 20) -> list[dict]:
        q = query.strip().lower()
        if not q: return []
        scored = []
        for e in self._load().get("entries", []):
            if q in e["name"].lower(): scored.append((90, e))
            elif match_score(q, Path(e["name"]).stem) >= 60: scored.append((match_score(q, Path(e["name"]).stem), e))
        return [e for _, e in sorted(scored, key=lambda x: -x[0])[:limit]]

_PREFIXES = {"app": "module", "模块": "module", "note": "note", "笔记": "note",
             "file": "file", "文件": "file", "link": "quicklink", "链接": "quicklink",
             "snippet": "snippet", "片段": "snippet", "action": "action", "组合": "action"}


# ---------------------------------------------------------------- 全局搜索
def global_search(query: str, notes: Notes | None = None, file_roots=None,
                  limit: int = 30, snippets: Snippets | None = None,
                  actions: Actions | None = None, quicklinks: Quicklinks | None = None,
                  file_index: FileIndex | None = None, settings=None) -> list[dict]:
    """一个框搜全部（学 uTools/Raycast）：模块(拼音/模糊)、计算、换算、片段、组合、笔记、文件。"""
    q = query.strip()
    if not q:
        return []
    only = None  # 前缀过滤（学 PowerToys Command Palette 前缀）：app:/note:/file:/link:/snippet:/action:
    m = re.match(r"^([a-zA-Z\u4e00-\u9fff]+)[:：]\s*(.+)$", q)
    if m and m.group(1).lower() in _PREFIXES:
        only, q = _PREFIXES[m.group(1).lower()], m.group(2).strip()
    results: list[dict] = []
    ql = q.lower()
    scored = []
    for m in MODULES:
        score = match_score(q, m["name"], m["desc"], m["keywords"], m["id"], m.get("pinyin", ""))
        if score and settings is not None:
            # 学 PowerToys Command Palette Pin / Raycast 常用置顶：收藏与最近用过的模块优先
            data = getattr(settings, "data", {}) or {}
            if m["id"] in data.get("favorites", []):
                score += 30
            elif m["id"] in data.get("recent", []):
                score += 15
            u = (data.get("usage") or {}).get(m["id"]) or {}
            if u:
                import time as _t
                score += min(20, frecency_score(u.get("count", 0), u.get("last", 0), _t.time()) * 2)
        if score:
            scored.append((score, {"type": "module", "id": m["id"],
                                   "title": f"{m.get('icon', '')} {m['name']}",
                                   "detail": m["desc"]}))
    module_results = scored  # 与片段/组合一起按分排序，避免模糊命中压住精确片段
    conv = convert_unit(q)
    if conv:
        results.append({"type": "calc", "id": "convert", "title": f"= {conv.split('= ', 1)[-1]}",
                        "detail": f"换算 {conv}"})
    elif re.fullmatch(r"[\d\s\+\-\*/\(\)\.\%\^×÷a-z]+", ql) and any(c.isdigit() for c in q):
        try:
            results.append({"type": "calc", "id": "calc", "title": f"= {calc(q):g}",
                            "detail": f"计算 {q}"})
        except Exception:
            pass
    snippets = snippets if snippets is not None else Snippets()
    for sn in snippets.search(q)[:5]:
        score = match_score(q, sn["name"], sn["keyword"])
        if sn["keyword"] and ql == sn["keyword"].lower():
            score = 95  # 关键词精确命中优先（Raycast snippet keyword 语义）
        module_results.append((score, {"type": "snippet", "id": sn["name"],
                                       "title": f"✂️ {sn['name']}",
                                       "detail": sn["content"][:60].replace("\n", " ")}))
    actions = actions if actions is not None else Actions()
    for a in actions.list():
        score = match_score(q, a["name"], " ".join(a["steps"]))
        if score:
            names = "、".join(get_module(s)["name"] for s in a["steps"])
            module_results.append((score, {"type": "action", "id": a["name"],
                                           "title": f"⚡ {a['name']}",
                                           "detail": f"组合启动：{names}"}))
    results = [r for _, r in sorted(module_results, key=lambda x: -x[0])] + results
    notes = notes or Notes()
    for n in notes.search(q)[:8]:
        results.append({"type": "note", "id": n["name"], "title": f"📝 {n['name']}",
                        "detail": n["snippet"]})
    roots = [Path(r) for r in (file_roots or [Path.home()])]
    found = 0
    for root in roots:
        if not root.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            depth = len(Path(dirpath).relative_to(root).parts) if dirpath != str(root) else 0
            if depth >= 3:
                dirnames[:] = []
            dirnames[:] = [d for d in dirnames if not d.startswith(".")
                           and d not in ("node_modules", "__pycache__", ".venv")]
            for name in filenames:
                if ql in name.lower() or match_score(q, Path(name).stem) >= 60:
                    results.append({"type": "file", "id": str(Path(dirpath) / name),
                                    "title": f"📄 {name}", "detail": dirpath})
                    found += 1
                    if found >= 10:
                        break
            if found >= 10:
                break
    ql_links = quicklinks if quicklinks is not None else Quicklinks()
    for link in ql_links.search(q)[:5]:
        results.append({"type": "quicklink", "id": link["name"],
                        "title": f"🔗 {link['name']}", "detail": link["target"]})
    idx = file_index if file_index is not None else FileIndex()
    if idx.stats()["count"]:
        seen = {r["id"] for r in results if r["type"] == "file"}
        for e in idx.search(q, limit=10):
            if e["path"] not in seen:
                results.append({"type": "file", "id": e["path"],
                                "title": f"📄 {e['name']}", "detail": e["path"]})
    if only:
        results = [r for r in results if r["type"] == only]
    return results[:limit]


_GROUP_LABELS = [("module", "模块"), ("calc", "计算"), ("snippet", "文本片段"),
                 ("action", "组合动作"), ("note", "笔记"), ("file", "文件"),
                 ("quicklink", "快速链接")]

def group_search_results(results: list[dict]) -> list[dict]:
    """按来源分组（学 PowerToys 0.103 Command Palette / Raycast 2 分组结果）：
    返回 [{type,label,items}]，组内保持原排序，空组不出现，未知类型归入「其他」。"""
    groups = []
    for typ, label in _GROUP_LABELS:
        items = [r for r in results if r.get("type") == typ]
        if items:
            groups.append({"type": typ, "label": label, "items": items})
    known = {t for t, _ in _GROUP_LABELS}
    other = [r for r in results if r.get("type") not in known]
    if other:
        groups.append({"type": "other", "label": "其他", "items": other})
    return groups
