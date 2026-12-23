import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from suitecore import core  # noqa: E402


class SuiteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        os.environ["PUPPY_SUITE_DATA"] = str(self.root / "data")

    def tearDown(self):
        self.tmp.cleanup()
        os.environ.pop("PUPPY_SUITE_DATA", None)

    def test_modules_sixteen(self):
        self.assertEqual(len(core.MODULES), 16)
        kinds = [m["kind"] for m in core.MODULES]
        self.assertEqual(kinds.count("external"), 11)  # 原六款 + 浏览器/远程/三维/引擎/AI
        self.assertEqual(kinds.count("builtin"), 5)
        ids = [m["id"] for m in core.MODULES]
        self.assertEqual(len(ids), len(set(ids)))
        for mid in ("browser", "remote", "3d", "engine", "ai"):
            m = core.get_module(mid)
            self.assertTrue(m["entry"].endswith(".py") and m["exe"] and m["pinyin"])

    def test_find_external_sibling_source(self):
        apps = self.root / "apps"
        d = apps / "zip-tool"; d.mkdir(parents=True)
        (d / "zip_tool.py").write_text("# x"); (d / "README.md").write_text("x")
        info = core.find_external("zip", extra_roots=[apps])
        self.assertTrue(info["found"]); self.assertEqual(info["how"], "python")
        r = core.launch_external("zip", extra_roots=[apps], dry_run=True)
        self.assertEqual(r["cmd"][1], str(d / "zip_tool.py"))

    def test_find_external_exe_priority_and_missing_hint(self):
        apps = self.root / "apps2"; apps.mkdir()
        (apps / "puppy-music.exe").write_bytes(b"MZ")
        info = core.find_external("music", extra_roots=[apps])
        self.assertEqual(info["how"], "exe")
        missing = core.find_external("office", extra_roots=[self.root / "nowhere"])
        # 本机 your_files 可能真有 puppy-office；只断言结构
        self.assertIn("found", missing)
        if not missing["found"]:
            self.assertIn("PUPPY_SUITE_APPS", missing["hint"])

    def test_calc(self):
        self.assertEqual(core.calc("1+2*3"), 7)
        self.assertEqual(core.calc("(10-4)/2"), 3)
        self.assertAlmostEqual(core.calc("sqrt(9)+pi"), 3 + 3.141592653589793)
        with self.assertRaises(Exception):
            core.calc("__import__('os')")

    def test_notes_crud_search_tags(self):
        notes = core.Notes(self.root / "notes")
        notes.create("会议", "讨论小狗工作台 #工作 #重要")
        notes.create("菜谱", "番茄炒蛋")
        self.assertEqual(len(notes.list()), 2)
        hits = notes.search("工作台")
        self.assertEqual(hits[0]["name"], "会议")
        self.assertIn("工作", hits[0]["tags"])
        notes.save("会议", "改过了")
        self.assertEqual(notes.read("会议"), "改过了")
        notes.delete("菜谱")
        self.assertEqual(len(notes.list()), 1)
        with self.assertRaises(FileExistsError):
            notes.create("会议")

    def test_clipboard_history(self):
        hist = core.ClipboardHistory(self.root / "clip.json", cap=3)
        self.assertTrue(hist.add("第一条"))
        self.assertFalse(hist.add("第一条"))  # 去重
        hist.add("第二条 abc"); hist.add("第三条"); hist.add("第四条")
        self.assertLessEqual(len(hist.items), 3)
        hist.pin("第四条")
        hist.clear()
        self.assertEqual([i["text"] for i in hist.items], ["第四条"])
        self.assertEqual(len(hist.search("四")), 1)

    def test_files_ops_and_preview(self):
        a = self.root / "a"; b = self.root / "b"; a.mkdir(); b.mkdir()
        (a / "hello.txt").write_text("你好工作台", "utf-8")
        items = core.list_dir(a)
        self.assertEqual(items[0]["name"], "hello.txt")
        self.assertIn("你好", core.preview_file(a / "hello.txt")["text"])
        dst = core.copy_item(a / "hello.txt", b)
        self.assertTrue(Path(dst).exists())
        with self.assertRaises(FileExistsError):
            core.copy_item(a / "hello.txt", b)  # 不覆盖
        moved = core.move_item(a / "hello.txt", b / ".." / "b2") if False else None
        renamed = core.rename_item(dst, "hi.txt")
        self.assertTrue(Path(renamed).exists())
        with self.assertRaises(ValueError):
            core.rename_item(renamed, "../evil.txt")

    def test_preview_archive_and_binary(self):
        import zipfile
        z = self.root / "x.zip"
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("a.txt", "hi")
        self.assertIn("a.txt", core.preview_file(z)["text"])
        binf = self.root / "x.bin"; binf.write_bytes(b"\x00\x01\x02" * 100)
        self.assertEqual(core.preview_file(binf)["kind"], "binary")

    def test_vault_roundtrip_and_wrong_password(self):
        vault = core.Vault(self.root / "vault.json")
        vault.ITERATIONS = 10_000  # 测试加速；正式默认 390000
        with self.assertRaises(ValueError):
            vault.create("short")
        vault.create("correct horse battery")
        vault.add("correct horse battery", "邮箱", "me@example.com", "s3cret!")
        entries = vault.unlock("correct horse battery")
        self.assertEqual(entries[0]["secret"], "s3cret!")
        raw = (self.root / "vault.json").read_text()
        self.assertNotIn("s3cret", raw)  # 明文不落盘
        with self.assertRaises(ValueError):
            vault.unlock("wrong password")
        vault.delete("correct horse battery", "邮箱")
        self.assertEqual(vault.unlock("correct horse battery"), [])

    def test_generate_password(self):
        pw = core.generate_password(20)
        self.assertEqual(len(pw), 20)
        self.assertTrue(any(c.isdigit() for c in pw))

    def test_annotate_crop_mosaic(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("无 Pillow")
        src = self.root / "img.png"
        Image.new("RGB", (200, 120), (10, 20, 30)).save(src)
        out = core.annotate_image(src, self.root / "a.png", rects=[(10, 10, 100, 80)],
                                  arrows=[(20, 100, 180, 20)], texts=[(12, 12, "hi")],
                                  mosaics=[(120, 60, 190, 110)])
        self.assertTrue(Path(out).exists())
        cropped = core.crop_image(src, self.root / "c.png", (0, 0, 50, 40))
        with Image.open(cropped) as im:
            self.assertEqual(im.size, (50, 40))
        info = core.preview_file(src)
        self.assertEqual((info["width"], info["height"]), (200, 120))

    def test_global_search(self):
        notes = core.Notes(self.root / "notes2")
        notes.create("购物", "买狗粮")
        files = self.root / "files"; files.mkdir()
        (files / "狗粮清单.txt").write_text("x")
        r = core.global_search("压缩", notes=notes, file_roots=[files])
        self.assertTrue(any(x["type"] == "module" and x["id"] == "zip" for x in r))
        r = core.global_search("2+3*4", notes=notes, file_roots=[files])
        self.assertTrue(any(x["type"] == "calc" and "14" in x["title"] for x in r))
        r = core.global_search("狗粮", notes=notes, file_roots=[files])
        types = {x["type"] for x in r}
        self.assertIn("note", types); self.assertIn("file", types)

    def test_settings_favorites_recent(self):
        s = core.Settings(self.root / "settings.json")
        self.assertTrue(s.toggle_favorite("zip"))
        self.assertFalse(s.toggle_favorite("zip"))
        s.touch_recent("music"); s.touch_recent("zip"); s.touch_recent("music")
        self.assertEqual(s.data["recent"][:2], ["music", "zip"])

    def test_new_modules_find_and_missing_hint(self):
        apps = self.root / "apps3"
        for d, entry in [("puppy-browser", "puppy_browser.py"),
                         ("puppy-remote", "puppy_remote.py"),
                         ("puppy-3d", "puppy_3d.py"),
                         ("puppy-engine", "puppy_engine.py"),
                         ("puppy-ai", "puppy_ai.py")]:
            (apps / d).mkdir(parents=True)
            (apps / d / entry).write_text("# x")
            (apps / d / "README.md").write_text("x")
        for mid in ("browser", "remote", "3d", "engine", "ai"):
            info = core.find_external(mid, extra_roots=[apps])
            self.assertTrue(info["found"], mid)
            self.assertEqual(info["how"], "python")
            r = core.launch_external(mid, extra_roots=[apps], dry_run=True)
            self.assertTrue(r["cmd"][1].endswith(".py"))
        # exe 优先于源码
        (apps / "puppy-ai.exe").write_bytes(b"MZ")
        self.assertEqual(core.find_external("ai", extra_roots=[apps])["how"], "exe")
        # 缺失提示含目录/入口/环境变量/仓库（用不存在的 id 组合验证结构）
        missing = core.find_external("browser", extra_roots=[self.root / "nope"])
        if not missing["found"]:
            for kw in ("puppy-browser", "puppy_browser.py", "PUPPY_SUITE_APPS", "LANGLZQ/puppy-browser"):
                self.assertIn(kw, missing["hint"])

    def test_pinyin_and_fuzzy_search(self):
        notes = core.Notes(self.root / "notes3")
        for q, mid in [("xgllq", "browser"), ("liulanqi", "browser"),
                       ("yinyue", "music"), ("xgyc", "remote"), ("sanwei", "3d"),
                       ("youxiyinqing", "engine"), ("浏览器", "browser")]:
            r = core.global_search(q, notes=notes, file_roots=[],
                                   snippets=core.Snippets(self.root / "sn.json"),
                                   actions=core.Actions(self.root / "ac.json"))
            self.assertTrue(any(x["type"] == "module" and x["id"] == mid for x in r), q)
        self.assertEqual(core.pinyin_of("会议记录"), ("huiyijilu", "hyjl"))
        self.assertGreater(core.match_score("huiyi", "会议记录"), 0)
        self.assertEqual(core.match_score("zzzz", "会议记录"), 0)

    def test_snippets_crud_expand_search(self):
        sn = core.Snippets(self.root / "snippets.json")
        sn.add("收货地址", "北京市朝阳区 {date}{cursor}", "dz")
        with self.assertRaises(ValueError):
            sn.add("收货地址", "重复")
        self.assertEqual([i["name"] for i in sn.search("dz")], ["收货地址"])
        out = sn.expand("收货地址")
        self.assertIn("北京市朝阳区", out)
        self.assertNotIn("{date}", out); self.assertNotIn("{cursor}", out)
        self.assertEqual(core.expand_snippet("hi {clipboard}", clipboard="X"), "hi X")
        self.assertTrue(sn.delete("收货地址"))
        self.assertFalse(sn.delete("收货地址"))
        with self.assertRaises(KeyError):
            sn.expand("不存在")

    def test_actions_preset_custom_run(self):
        ac = core.Actions(self.root / "actions.json")
        names = [a["name"] for a in ac.list()]
        self.assertIn("开工组合", names)
        ac.add("我的组合", ["browser", "notes"])
        with self.assertRaises(ValueError):
            ac.add("坏组合", ["nope"])
        with self.assertRaises(ValueError):
            ac.add("我的组合", ["ai"])
        seen = []
        results = ac.run("我的组合", launcher=lambda mid: seen.append(mid) or {"launched": True})
        self.assertEqual(seen, ["browser", "notes"])
        self.assertEqual(len(results), 2)
        self.assertFalse(ac.delete("开工组合"))  # 预置不可删
        self.assertTrue(ac.delete("我的组合"))

    def test_color_picker_core(self):
        self.assertEqual(core.format_color((47, 124, 246))["hex"], "#2F7CF6")
        self.assertEqual(core.parse_color("#2f7cf6")["rgb"], (47, 124, 246))
        self.assertEqual(core.parse_color("rgb(1, 2, 3)")["hex"], "#010203")
        with self.assertRaises(ValueError):
            core.parse_color("红色")
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("无 Pillow")
        img = self.root / "c.png"
        Image.new("RGB", (10, 10), (255, 0, 0)).save(img)
        self.assertEqual(core.color_at_image(img, 5, 5)["hex"], "#FF0000")
        with self.assertRaises(ValueError):
            core.color_at_image(img, 99, 5)

    def test_scale_box_region(self):
        self.assertEqual(core.scale_box((10, 10, 110, 60), 0.5, (400, 200)),
                         (20, 20, 220, 120))
        self.assertEqual(core.scale_box((300, 150, 10, 10), 1.0, (400, 200)),
                         (10, 10, 300, 150))  # 反向拖拽
        with self.assertRaises(ValueError):
            core.scale_box((5, 5, 6, 6), 1.0, (400, 200))

    def test_unit_convert_in_search(self):
        self.assertIn("6.21371", core.convert_unit("10 km to mi"))
        self.assertIn("212", core.convert_unit("100 c to f"))
        self.assertIn("1024", core.convert_unit("1 gb to mb"))
        self.assertIsNone(core.convert_unit("3 m to kg"))
        r = core.global_search("10 km to mi", notes=core.Notes(self.root / "n4"),
                               file_roots=[], snippets=core.Snippets(self.root / "s4.json"),
                               actions=core.Actions(self.root / "a4.json"))
        self.assertTrue(any(x["type"] == "calc" for x in r))

    def test_calc_pow_guard(self):
        with self.assertRaises(Exception):
            core.calc("(10^1000)^1000")


if __name__ == "__main__":
    unittest.main()

class TestV12(unittest.TestCase):
    def test_quicklinks(self):
        import tempfile
        from pathlib import Path as _P
        with tempfile.TemporaryDirectory() as td:
            q = core.Quicklinks(_P(td)/"q.json")
            q.add("GitHub搜索", "https://github.com/search?q={query}", "gh")
            self.assertEqual(q.resolve("gh", "小狗"), "https://github.com/search?q=%E5%B0%8F%E7%8B%97")
            self.assertTrue(q.search("github"))
            with self.assertRaises(ValueError): q.add("坏", "javascript:alert(1)")
            self.assertTrue(q.delete("GitHub搜索")); self.assertFalse(q.delete("GitHub搜索"))
    def test_file_index_and_prefix(self):
        import tempfile
        from pathlib import Path as _P
        with tempfile.TemporaryDirectory() as td:
            root=_P(td); (root/"报告2026.pdf").write_text("x"); (root/".hidden").mkdir(); (root/".hidden"/"报告secret.txt").write_text("x")
            idx=core.FileIndex(root/"idx.json"); info=idx.build([root])
            self.assertGreaterEqual(info["count"],1)
            hits=idx.search("报告"); self.assertTrue(any("报告2026" in h["name"] for h in hits))
            self.assertFalse(any("secret" in h["name"] for h in hits))
            q=core.Quicklinks(root/"q.json"); q.add("哔哩哔哩","https://bilibili.com","bili")
            res=core.global_search("link:bili", file_roots=[root], quicklinks=q, file_index=idx)
            self.assertTrue(res and all(r["type"]=="quicklink" for r in res))
            res=core.global_search("file:报告", file_roots=[root], quicklinks=q, file_index=idx)
            self.assertTrue(all(r["type"]=="file" for r in res))


class TestV13GroupAndPin(unittest.TestCase):
    def test_group_search_results(self):
        rs = [{"type":"file","id":"1","title":"f","detail":""},
              {"type":"module","id":"m","title":"m","detail":""},
              {"type":"weird","id":"w","title":"w","detail":""}]
        g = core.group_search_results(rs)
        self.assertEqual([x["label"] for x in g], ["模块","文件","其他"])
    def test_favorite_boosts_module(self):
        import tempfile
        from pathlib import Path as _P
        with tempfile.TemporaryDirectory() as td:
            s = core.Settings(_P(td)/"s.json"); s.data["favorites"]=["browser"]; s.save()
            rs = core.global_search("小狗", file_roots=[td], settings=s)
            mods=[r for r in rs if r["type"]=="module"]
            self.assertTrue(mods and mods[0]["id"]=="browser", mods[:3])

class FrecencyTest(unittest.TestCase):
    def test_frecency_decay(self):
        now=1_000_000_000
        self.assertGreater(core.frecency_score(5,now,now),core.frecency_score(5,now-30*86400,now))
        self.assertEqual(core.frecency_score(0,now,now),0.0)
    def test_usage_ranking(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            st=core.Settings(Path(d)/"s.json"); now=1_000_000_000
            st.record_usage("ai",when=now); st.record_usage("ai",when=now); st.record_usage("notes",when=now-60*86400)
            self.assertEqual(st.usage_ranking(now=now)[0]["id"],"ai")
            st2=core.Settings(Path(d)/"s.json")
            self.assertEqual(st2.data["usage"]["ai"]["count"],2)
