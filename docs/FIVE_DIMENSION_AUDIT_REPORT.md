# 《灵葫大作战》5 维度深度审计与优化清单（P0 / P1 / P2）

> 审查基线：基于主控仓及 `client/`、`server-battle/`、`server-platform/`、`art/`、`deploy/`、`tools/` 现状代码与资产清单逐文件实查，严格遵循项目 `AGENTS.md`（零 P2W、零抽卡、零强制插屏、反「像上班」、零未授权推送）并结合已装 GameDev Agent Skills 执行。
>
> 注：总控已完成项（`client/Assets/link.xml` 防裁剪、`ProjectSettings.asset` `runInBackground: 1`、`server-battle/cmd/lh-battle/main.go` 显式 `http.Server` 超时）已核验保留，不重复施工。

---

## 一、P0 阻塞级问题清单（直接影响联机稳定性、玩法公平与可玩性）

| 编号 | 维度 | 位置（相对路径） | 实查问题 | 优化落地计划 | 参考 Skills |
|---|---|---|---|---|---|
| **P0-1** | ① 代码/联机 | `server-battle/internal/server/http_ws.go`<br>`server-battle/internal/ws/ws.go` | `runRoomLoop` 内同步遍历 `conns` 调用 `WriteText`（写超时 5s），单个弱网玩家阻塞即可卡死整房 20Hz 权威模拟；`ws.go` 未支持分片帧。 | 为连接增加有界非阻塞异步发送队列（最新快照保活防阻塞）与独立写泵协程；补齐分片文本帧拼接与安全关闭。 | `multiplayer-networking`<br>`latency-critical-systems` |
| **P0-2** | ① 代码/联机 | `client/Assets/Scripts/Network/LinghuNetworkClient.cs`<br>`client/Assets/Plugins/WebGL/LinghuSocketBridge.jslib` | `SendBattleCommand` 并发触发 `_ws.SendAsync` 未排队，同帧移动+放泡会抛 `InvalidOperationException`；每次接收创建 `MemoryStream`；JS 桥未校验 `readyState === 1`。 | 增加线程安全发送队列串行消费，复用 `MemoryStream` 与读取缓冲；JS 端发送前检查连接状态。 | `multiplayer-networking`<br>`unity-csharp-scripting` |
| **P0-3** | ① 手感/物理 | `server-battle/internal/sim/engine.go`<br>`client/Assets/Scripts/Gameplay/LinghuLocalSandbox.cs` | `stepPlayersLocked` 仅向当前格中心对齐，紧贴 `x%2==0 && y%2==0` 石柱拐角边缘转向直接卡死，且碰撞钳制在高速时可能回弹；沙盒版完全无拐角滑行且 Boss 缺受击无敌帧导致单泡 9 连跳秒杀。 | 实现经典泡泡竞技**双边拐角绕柱滑动**（目标格阻挡时向相邻开放通道中心顺滑滑入，容错 `0.45` 格，消除回弹瞬移）与高速多步探测；补齐沙盒拐角滑动与 Boss `0.55s` 受击冷却。 | `physics-tuning`<br>`game-feel` |
| **P0-4** | ② 策划/对称 | `server-battle/internal/sim/engine.go`<br>`client/Assets/Scripts/Gameplay/LinghuLocalSandbox.cs` | 木箱生成公式 `(x+y)%3 == 0 || (x*3+y*5)%7 == 0` 在 `15×13` 棋盘上**不满足 180°/象限对称**（如 `(5,1)` 有箱而镜像 `(9,11)` 无箱），导致对战双方开局发育与通道不公平。 | 改用严格中心旋转对称坐标折叠算法，并保证 4 角出生逃生 L 型通道，新增单元测试强制校验全图木箱 180° 对称。 | `level-design`<br>`gamedev-balance-check` |
| **P0-5** | ② 数值/平衡 | `server-battle/internal/sim/engine.go` | 箱体掉落物 `capacity/power/speed/needle` 四项均等 25% 且铜针无上限，中后期铜针泛滥削弱封路击杀与队友救援博弈。 | 调整为加权掉落（`capacity 30% / power 30% / speed 28% / needle 12%`）并设定铜针上限 `MaxNeedles = 3`（纯局内成长，全员一致）。 | `gamedev-balance-check` |
| **P0-6** | ③ UI/触控 | `client/Assets/Editor/LinghuSceneAndVerifyBuilder.cs`<br>`client/Assets/Scripts/Gameplay/LinghuGameApp.cs` | 战斗 HUD 仅有放泡/铜针按钮，缺少触控方向键（`ui/touch-icons-20261113/` 已入库但未接线）与踢泡/推箱按钮，移动端与小游戏无法操控；结算弹窗弹出时未锁定底层焦点也未将焦点切到关闭按钮。 | 接入四向触控按钮与踢泡/推箱快捷按钮（含 `CanvasGroup` 模态焦点隔离与焦点自动迁移至 `BtnSettlementClose`）。 | `game-ui-ux`<br>`input-systems` |
| **P0-7** | ④⑤ 表现/音频 | `client/Assets/Scripts/Gameplay/LinghuBattleArenaView.cs`<br>`client/Assets/Scripts/Gameplay/LinghuAudioController.cs`<br>`client/Assets/Scripts/Gameplay/LinghuGameApp.cs` | 联机模式不播水泡爆炸/受困/救援/拾取等 80% 已入库音效（`21` 首 WAV 仅用 4 首）；`effects/` 下云爆冲击波、破泡、放泡脉冲、踢泡拖尾、救援双云弧、护盾泡与 Boss 预警均未实例化播放。 | `LinghuGameApp` 基于权威 `snap.events` 游标全量分发 SFX 与 VFX；`LinghuBattleArenaView` 增加一次性 VFX 池、Boss 预警框与 `trauma^2` 震屏；`LinghuAudioController` 建立 `BGM/SFX/UI` 分轨音量（`gain^2` 分贝曲线）、BGM 闪避、45ms 冷却去重与随机微变调。 | `create-vfx-effects`<br>`game-feel`<br>`audio-design` |

