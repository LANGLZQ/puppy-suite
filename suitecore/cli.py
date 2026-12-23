"""小狗工作台 CLI。"""
from __future__ import annotations

import argparse
import getpass
import os
import sys
from pathlib import Path

from . import __version__
from . import core


def _vault_pw() -> str:
    return os.environ.get("PUPPY_SUITE_VAULT_PW") or getpass.getpass("主密码: ")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="puppy-suite", description="小狗工作台：旗舰套件统一入口（无广告无会员）")
    sub = ap.add_subparsers(dest="cmd")

    sub.add_parser("gui", help="打开图形界面")
    sub.add_parser("modules", help="列出全部模块及定位状态")
    p = sub.add_parser("launch", help="启动已有软件模块"); p.add_argument("id"); p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("search", help="全局搜索：模块/计算/笔记/文件"); p.add_argument("query"); p.add_argument("--root", default=None); p.add_argument("--group", action="store_true", help="按来源分组显示")
    p = sub.add_parser("calc", help="计算器"); p.add_argument("expr")

    p = sub.add_parser("note", help="笔记"); p.add_argument("action", choices=["add", "list", "search", "show", "delete"])
    p.add_argument("name", nargs="?"); p.add_argument("content", nargs="?", default="")
    p = sub.add_parser("clip", help="剪贴板历史"); p.add_argument("action", choices=["add", "list", "search", "pin", "clear"])
    p.add_argument("text", nargs="?", default="")
    p = sub.add_parser("vault", help="密码箱"); p.add_argument("action", choices=["init", "add", "list", "get", "delete", "gen"])
    p.add_argument("name", nargs="?"); p.add_argument("--user", default=""); p.add_argument("--length", type=int, default=16)

    p = sub.add_parser("files", help="文件管理"); p.add_argument("action", choices=["list", "preview", "cp", "mv", "rename"])
    p.add_argument("src"); p.add_argument("dst", nargs="?")
    p = sub.add_parser("shot", help="截图/标注"); p.add_argument("action", choices=["full", "crop", "annotate"])
    p.add_argument("src"); p.add_argument("dst", nargs="?"); p.add_argument("--box", default="")
    p = sub.add_parser("snippet", help="文本片段（常用语，支持 {date}/{time}/{clipboard}）")
    p.add_argument("action", choices=["add", "list", "search", "expand", "delete"])
    p.add_argument("name", nargs="?"); p.add_argument("content", nargs="?", default="")
    p.add_argument("--keyword", default="")
    p = sub.add_parser("action", help="组合动作（一键启动多个模块，学 Quicker）")
    p.add_argument("action", choices=["list", "add", "run", "delete"])
    p.add_argument("name", nargs="?"); p.add_argument("steps", nargs="?", default="",
                   help="add 时逗号分隔模块 id，如 office,notes,files")
    p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("color", help="取色：color <图片> <x> <y> 或 color --parse '#2F7CF6'")
    p.add_argument("src", nargs="?"); p.add_argument("x", nargs="?", type=int)
    p.add_argument("y", nargs="?", type=int); p.add_argument("--parse", default="")
    p = sub.add_parser("link", help="快速链接（常用网址/路径，目标可含 {query}）")
    p.add_argument("action", choices=["add", "list", "search", "open", "delete"])
    p.add_argument("name", nargs="?"); p.add_argument("target", nargs="?", default="")
    p.add_argument("--keyword", default=""); p.add_argument("--query", default="")
    p = sub.add_parser("index", help="文件索引（学 Everything：建一次秒搜文件名）")
    p.add_argument("action", choices=["build", "search", "stats"])
    p.add_argument("arg", nargs="?", default="")
    p = sub.add_parser("usage", help="使用学习排行（frecency，学 Lume/Alfred）"); p.add_argument("action", choices=["list","record"], nargs="?", default="list"); p.add_argument("id", nargs="?")
    sub.add_parser("version", help="版本号")

    args = ap.parse_args(argv)
    try:
        if args.cmd in (None, "gui"):
            from .gui import run_gui
            run_gui(); return 0
        if args.cmd == "link":
            links = core.Quicklinks()
            if args.action == "add":
                print(links.add(args.name, args.target, args.keyword))
            elif args.action in ("list", "search"):
                for i in links.search(args.name or ""):
                    print(f"{i['name']}  [{i['keyword']}]  {i['target']}")
            elif args.action == "open":
                url = links.resolve(args.name, args.query); print(url)
                import webbrowser; webbrowser.open(url)
            elif args.action == "delete":
                print("已删除" if links.delete(args.name) else "没找到")
            return 0
        if args.cmd == "index":
            idx = core.FileIndex()
            if args.action == "build":
                roots = [r for r in args.arg.split(",") if r] or [str(Path.home())]
                print(idx.build(roots))
            elif args.action == "search":
                for e in idx.search(args.arg): print(e["path"])
            else: print(idx.stats())
            return 0
        if args.cmd == "usage":
            st = core.Settings()
            if args.action == "record":
                print(st.record_usage(args.id))
            else:
                for r in st.usage_ranking():
                    print(f"{r['id']:12} 用过{r['count']}次 frecency={r['frecency']}")
            return 0
        if args.cmd == "version":
            print(f"小狗工作台 puppy-suite v{__version__}"); return 0
        if args.cmd == "modules":
            for m in core.MODULES:
                info = core.find_external(m["id"])
                state = "内置" if info.get("builtin") else (
                    f"已找到 {info['path']}" if info["found"] else "未找到（见 launch 提示）")
                print(f"{m['id']:10} {m['name']}  {m['desc']}  [{state}]")
            return 0
        if args.cmd == "launch":
            r = core.launch_external(args.id, dry_run=args.dry_run)
            print(r if r.get("launched") or args.dry_run else r.get("hint") or r.get("note") or r)
            return 0 if (r.get("launched") or args.dry_run or r.get("builtin")) else 1
        if args.cmd == "search":
            roots = [args.root] if args.root else None
            results = core.global_search(args.query, file_roots=roots,
                                         settings=core.Settings())
            if getattr(args, "group", False):
                for g in core.group_search_results(results):
                    print(f"── {g['label']} ──")
                    for r in g["items"]:
                        print(f"  {r['title']}  {r['detail']}")
            else:
                for r in results:
                    print(f"[{r['type']}] {r['title']}  {r['detail']}")
            return 0
        if args.cmd == "calc":
            print(f"{args.expr} = {core.calc(args.expr):g}"); return 0
        if args.cmd == "note":
            notes = core.Notes()
            if args.action == "add":
                print(notes.create(args.name, args.content))
            elif args.action == "list":
                for n in notes.list():
                    print(f"{n['name']}  {n['chars']}字  标签:{','.join(n['tags'])}")
            elif args.action == "search":
                for n in notes.search(args.name):
                    print(f"{n['name']}: {n['snippet']}")
            elif args.action == "show":
                print(notes.read(args.name))
            elif args.action == "delete":
                notes.delete(args.name); print("已删除")
            return 0
        if args.cmd == "clip":
            hist = core.ClipboardHistory()
            if args.action == "add":
                print("已记录" if hist.add(args.text) else "已存在/为空")
            elif args.action in ("list", "search"):
                for i in hist.search(args.text if args.action == "search" else ""):
                    print(("📌 " if i["pinned"] else "   ") + i["text"][:120])
            elif args.action == "pin":
                hist.pin(args.text); print("已固定")
            elif args.action == "clear":
                hist.clear(); print("已清空（固定项保留）")
            return 0
        if args.cmd == "vault":
            vault = core.Vault()
            if args.action == "gen":
                print(core.generate_password(args.length)); return 0
            pw = _vault_pw()
            if args.action == "init":
                vault.create(pw); print("密码箱已创建（主密码丢失无法恢复，请记牢）")
            elif args.action == "add":
                secret = os.environ.get("PUPPY_SUITE_SECRET") or getpass.getpass("要保存的密码: ")
                vault.add(pw, args.name, args.user, secret); print("已保存")
            elif args.action == "list":
                for e in vault.unlock(pw):
                    print(f"{e['name']}  账号:{e['username']}")
            elif args.action == "get":
                for e in vault.unlock(pw):
                    if e["name"] == args.name:
                        print(e["secret"]); return 0
                print("没有这个条目"); return 1
            elif args.action == "delete":
                vault.delete(pw, args.name); print("已删除")
            return 0
        if args.cmd == "files":
            if args.action == "list":
                for i in core.list_dir(args.src):
                    print(("📁 " if i["is_dir"] else "📄 ") + f"{i['name']}  {i['size']}")
            elif args.action == "preview":
                print(core.preview_file(args.src)["text"])
            elif args.action == "cp":
                print(core.copy_item(args.src, args.dst))
            elif args.action == "mv":
                print(core.move_item(args.src, args.dst))
            elif args.action == "rename":
                print(core.rename_item(args.src, args.dst))
            return 0
        if args.cmd == "shot":
            if args.action == "full":
                print(core.capture_full(args.src))
            elif args.action in ("crop", "annotate"):
                box = tuple(int(x) for x in args.box.split(","))
                if len(box) != 4:
                    raise ValueError("--box 格式: x0,y0,x1,y1")
                if args.action == "crop":
                    print(core.crop_image(args.src, args.dst, box))
                else:
                    print(core.annotate_image(args.src, args.dst, rects=[box]))
            return 0
        if args.cmd == "snippet":
            sn = core.Snippets()
            if args.action == "add":
                sn.add(args.name, args.content, args.keyword); print(f"已保存片段「{args.name}」")
            elif args.action in ("list", "search"):
                for i in sn.search(args.name if args.action == "search" else ""):
                    print(f"{i['name']}  [{i['keyword']}]  {i['content'][:80]}")
            elif args.action == "expand":
                print(sn.expand(args.name))
            elif args.action == "delete":
                print("已删除" if sn.delete(args.name) else "没有这个片段")
            return 0
        if args.cmd == "action":
            ac = core.Actions()
            if args.action == "list":
                for a in ac.list():
                    print(f"{a['name']}  {'预置' if a.get('preset') else '自建'}  "
                          f"{' → '.join(core.get_module(s)['name'] for s in a['steps'])}")
            elif args.action == "add":
                ac.add(args.name, args.steps.split(",")); print(f"已保存组合动作「{args.name}」")
            elif args.action == "run":
                launcher = (lambda mid: core.launch_external(mid, dry_run=True)
                            if core.get_module(mid)["kind"] == "external"
                            else {"builtin": True, "note": "内置模块需在工作台内打开"}) \
                    if args.dry_run else None
                for r in ac.run(args.name, launcher=launcher):
                    print(r["id"], "已启动" if r.get("launched") else (r.get("hint") or r.get("note") or r))
            elif args.action == "delete":
                print("已删除（预置动作不可删）" if ac.delete(args.name) else "没有这个自建动作")
            return 0
        if args.cmd == "color":
            c = core.parse_color(args.parse) if args.parse else core.color_at_image(args.src, args.x, args.y)
            print(f"{c['hex']}  {c['rgb_text']}  {c['hsl_text']}")
            return 0
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
