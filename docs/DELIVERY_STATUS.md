# 2026-12-31 本机联调交付记录

**当前可本地体验，尚未上线。** 客户端 2008f77（主城构建 572663b），平台服 4bd154e05，独立战斗服 10f414b，美术 e115459。完整版本见 [仓库矩阵](../HANDOFF_PROGRESS.md)。本轮由 Codex 接管，未调用 Gemini，未请求真实支付、广告或在线战术模型。

## 直接体验与证据

- 需要 Git LFS 和美术私库读取权限，Unity 7000.0.0b2 与 WebGL 模块，Go 1.24+、Python 3.11+、PowerShell 7 和带 npm 的 Node.js。主城打包实测使用 fonttools 4.69.1、Node.js 26.13.1 和 sharp 0.34.5，后者由构建脚本根据 `tools/web/package-lock.json` 安装到 `.local`。像素对照另需 Pillow 和 NumPy。设置 UNITY_EDITOR_EXE 指向编辑器。
- 若已生成 `client/Builds/WebGL`，运行 `pwsh -NoProfile -File tools/dev_stack.ps1 -WebPort 28749`，用浏览器打开 [本机预览](http://127.0.0.1:28749/)。后端仅在本机 19480 和 19500 端口提供开发沙箱。按 Ctrl+C 停止。追加 `-SmokeTest` 会验证状态后退出。本次 Windows 应用程序控制曾间歇拦截新编译的 Go 文件。未修改系统策略，随后相同启动脚本通过。受管理的机器若持续拦截，须由组织批准签名。
- 浏览器先在基线包验证「离线演武 → 放泡 → 受困 → 结算 → 返回」。随后在 0049e96 上登录本机沙箱，点「1-4人竞技」，完成普通局与免费试用局。第二局放泡后向右移动，看到红色春雷灯笼，结算提示试用结束。在旧版 924a14d 重载登录后第三局恢复默认泡泡并正常结算。平台存档核对为 3 个结算房间、0 笔订单、0 件永久外观，玉璧保持 1000，外观币 200 → 350。试用已用列表仅含 bubble_1189。未执行购买。
- 网页为一个真人输入席位对服务器 AI。双账号同房、独立票据、断线重连、自证残局发布及持久化靠两服自动化验证。尚未做双设备真人跨端试玩。网页启动日志仍可能出现音频元数据尚未加载、缓存或持久化提示。

## 硬门槛

| 项目 | 已实测 | 尚未通过 |
|---|---|---|
| Unity 与 WebGL | [主城全部文件与摘要](reports/webgl_572663b.json) 与 [新端口浏览器冷启动](reports/webgl_cold_572663b.json) 一致。共 77 个文件，4,128,999 B（3.94 MiB），距 4,194,304 B 上限还有 65,305 B。 | [完整大厅](reports/webgl_full_2008f77.json) 另有 64,710,817 B，只在玩家确认后加载。主城采用精简呈现，尚未实测各渠道封装后的包体及设备兼容性。 |
| 风格与城市 | dao_q 横屏支持主城、沙海、小猪村及探险秘境。后三包分别为 65,732 B、64,372 B、2,596,495 B。冷启动不拉取 ZIP，按需下载后校验版本对应的长度与 SHA-256。 | 分城复用主城战场，沙海替换石墙，小猪村替换木箱，秘境补充小怪和首领。完整 Addressables 迁移、风格热切换、其他主题及竖屏尚待后续。 |
| 真实渠道 | 已接微信、抖音小游戏取码桥与服务端两种 code 换身份，Steam 服务端验票。模拟响应测试成功、异常、重复票、未配置渠道、存档隔离，生产禁止沙箱身份。 | [配置及待填项](../deploy/README.md)。未接真实 AppID 验证、Steam 客户端 SDK、苹果与谷歌、支付补单退款和广告回调。生产经济入口返回 503，客户端部分入口尚需按端隐藏。 |
| 部署和存储 | 平台服变更仅在 go/lh_lobby 和既有上游版本记录内。已保留 upstream。HTTP 账号/IP 限流、WS 并发与消息限额、JSON 备份恢复、Compose 配置检查通过。 | Docker 守护进程不可用，未实跑容器、Nginx、证书或外网 WSS。缺生产数据库迁移、增量容灾、跨实例防重、完整审计与压力测试。 |

## 可玩首包的边界

- [原发行目录](reports/webgl_7c70887.json) 共 64,789,293 B。现在 `client/Builds/WebGL/` 可独立玩主城，文件总量减少 93.63%。包含 WASM 2,191,647 B、data 859,874 B、框架脚本 56,965 B、加载器 27,908 B，以及页面、脚本、字体、音效和贴图。大小按整个静态目录计算，冷启动另计服务端发送的响应体，不含 HTTP 头。
- 主城采用独立裁剪的 Unity WebGL 项目。IL2CPP 编译共用的 C# 单机模拟，通过 JS 桥把快照交给 Canvas 2D 渲染。主城仅携带所需图片的 WebP 缩放副本、文楷子集及三个音效。原始素材未更改。分包工具生成的 3,048,189 B 主城 ZIP 供通用资源管线使用，网页不会再下载该 ZIP。
- 轻量版可选人、演武、放泡、推箱、进入分城和合作探险，并在本机沙箱通过平台服票据连接战斗服。非回环环境联机需要进入完整大厅完成渠道登录。两个页面各自管理登录状态。完整 UGUI、美术和装扮、手记、工坊位于单独的 `client/Builds/WebGLFull/`。
- 浏览器实点切换角色、主城移动放泡、返回并打开沙海确认窗口，记录 77 个响应，没有请求 `/cdn/` 或 `/full/`。随后在轻量版下载沙海和秘境。完整大厅显示 `source=cache` 并直接进入这两张地图。由完整大厅首次下载小猪村，再回轻量版命中缓存，进入小猪村的沙箱联机竞技并移动放泡。[三包传输记录](reports/webgl_cities_2008f77.json) 显示各传输一次。

## 三座分城的按需下载

- 主城页面在 `town.json` 固定城市清单，完整大厅把清单写入场景。首次下载前显示城市、体积、确认和暂不进入按钮。可在下载中取消，校验失败时重试，成功后自动进图。上线前先部署匹配的版本 ZIP，保留旧包，再更新客户端。Editor 和桌面默认使用本机 28749 端口，WebGL 使用同源 `/cdn/themes/`。可通过 `-CityCdnBase` 指定 HTTPS 资源根目录。
- 四张分城用图已从完整大厅的本地注册表移出。两种 WebGL 版本按包名、版本与 SHA-256 在同源 CacheStorage 复用 ZIP，重新读取仍要校验。禁用浏览器缓存时，完整版回退 Unity 文件缓存，轻量版当前页面仍可游玩。冷缓存首次进城需要网络。
- Unity Editor 的 `tools/probe_city_gate.py` 运行通过。测试使用真实 2,596,495 字节 ZIP、回环 HTTP 和独立空缓存，覆盖同意前拦截、请求中取消、404、截断、等长篡改、重试、进度、两张 1254×1254 PNG 解码、无可用下载地址时的缓存命中、版本变化及缓存被改写。测试只操作临时目录。
- 之前的 WebGL 秘境故障注入测试使用独立端口。先点「暂不进入」，回到大厅。首个 ZIP 请求模拟 404，显示「重新下载」。第二次限速传输，画面显示进度 3%、0.06 / 2.48 MiB、282 KiB/s。点击「取消下载」，服务端记录连接中断。第三次完整返回后控制台记录 `source=cdn bytes=2596495`，自动进入离线探险，画面可见小怪和首领。
- 之前在本机沙箱登录后进入合作探险，重载后命中缓存。新版本的 `node tools/test_city_cache.cjs` 用三个真实 ZIP 测试两版互读、取消后晚到的结果、缓存禁用、版本变化、404、截断、等长篡改和重试。常用预览地址已逐项核对主城 77 个文件、完整大厅 18 个文件和三个 ZIP 的大小及 SHA-256。
- [横屏评分卡](VISUAL_SCORECARD.md) 记录三个弹窗状态。详细图留在本地，公开报告只保留验收结果与摘要。

## 五维验收

1. **代码和联机**。真实编译双服的十阶段 E2E 通过，包括生产弱密钥和沙箱拒启，业务使用隔离沙箱。单局试用由服务器在成功建房后消费，建房失败保留。已限制队友间票据泄漏。仍缺长时间多机压测、GC 与绘制调用分析。
2. **玩法和平衡**。[6000 局对照](BALANCE_SIM.md) 的经典房中位时长 53.15 秒，三种初始人格胜率相差 1.87 个百分点。未测完整 PvE 通关曲线。[AI 路由](PVE_AI_AND_FREE_LLM.md) 加入过期局势拦截、免费条件筛选、配置重载和冷却回退。模拟服务通过 3 项测试，未对实时模型强度排名。未取得授权玩法基线版本，[一泡两救和换位破局](BASELINE.md) 保留为设计。玩家六位码战术模板、45 秒互动引导和单人续局待实装。
3. **UI 和字体**。[前后评分卡](VISUAL_SCORECARD.md) 记录七个状态共 1,056,074 个静态采样像素全部一致。整张 PNG 包含动态区域，本次四个旧状态中只有结算图与前版整图 SHA-256 一致。35 个文楷 SDF 文本、2 组图集、17 项九宫格、22 个商品资源键通过预检。手柄、胶囊、全面屏和运行时图集合批待验。
4. **角色和反馈**。完整版本地绑定 709 个精灵，另有 4 张从分城包解码，49 个特定动作帧绑定通过。缺三风格定稿、分件与骨骼换装、动作四段和打击反馈分帧实测，未制作新 3D 模型。
5. **场景与音频**。竞技画面和触控放泡实测，21 项音频绑定通过，增加加载状态保护。缺目标场景图、相机与震动量测、AudioMixer 总线和真机音画同步。38 仓与 96 项安装清单已核查，不代表所有品质项合格。

## 复测

~~~powershell
go -C server-battle test ./...
go -C server-platform/go/lh_lobby test ./...
go -C server-battle vet ./...
go -C server-platform/go/lh_lobby vet ./...
python tools/e2e_fullstack_test.py
python tools/test_free_llm_director.py
node tools/test_channel_login.cjs
python -m unittest discover -s tools -p "test_*.py"
python tools/build_theme_packs.py -DefaultTheme dao_q -Orientation landscape
python tools/verify_theme_delivery.py
python tools/probe_city_gate.py
pwsh -NoProfile -File tools/build_client.ps1 -Target CaptureUI
python -m pip install fonttools==4.69.1
node tools/test_city_cache.cjs
pwsh -NoProfile -File tools/build_client.ps1 -Target WebGL -DefaultTheme dao_q -Orientation landscape
python tools/verify_webgl.py
~~~

可用 `-Target WebTown` 单独编译轻量版，或通过 `-Target WebGLFull` 单独编译完整版。主城目录超过限制时发布前会报 WEBGL_OVER_BUDGET。完整大厅的报告单独保留真实字节数和超限标志。

复测冷启动时，运行 `python tools/probe_webgl_cold.py --serve 28757`，每次选未采集的新端口。在全新浏览器环境打开对应回环地址，完成一次主城开局。确认下载任何分城、切换版本或刷新之前，另开终端执行 `python tools/probe_webgl_cold.py --check 28757`。脚本逐项比对完整文件名和字节数，重复、额外或缺少响应都会报错。记录保存在 `.local/webgl-probes/`，只含成功传输的静态响应路径和长度。Ctrl+C 结束采集。

网页包、原画和完整截图不进公开主仓。美术私库 main 已用空缓存重新拉取 698 个 LFS 对象并通过 fsck。

## 美术交接

[可复制的竖屏大厅需求](BASELINE.md) 已归档。本机登录 Codex 仅尝试一次，未得到规定规格的可验证产物。仓内工具已改为仅走本机通道，拒绝 API Key、低规格和仅由文字声称成功的回执。离线控制测试已过。CLI 无法报告实际模型和质量时仍会中止，新工具未再次请求出图。