---

## 二、P1 重点优化清单（显著提升手感、合批性能与稳定性）

| 编号 | 维度 | 位置（相对路径） | 实查问题 | 优化落地计划 | 参考 Skills |
|---|---|---|---|---|---|
| **P1-1** | ① 输入/手感 | `client/Assets/Scripts/Input/LinghuUnifiedInputController.cs`<br>`server-battle/internal/sim/engine.go` | 手柄采用逐轴 `0.45f` 方形死区导致斜向偏折；客户端与服务端均缺少离散动作（放泡/用针/踢泡）输入缓冲窗口。 | 客户端改用径向死区 + `0.14s` 动作缓冲；服务端 `playerState` 增加 `0.15s` 短暂放泡/用针缓冲，消除“刚进格/刚落定按早一帧无效”的僵硬感。 | `input-systems` |
| **P1-2** | ① 同步/渲染 | `client/Assets/Scripts/Gameplay/LinghuBattleArenaView.cs`<br>`client/Assets/Scripts/Network/LinghuProtocolDtos.cs` | 战斗服 `10Hz` 广播快照，客户端直接瞬移坐标且动画时间仅随快照推进，导致 60fps 屏下呈现 10Hz 顿挫；DTO 缺 `sliding_dir` 与 Boss 读招字段。 | 客户端分离 `ApplySnapshot` 与 `Update` 每帧 60Hz 平滑插值（含瞬移保护阈值）并每帧推进动画时间；补齐 `LinghuProtocolDtos.cs` 字段以还原踢泡与 Boss 读招预警。 | `multiplayer-networking`<br>`game-feel` |
| **P1-3** | ① WebGL/合批 | `client/ProjectSettings/EditorSettings.asset`<br>`client/Assets/Editor/LinghuSceneAndVerifyBuilder.cs`<br>`client/Assets/Scripts/Art/LinghuRemoteAssetLoader.cs`<br>`deploy/nginx-wss-cdn.conf` | `m_SpritePackerMode: 0`（禁用图集），无 `.spriteatlasv2` 导致战场大量散图破坏合批；`LinghuRemoteAssetLoader` 用同步 `File.ReadAllText` 在 WebGL/Android 会失效；Nginx 缺 `.wasm` MIME 与压缩头。 | 开启 `SpriteAtlasV2` 并由构建管线生成 `LinghuArena.spriteatlasv2` / `LinghuUI.spriteatlasv2`（`includeInBuild=true`）；补齐 `UnityWebRequest` 异步读取 `StreamingAssets`；强化 `nginx-wss-cdn.conf` WASM/Brotli 响应头。 | `manage-sprite-atlas`<br>`optimize-web` |
| **P1-4** | ② AI/连爆 | `server-battle/internal/sim/engine.go`<br>`server-battle/internal/sim/ai_humanlike.go` | 连环爆炸未对同 Tick 同格火焰去重，重复压入快照并多次步进机关帧；AI `applyBotMoveDirLocked` 在 `BotCooldown` 期间锁定居中微调方向导致转弯过冲 1 格。 | 同格火焰同 Tick 刷新 `TTLSec` 不重复追加；结合新底层拐角滑动消除 AI 过冲；为 `box_push` 增加主动寻箱推挤策略。 | `ai-behavior-trees-utility-ai`<br>`game-ai` |
| **P1-5** | ① 安全/平台 | `server-platform/go/lh_lobby/cmd/lh-lobby/main.go`<br>`server-platform/go/lh_lobby/internal/lobby/service.go` | `lh-lobby` 仍使用裸 `http.ListenAndServe`（缺 `ReadHeaderTimeout/IdleTimeout`）；礼盒 85 折整数除法向下截断与穿搭抄作业向上取整策略不一致。 | 改用显式 `&http.Server{ReadHeaderTimeout: 10*time.Second, IdleTimeout: 60*time.Second}`；礼盒 85 折改用向上取整防低价边界零元漏洞。 | `gamedev-security-audit`<br>`backend-patterns` |
| **P1-6** | ③⑤ 界面/相机 | `client/Assets/Editor/LinghuSceneAndVerifyBuilder.cs`<br>`client/Assets/Scripts/Gameplay/LinghuGameApp.cs`<br>`client/Assets/Scripts/Gameplay/LinghuBattleArenaView.cs` | `CanvasScaler` `matchWidthOrHeight=0` 且字号仅 `15px`；大厅切换主角/糖泡未高亮且不回写云端；正交相机 `orthographicSize=7.4` 在窄屏/4:3 下裁切左右边缘。 | `CanvasScaler` 调整为 `matchWidthOrHeight = 0.5f` 与清晰字号/文字阴影对比；大厅头像高亮 + 登录后同步 `profile/save`；相机根据实时 `aspect` 自适应保底 `15×13` 棋盘完整可见。 | `game-ui-ux`<br>`camera-systems` |

