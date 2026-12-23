# 调研记录（2026-12-22）

## 来源
- 网页横评：yumebox 349 款工具单页、cool-desk Raycast 替代 13 款、Worktile 6 款启动器对比、forgepc 2026 Windows 启动器、CSDN 34 款效率工具箱/必装六款/5 款效率软件。
- GitHub 生态：PowerToys（约 143k stars）、Wox（28k）、Flow Launcher（16k）、rofi（17k）、Vicinae（11k）、Albert（8k）、Cerebro（8.6k）、Ulauncher（4.5k）、awesome-windows 榜单。

## 学到的优点 → 落地
- Quicker：动作面板一键直达 → 卡片墙 + 数字键 1-9 + 右键收藏；组合动作 → 路线图。
- uTools：Alt+空格唤出、一个框搜全部、插件随装随用 → 快速启动条 + 全局搜索（模块/计算/笔记/文件）；插件市场 → 路线图（本地模块协议）。
- PowerToys：几十个小工具一次装全、免费开源 → 套件模块化、深浅色、计算器。
- Raycast/Alfred：命令面板、剪贴板历史、片段、工作流 → 剪贴板历史+固定、搜索即命令；工作流/片段 → 路线图。
- Listary：文件搜索与文件夹跳转 → 文件管理双栏+快速预览、全局文件搜索。
- Flow Launcher/Wox：插件生态、Everything 极速文件搜索、键盘优先 → 键盘快捷键；全盘索引 → 路线图。
- Snipaste/Ditto/KeePassXC/Obsidian：贴图取色、剪贴板、本地密码库、本地 Markdown → 截图标注、剪贴板、密码箱、笔记（本地优先）。

## 不学
广告、会员墙、弹窗、全家桶捆绑、强制账号/上云。

## v1.1.0 加强调研（2026-12-22，第二轮：网络 + GitHub）

### 来源（逐家）
- Quicker / uTools：搬砖乐对比 https://banzhuanle.com/guide/552 ；uTools 对比页 http://utools.ijinshan.com/pages/compare.html
- PowerToys：gHacks 全工具讲解 https://www.ghacks.net/2019/05/08/microsoft-revives-power-toys-program-makes-it-open-source/ ；五件套实测 https://memstechtips.com/5-powertoys-every-windows-user-should-know/
- Raycast / Alfred：https://www.flowtweak.com/2026/11/raycast-vs-alfred-which-mac-launcher.html ；https://nexreview.com/raycast-vs-alfred-2026/
- Listary / Wox / Flow Launcher：启动器横评 https://macmyths.com/best-windows-app-launchers-for-replacing-the-run-dialog/ ；中文评测项目 https://software.ltctm.net/windows-efficiency/launchers/
- GitHub 生态：Flow Launcher 仓库 https://github.com/Flow-Launcher/Flow.Launcher （约 16k stars）；Listary 替代榜（PowerToys 约 141k / Wox 约 28k stars）https://enlisted.directory/alternatives/listary ；Raycast 替代榜 https://awesome-alternatives.com/alternatives/raycast/
- Snipaste（贴图/取色）：https://www.snipastex.com.cn/
- 中文拼音启动器（GitHub）：LovelyLauncher https://github.com/LovelyTeams/LovelyLauncher ；Velo https://github.com/HBLADEH/velo-launcher ；SpaceSearch https://github.com/coolqingcheng/SpaceSearch ；Blink https://github.com/chenbihao/blink

### 逐家抽优点 → v1.1 落地
- Quicker：动作=多步串联一键执行 → **组合动作**（4 个预置 + 自建，只启动模块不跑任意命令，安全边界写死）。
- uTools：一个框搜全部、超级面板 → 搜索结果统一打分排序，片段/组合/模块同框竞争，精确命中优先。
- PowerToys：Color Picker 多格式取色、Run 内计算/单位换算、模块可单独启停 → **取色器（HEX/RGB/HSL+历史）**、搜索框**单位换算**（`10 km to mi`、`100 c to f`）、卡片分类筛选。
- Raycast/Alfred：Snippets 关键词展开 + `{date}` 等占位符、Quicklinks → **文本片段**（关键词精确命中置顶，{date}/{time}/{datetime}/{clipboard}/{cursor}）。
- Listary：资源管理器内即搜、中文拼音 → **拼音全拼/首字母搜索**（`xgllq`/`liulanqi`→小狗浏览器），内置常用字拼音表。
- Flow Launcher/Wox：模糊匹配+打分排序、键盘优先 → 子序列模糊匹配、16 模块按键 `1-9/0/q-y` 直达、输入即搜（250ms 防抖）。
- Snipaste：F1 框选、F3 贴图悬浮、取色 → **区域拖拽选区裁剪、贴图悬浮置顶（拖动/透明度/Esc 关闭）**。
- 中文启动器（LovelyLauncher/Velo 等）：拼音首字母、启动组合、剪贴板+片段同入口 → 上述拼音/组合/片段均与之对齐。

### 仍不学 / 未落地（如实）
广告、会员墙、弹窗捆绑、强制账号上云一律不学。插件市场、系统级全局热键、全盘 USN 索引、窗口分区（FancyZones 式）本版未做，见 README 路线图。

## 2026-12-22 晚轮追加
搜：Flow Launcher 2.1.4（MIT、Alt+Space、Everything 文件搜、拼音、插件、Dialog Jump Alt+G、游戏模式）、PowerToys Command Palette（Run 后继、前缀 >/??/$/=、WinGet、扩展画廊）、Listary（对话框内定位/双击桌面）、uTools（插件限量+会员，不学）、Raycast（Quicklinks/片段关键词/别名/剪贴板）、Alfred（Workflows/片段）、Wox v2（跨平台/本地索引）、Keypirinha（Python 插件/便携）、Fluent Search（搜窗口/标签/屏幕文字）。抽优点落地：快速链接、文件索引、前缀过滤。未学：任意命令执行前缀（安全）、云同步账号。
来源：okfew.com、eztoolset.com、qlaunch.app、cool-desk.com、forgepc.co.uk、aitoolcompare.ai（2026-11/12 对比）。


## 2026-12-23 中午轮调研
- PowerToys 0.103（Microsoft 官方博客，2026-12-22）：Command Palette 搜索结果按来源分组（文件/设置/命令）、Pin 到托盘菜单、只加载已启用工具提速。学：分组+收藏置顶。
- Raycast 2.0 / Windows 2.14.1：文件/设置/扩展/命令统一搜索并分组、剪贴板/片段/quicklinks。学：分组呈现（quicklinks/snippets 已有）。
- Flow Launcher 2.1.4：Everything 文件集成、插件商店。文件索引已有，插件协议仍在路线图不冒充。
- Listary：文件搜索/Quick Switch。Alfred/uTools/Wox：关键词与工作流（已有片段/组合动作，不学会员限量）。

## 2026-12-23 本轮竞品搜索（助手五）
搜了：Flow Launcher(GitHub,插件/Everything文件搜/拼音)、Raycast/Alfred(剪贴板/片段/工作流/本地优先)、PowerToys Command Palette(系统命令/分组/前缀)、Listary(对话框内找文件夹)、Vicinae/Wox/Ulauncher(开源跨平台)、Lume(学习用户简写排序)、Keypirinha(Python插件)。抽优点落地：Lume/Alfred 的使用学习——Settings 记 usage 次数+最近时间，frecency(频次×7天半衰期衰减)给全局搜索模块加分，CLI `usage list/record`。没做：插件商店、系统命令执行（安全面大）、对话框注入（需系统钩子）。
