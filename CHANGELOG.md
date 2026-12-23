# 更新日志
- 小优化（2026-12-23，不升版）：使用学习 frecency 排序（学 Lume/Alfred），usage 记次数+最近时间、全局搜索加分，CLI usage；测试 27 全过。

## v1.3.0（2026-12-23）
调研 PowerToys 0.103（Command Palette 分组结果/Pin 到托盘、只加载启用工具提速）、Raycast 2.0/Windows 2.14（文件与命令分组搜索、收藏置顶）、Flow Launcher 2.1.4（Everything 集成）、Listary（文件搜索）、Alfred、uTools 后落地（详见 RESEARCH.md 中午轮）：
- **搜索结果按来源分组**：`search 词 --group` 按模块/计算/片段/组合/笔记/文件/快速链接分组显示（学 PowerToys 0.103/Raycast 分组），核心 `group_search_results` 可复用。
- **收藏/最近优先**：全局搜索里收藏模块 +30、最近用过 +15 分置顶（学 Command Palette Pin），CLI 搜索自动带入设置。


## v1.2.0（2026-12-22）
调研 Flow Launcher 2.1.4、PowerToys Command Palette、Listary、uTools、Raycast、Alfred、Wox、Keypirinha、Fluent Search（见 RESEARCH.md 晚轮追加）后落地：
- **快速链接**（学 Raycast Quicklinks/Flow 关键词）：`link add 名称 网址 --keyword gh`，目标可含 `{query}`（自动 URL 编码），全局搜索可搜、GUI 双击打开；只许 http/https 或本地路径，javascript: 等危险协议拒绝
- **文件索引**（学 Everything/Flow 接 Everything）：`index build [目录,目录]` 有界建索引（跳隐藏/依赖目录、限 5 万条/深度 6）缓存，`index search 词` 秒搜文件名，全局搜索自动合并索引结果（不再只靠浅层现走）
- **前缀过滤**（学 PowerToys Command Palette 前缀）：搜索 `app:/note:/file:/link:/snippet:/action:`（中文前缀亦可）只看一类
- 测试 21→23 全过；自我使用 link/index/search 真跑。无广告无会员无捆绑（不学 uTools 插件限量/会员）。

## v1.1.0（2026-12-22）16 模块 + 拼音搜索/片段/组合/贴图取色
- 新增五款独立软件入口：小狗浏览器（puppy-browser/puppy_browser.py）、小狗远程（puppy-remote/puppy_remote.py）、小狗三维（puppy-3d/puppy_3d.py）、小狗游戏引擎（puppy-engine/puppy_engine.py）、小狗AI（puppy-ai/puppy_ai.py）；模块总数 11→16（独立软件 11 + 内置 5），启动检测复用同目录 exe→同级源码→PUPPY_SUITE_APPS，缺失提示含 exe 名/目录/入口/仓库。
- 拼音/模糊搜索（学 Listary/Flow/中文启动器）：全拼/首字母（如 xgllq→小狗浏览器）、子序列模糊、统一打分排序、输入即搜；搜索框新增单位换算（学 PowerToys Run）。
- 文本片段（学 Raycast/Alfred Snippets）：常用语模板、{date}/{time}/{datetime}/{clipboard}/{cursor} 占位符、关键词精确命中置顶，GUI+CLI。
- 组合动作（学 Quicker）：4 预置组合 + 自建，一键串起多个模块，只启动模块不跑任意命令，GUI+CLI。
- 截图标注升级（学 Snipaste/PowerToys）：区域拖拽框选裁剪、贴图悬浮置顶（拖动/透明度/Esc 关闭）、取色器 HEX/RGB/HSL+历史+自动复制。
- UI：卡片图标/分类/状态点、全部/独立/内置/收藏筛选、4 列布局、滚轮滚动、按键 1-9/0/q-y 直达 16 模块、深浅色卡片层级。
- 修复：笔记/文本框打字时数字键误开模块；片段关键词被模糊模块结果压住的排序；计算器幂运算过大结果防护；笔记删除/密码箱删除无入口或未处理异常。
- 测试 13→21 全过；Xvfb 自我使用检查主界面/筛选/搜索/八个窗口/主题/组合动作/区域裁剪/取色。无广告无会员无捆绑。

## v1.0.0（2026-12-22）旗舰套件首版
- 统一入口：11 个模块卡片墙（已有六款 + 新增五模块），收藏置顶、最近使用、数字键快速打开、深/浅色、状态栏。
- 一键启动已有六款：自动检测同目录 exe / 兄弟目录源码 / PUPPY_SUITE_APPS，找不到给出明确说明与仓库地址，不假装。
- 全局搜索：一个框搜模块、计算器、笔记全文、文件（限深遍历）；快速启动条（Alt+空格，应用内）、Ctrl+K、Ctrl+D。
- 新增内置模块：截图标注（全屏/裁剪/红框/箭头/文字/马赛克）、笔记（Markdown+全文搜索+标签）、剪贴板历史（轮询记录/搜索/固定）、文件管理（双栏/复制移动重命名/文本图片压缩包预览）、密码箱（本地加密+强密码生成）。
- CLI 全套命令；13 个单元测试；无广告无会员无捆绑。