---

## 三、P2 长期演进与上线前签收项（记录基线，暂不做破坏性大改）

| 编号 | 维度 | 位置 / 范围 | 问题描述与建议演进路线 | 参考 Skills |
|---|---|---|---|---|
| **P2-1** | ③ 字体渲染 | `client/Assets/Editor/LinghuSceneAndVerifyBuilder.cs` | 当前以 `LegacyRuntime.ttf` 保底 `< 4 MiB` 小游戏首包，仓库无独立 CJK `.ttf`。正式发行前建议提取约 3,500 高频中文子集字体（< 800 KiB），按 `optimize-text-mesh-pro` 规范烘焙静态主 `TMP_FontAsset`（CJK 采样 `42px / padding 4 / Scale=1`）+ 移动端 `DynamicOS` 回退链。 | `optimize-text-mesh-pro` |
| **P2-2** | ① 资产分发 | `tools/build_cdn_bundles.py`<br>`client/Assets/Scripts/Art/LinghuRemoteAssetLoader.cs` | 当前已建立 `< 4 MiB` `core-boot.zip`（`2.719 MiB`）与远端 CDN 清单，并引入 `com.unity.addressables: 4.2.0`。后续按需将非首包英雄动作/图集切入 Addressables Remote Groups 并配合 `SpriteAtlasManager.atlasRequested` 懒加载。 | `manage-sprite-atlas`<br>`optimize-web` |
| **P2-3** | ① 安全与会话 | `server-platform/go/lh_lobby/internal/lobby/service.go`<br>`server-battle/internal/server/http_ws.go` | **（Round 2 已落地内存 TTL 与快照瘦身）** 已为 `lh-lobby` 登录令牌补齐 7 天 TTL 过期校验与自动驱逐、登录字段截断、房间模式/词缀白名单与非房员放烟花 403 / 单房 5 次上限 429 防护；战斗服 10Hz 周期快照已通过 `SnapshotWithOptions(..., false)` 省略静态墙体（仅建连/重连与工坊残局携带），显著压缩下行流量。后续接真机 SDK 时再替换 Steam Ticket / 微信 `code2Session` / 抖音官方验签。 | `gamedev-security-audit`<br>`multiplayer-networking` |
| **P2-4** | ② 策划基线 | `docs/ARCHITECTURE_AND_FAIRPLAY.md`<br>`server-battle/internal/sim/engine.go` | 核心数值基准已通过实测平衡固化如下：<br>• 基础移速 `4.2`（上限 `6.4`，鞋 `+0.45`）<br>• 基础泡泡 `2`（上限 `6`）/ 威力 `2`（上限 `6`）<br>• 引信 `2.5s`（`chain_fire` `2.1s`）、火焰残留 `0.45s`、被困宽限 `4.0s`<br>• 道具掉率：标准 `40%` / `treasure_drop` `65%`；权重 `30/30/28/12`（铜针上限 `3`）<br>• 单局时长：竞技 `180s` / 合作探险 `240s`（Boss 血量 `4 + 2 * humanCount`，半血狂暴）。 | `gamedev-balance-check`<br>`level-design` |

