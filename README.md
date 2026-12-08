# 《灵葫大作战》(`linghudazhuozhan`) 全栈主控仓

全主流热门平台 **1–4 人多人实时联机**道家 Q 版春节泡泡竞技与合作探险游戏（**3 大运行时底座：PC 桌面端 + 原生移动端/鸿蒙 + WebGL/WASM 国内外小游戏，预留主机平台**）。

> 换电脑无缝接续与全量核验清单见 [`HANDOFF_PROGRESS.md`](HANDOFF_PROGRESS.md)；服务端架构评估、全平台适配与良心商业化设计见 [`docs/ARCHITECTURE_AND_FAIRPLAY.md`](docs/ARCHITECTURE_AND_FAIRPLAY.md)。

## 仓库与 Submodule 结构（统一归属美术对应账号 `luyuan-cpp`）

| 目录 | 子模块仓库 | 职责 |
|---|---|---|
| `art/` | `luyuan-cpp/linghudazhuozhan-art`（**Private · Git LFS**） | Git LFS 瘦身正式运行时美术单一数据源（提取自 `luyuan-cpp/qqtang-daoist-art-backup@d48dead250316a4634682859f579f304601e0596`：849 个正式运行时文件，含四位经典主角全套动作、盘龙铜灯兽首领、春节 v6 英雄 UI 与 17 项精确九宫格、糖泡皮肤 `1189`/`1445`、21 首音频及 `d48dead2` 末批 8 条路径 49 帧；较 7,168.14 MiB 原始交付瘦身 **98.85%** 至 **82.27 MiB**，698 个唯一二进制对象走 Git LFS） |
| `client/` | `luyuan-cpp/linghudazhuozhan-client`（Public） | Unity `7000.0.0a22` 全平台跨端客户端（3 大运行时底座 + 统一 `IPlatformService` + 主机手柄焦点预留 + UGUI `EventSystem` + 安全区 + 17 项春节 UI 九宫格自动导入 + `LinghuSocketBridge.jslib` WSS/HTTPS 桥接 + `< 4 MiB` 小游戏首包与远端 CDN 分包，零客户端媒体入库） |
| `server-platform/` | `luyuan-cpp/linghudazhuozhan-server-platform`（Public） | 局外平台服（基于 `luyuan-cpp/xuanming-server-mmo@921f7e89` 干净基线，**零修改上游原有文件**，保留 `upstream` 上游 Bug 同步链路；独立新增 `go/lh_lobby/` 提供多端登录、409 冲突保护云存档、1–4 人弹性房间与开黑全队春节视觉共鸣/房主共享 DLC、良心 0 数值直购与缺件 85 折礼盒/好友赠礼/永久免广告卡/永不过期游历通行证/4 周滚存蓄水池、HMAC-SHA256 战斗桥接与原子持久化） |
| `server-battle/` | `luyuan-cpp/linghudazhuozhan-server-battle`（Public） | **全新独立 Go 多人实时泡泡竞技与合作探险战斗服**（零第三方依赖、不依赖 `xuanming-server-mmo` 战斗服；内置 RFC 6455 WebSocket + CORS、20Hz 15×13 格权威模拟、拐角平滑、连环引爆、被困 4 秒队友救援与铜针自救、5 种模式与 4 种对称联机词缀、露玉水团双波 + 盘龙铜灯兽首领、`d48dead2` 4 组地图触发机关、HMAC 票据断线重连与 3 次退避重试签名结算回调） |

## 快速开始（换电脑无缝接续）

```powershell
# 1. 克隆主控仓与全部 4 个子模块（自动拉取 art/ 的 Git LFS 实图）
git clone --recurse-submodules https://github.com/luyuan-cpp/linghudazhuozhan.git
cd linghudazhuozhan

# 2. 为 server-platform 挂接上游 xuanming-server-mmo 远端（后续同步上游 Bug 修复用）
pwsh ./tools/setup_remotes.ps1

# 3. 同步 849 项正式运行美术（82.27 MiB，含 17 项九宫格与 d48dead2 49 帧）到 Unity
python ./tools/sync_art_to_unity.py

# 4. 生成小游戏首包（2.719 MiB < 4 MiB 硬红线）与 5 个远端 CDN 分包清单
python ./tools/build_cdn_bundles.py

# 5. 一键编译并启动本地双服（lh-battle :19500 + lh-lobby :19480）
pwsh ./tools/dev_stack.ps1

# 6. 运行生产模式跨仓真实全栈 E2E 联调（零 pip 依赖，LH_ENV=production 实测全 8 阶段）
python ./tools/e2e_fullstack_test.py
```

## Unity 接入与批处理验证

1. 使用 **Unity 7000.0.0a22** 打开 `client/`。
2. `Assets/Editor/LinghuArtAssetPostprocessor.cs` 自动读取 `Assets/Art/ui/controls/nine_slice_borders.json` 为全部 17 项春节 UI 控件写入精确九宫格边距，并应用 Android/iOS ASTC 6x6 与 WebGL 贴图压缩策略。
3. 点击菜单 **`灵葫大作战 / 1. 扫描 Assets/Art 并生成联机主场景与自检`**（或执行 `-batchmode -executeMethod Linghu.Editor.LinghuSceneAndVerifyBuilder.BuildAndVerifyBatch`），自动生成 `Assets/Resources/LinghuArtRegistry.asset`、`Assets/Scenes/LinghuMain.unity` 与校验回执 `client/IntegrationReports/unity_batch_verification.json`。

## 玩家体验四条硬红线与良心商业化（「不肝、不氪、不像上班、随时玩」）

- **不像上班**：无体力限制、无强制每日一条龙、无限时打卡焦虑、无滚服战力榜；4 周滚存回归蓄水池回归不掉队。
- **不氪（零 Pay-to-Win）**：服务端 `fairplay.Catalog.Validate()` 与客户端 `LinghuFairPlayGuard` 双端强锁 `combat_bonus == 0`、`is_gacha == false`，4 位经典主角全免费且基础数值完全一致。
- **不肝（随时玩、随时停）**：单局 3–4 分钟紧凑节奏；1 人建房秒配服务器演武 AI 开战，2–4 人随时房号开黑，支持 HMAC 票据断线重连。
- **按端分层良心变现**：
  - **PC / 主机端**：低价买断本体 + 房主拥有全房 1–4 人共享的内容扩展 DLC。
  - **小游戏 / 网页端**：严禁强制插屏（服务端 403 硬拦截）；仅提供纯自愿激励视频 + 一次性低价 **「永久免广告特权卡」**（买断后直接跳过广告领外观币）。
  - **全平台长期营收**：明码标价 0 数值纯外观直购（含缺件 85 折礼盒补齐与好友赠礼）+ **「永不过期游历通行证」**（绝不赛季清零）+ **开黑房全队 1–4 人春节招财视觉共鸣共享**。