---

## 四、Round 1 + Round 2 优化落地与真实验证汇总

### 1. 本轮落地变更范围（全部已落地并验证）

1. **独立战斗服（`server-battle/`）**：
   - `internal/ws/ws.go` & `internal/server/http_ws.go`：RFC 6455 分片文本帧重组、每连接有界队列（cap 4）+ 独立写泵防慢客户端卡死 20Hz 主循环、完局 30s 房态回收、10Hz 周期广播通过 `SnapshotWithOptions(msgType, false)` 省略静态墙体；
   - `internal/sim/engine.go` & `internal/sim/ai_humanlike.go`：严格 180°/四象限对称木箱布局、双边拐角绕柱滑动（`CornerSlideTol = 0.44`）、`0.15s` 离散动作输入缓冲、加权掉落（`30/30/28/12`）与 `MaxNeedles = 3` 上限、同 Tick 火焰去重与同 Tick 破箱阻挡、AI 过冲消除与推箱战术评分；
   - `internal/sim/soak_balance_test.go` & `internal/sim/engine_test.go` & `internal/server/http_ws_test.go`：新增 8 场景多模式/全三章无头压测与零 P2W 数值不变式测试、快照瘦身带宽校验、对称与拐角滑动单测。
2. **局外平台服（`server-platform/go/lh_lobby/`）**：
   - `cmd/lh-lobby/main.go`：显式 `&http.Server{ReadHeaderTimeout: 10s, IdleTimeout: 60s}`；
   - `internal/lobby/service.go` & `internal/lobby/service_test.go`：礼盒 85 折向上取整与抄作业对齐、会话令牌 7 天 TTL 与过期驱逐、登录字段长度截断、建房模式/词缀目录白名单、烟花非房员 403 与单房 5 次上限 429 防护。
3. **部署配置（`deploy/`）**：
   - `deploy/nginx-wss-cdn.conf`：补齐 `application/wasm` MIME 与 `.br`/`.gz` WebGL 预压缩 `Content-Encoding` + CORS 响应头。
4. **Unity 跨端客户端（`client/`）**：
   - 联机与输入：`LinghuSocketBridge.jslib`、`LinghuNetworkClient.cs`（发送串行队列、缓冲复用、断线事件）、`LinghuProtocolDtos.cs`、`LinghuUnifiedInputController.cs`（径向死区 + `0.14s` 动作缓冲）、`LinghuUiFocusNavigator.cs`（弹窗焦点隔离）；
   - 渲染、手感与表现：`LinghuBattleArenaView.cs`（60Hz 插值 + 本地移动预测与平滑和解 + 竞技纯净模式 + 放泡/救援挤压弹性 + 色盲友好受困脉冲徽章 + 一次性 VFX 池 + `trauma^2` 震屏 + 宽高比自适应相机）、`LinghuLocalSandbox.cs`（对齐服务端物理/掉落/Boss 受击无敌帧）、`LinghuAudioController.cs`（分轨平方分贝音量、BGM 闪避、4 声道池与 45ms 去重微变调）；
   - HUD 与自愈：`LinghuGameApp.cs`（WebGL `targetFrameRate = -1`、断线指数退避自动重连 `/api/v1/rooms/reconnect`、竞技纯净模式切换与云端同步、悬浮 AI 喊话/Boss 战报横幅、原生静音/网络状态徽章、触控四向与动作按钮）；
   - 构建与合批管线：`LinghuSpriteAtlasPrebuildGenerator.cs`（`SpriteAtlasV2` + `LinghuArena`/`LinghuUI` 自动图集）、`LinghuWebOptimizer.cs`（按 `optimize-web` 规范经 `PlayerSettings` API 落盘 Brotli / `stripEngineCode` / `Medium` 裁剪 / `64MB` 几何增长内存）、`LinghuRemoteAssetLoader.cs`（`UnityWebRequest` 异步清单读取）、`LinghuSceneAndVerifyBuilder.cs`（场景全装配与自动化门禁）。

### 2. 真实构建与测试验证结果

| 验证项 | 命令（工作区相对路径） | 结果 |
|---|---|---|
| 战斗服单测 + 8 场景压测 | `go test -count=1 ./...`（`server-battle/`） | **PASS**（`ai` / `server` / `sim` 全部通过） |
| 平台服单测 + 安全/TTL 校验 | `go test -count=1 ./...`（`server-platform/go/lh_lobby/`） | **PASS**（5/5 用例通过） |
| 生产模式全栈 E2E（真实双进程 + WS） | `python ./tools/e2e_fullstack_test.py` | **PASS**（`E2E_ALL_PASSED`，9/9 阶段） |
| 慢脑 LLM 战术导演探针 | `python ./tools/test_free_llm_director.py` | **PASS**（`DUAL_BRAIN_LLM_PROBE_PASSED`，3/3 阶段） |
| Unity 工程与 `.meta`/GUID 静态核查 | `check_unity_project.py client --json` | **PASS**（`1996` 文件，`0` 错误，`0` 警告） |
| Unity 批量装配与自检 | `tools/build_client.ps1 -Target VerifyOnly -SkipArtSync` | **PASS**（`ok: true`，项目脚本 `0` CS 错误/警告，`SpriteAtlasV2` 2 套图集 + `web_release_settings_verified: true` + `clarity_and_hud_badges_wired: true` + `cdn_boot_bytes = 2,851,080 < 4 MiB`） |
| Windows64 独立播放器实机构建 | `tools/build_client.ps1 -Target Windows64 -SkipArtSync` | **PASS**（`Result=Succeeded, Errors=0`，产物 `.local/build/windows64/LinghuDazhuozhan.exe`） |
