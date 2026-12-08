# 《灵葫大作战》全栈架构评估、全平台适配与良心商业化设计

## 一、服务端架构评估与落地结论

### 1. 架构评估：为什么「`xuanming-server-mmo` 局外平台服 + 独立 Go 多人实时战斗服」是最优解？

| 维度 | 评估结论 | 本项目落地方式 |
|---|---|---|
| 局外通用能力复用与上游 Bug 跟进 | **合适且低维护成本**。账号、云存档、商城、通行证、社交房间属于低频 HTTP/JSON 业务，挂接 `luyuan-cpp/xuanming-server-mmo` `upstream` 远端便于后续低冲突跟进上游严重 Bug 修复。 | `server-platform/` 以 `xuanming-server-mmo@921f7e89ce37e5382bf6974b1b87fd76a054f088` 为干净基线，**零修改任何上游原有文件**；全部新业务隔离在独立目录 `go/lh_lobby/`，随仓提供 `sync_upstream_bugfix.ps1` 与 `tools/setup_remotes.ps1`。 |
| 多人实时泡泡竞技与探险战斗 | **绝不能复用原 MMO 回合制战斗服**。《灵葫大作战》核心乐趣是 20Hz 实时走位、拐角滑行、连环水泡引爆、被困 4 秒队友救援/铜针自救、踢泡、推箱、抢包山与 3 波盘龙铜灯兽共斗，必须独立设计轻量高并发权威模拟服。 | 在 `server-battle/` 独立实现零第三方依赖 Go 20Hz 权威实时战斗服（内置 RFC 6455 WebSocket），通过 3 个清晰 HMAC-SHA256 接口与平台服彻底解耦：`POST /internal/rooms/create`、`/ws?room_id=...&ticket=...`（含断线重连）、`POST /internal/settlement`（3 次退避重试 + `room_id` 幂等）。 |
| WebGL / 国内外小游戏兼容性 | **必须零裸 TCP、原生 CORS、扁平 JSON**。微信/抖音/快手/Poki 等沙盒环境禁用裸 TCP Socket，Unity `JsonUtility` 不支持顶层动态 `map[string]any`。 | 双服全部 HTTP/WS 路由内置 CORS 预检放行（`OPTIONS` -> `204`），全协议 DTO 严格使用显式结构与扁平数组；客户端 PC/移动走 `ClientWebSocket`，WebGL/小游戏走 `LinghuSocketBridge.jslib` 自动适配 `wx`/`tt`/`ks`/`qq`/`my`/`qg`/标准 `WebSocket`。 |

---

## 二、全主流热门平台 Unity 客户端架构（3 大运行时底座 + 1 层 `IPlatformService`）

核心玩法、网络同步与 UI 逻辑**零平台耦合**，所有渠道差异（登录票据、好友邀请、合规支付、自愿激励视频/免广告卡、云存档、上报与安全区）统一收口至 `Linghu.Platform.IPlatformService`：

1. **PC / 桌面端底座（`PcDesktopPlatformService`）**
   - 目标平台：**Steam（含 Steam Deck）**、**WeGame**、**Epic Games Store**、**TapTap PC**、**itch.io**。
   - 适配要点：键鼠（后按优先 4 向键栈）+ 手柄双输入，预留 Steamworks 票据登录、好友房号邀请、成就与云存档，16:9 / 16:10 宽屏安全区。
2. **原生移动端底座（`MobileNativePlatformService`）**
   - 目标平台：**TapTap**、**好游快爆**、**B 站游戏中心**、**4399**、**App Store（国区/海外）**、**Google Play**、华为/小米/OPPO/vivo/应用宝，以及 **鸿蒙原生（HarmonyOS NEXT）**。
   - 适配要点：虚拟摇杆与触控快捷按钮（放泡/铜针/踢泡/推箱）、刘海屏/折叠屏安全区（`LinghuSafeAreaFitter`）、`LinghuArtAssetPostprocessor` 自动配置 Android/iOS ASTC 6x6 贴图压缩。
3. **WebGL / WASM 小游戏与网页底座（`WebGlMiniGamePlatformService`）**
   - 国内小游戏：**微信小游戏（`wx.*`）**、**抖音小游戏（`tt.*`）**、**快手小游戏**、**QQ 小游戏**、**B 站小游戏**、**支付宝小游戏**、**手机厂商快游戏（华为/OPPO/vivo/小米）**。
   - 海外网页与社交小游戏：**Discord Activities**、**YouTube Playables**、**Poki**、**CrazyGames**、**Telegram Mini Apps**。
   - 硬性指标：纯 WSS/HTTPS 零裸 TCP；`tools/build_cdn_bundles.py` 强制校验首包 `core-boot.zip < 4 MiB`（实测 **2.719 MiB**），完整角色动作、首领、地图与音频走远端 CDN 分包按需加载（`StreamingAssets/cdn_manifest.json`）。
4. **主机平台预留（`ConsoleReservedPlatformService`）**
   - 目标平台：**Nintendo Switch（含 Switch 2）**、**PlayStation 5**、**Xbox Series X|S**。
   - 适配要点：3% 电视过扫描安全区、统一手柄映射、场景完整挂载 UGUI `EventSystem` + `StandaloneInputModule` + `LinghuUiFocusNavigator` 焦点导航，绝不写死纯鼠标交互。

---

## 三、玩家体验四条硬红线与良心商业化体系（「不肝、不氪、不像上班、随时玩」）

### 1. 四条体验硬红线（已写入双端代码强校验，违背即阻断）
- **不像上班（绝不逼打卡）**：无体力限制、无强制每日一条龙、无限时日常焦虑、无滚服战力榜；提供 **4 周滚存回归蓄水池**（`reservoir_coins`），隔几天上线自然领走零掉队。
- **不氪（零 Pay-to-Win）**：服务端 `fairplay.Catalog.Validate()` 与客户端 `LinghuFairPlayGuard` 双端强锁 `combat_bonus == 0`、`is_gacha == false`；关羽/林冲/孙悟空/赵云 4 位经典主角全员免费开放且基础战斗数值完全一致。
- **不肝（随时玩、随时停）**：单局 3–4 分钟紧凑节奏；1 人建房秒配服务器演武 AI 即刻开战，2–4 人随时房号开黑，支持断线 HMAC 票据秒级重连。
- **无痛成长**：对局自然产出外观币与通行证经验，绝不设数值卡点。

### 2. 按端分层的良心变现体系
- **PC / 主机端**：低价买断本体 + **房主共享内容 DLC**（`dlc_spring_expedition_pack`，只要房主拥有，同房 1–4 名好友共享秘境与节庆内容）。
- **小游戏 / 网页端**：服务端 `/api/v1/ads/reward` 与客户端 `LinghuFairPlayGuard` **硬拦截任何 `forced_interstitial` 强制插屏请求（403）**；仅保留纯自愿激励视频 + 一次性低价 **「永久免广告特权卡」**（`perm_ad_free_card`，买断后调用奖励接口自动 `ad_skipped: true` 跳过广告直领外观币）。
- **全平台长期营收（明码标价纯外观直购）**：春雷灯笼糖泡 `1189`、金龙贺岁糖泡 `1445`、经典主角朱绢/靛绢试穿服饰、入场战旗、结算 MVP 动作、头像框与联机表情包；支持 **Steam 式缺件 85 折礼盒补齐**（自动扣除已拥有项）与好友赠礼，带 `receipt_id` 幂等防重复扣款。
- **「永不过期」游历通行证**：`pass_spring_vol1` 硬锁 `never_expires == true`，绝不赛季清零逼肝。
- **多人开黑视觉共鸣裂变**：房内任意一名队友拥有并装备「招财聚宝道场主题」（`resonance_spring_wealth_hall`），全房 1–4 人即时共享春节招财视觉氛围（0 战斗属性加成）。

---

## 四、克制扩展原则与末批 `d48dead2` 美术闭环

- **克制扩展**：只落地真正提升多人耐玩度的机制——5 大原汁原味模式（`classic_pvp`、`bun_grab`、`box_push`、`soccer_kick`、`coop_expedition`）+ 4 种全员对称联机房间词缀（`standard`、`speed_festival`、`chain_fire`、`treasure_drop`）；不堆砌装备强化、抽卡或冗杂系统。
- **`d48dead2` 末批 8 条路径 49 帧实机接入**：
  - 露玉水团桶沿露珠与金光副层（28 帧）接入 `coop_expedition` 露玉水团 `has_secondary_coat: true` 与 `LinghuArtRegistry`；
  - 4 组地图触发序列（17021 石闸 / 5021 珊瑚立石 / 5034 帆船 / 19032 翡翠帐篷，共 14 帧）接入 `server-battle` 交互机关同步状态与 Unity 资产表；
  - 2 组 `LifeTime=-1` 备用破坏序列（6008 常青树 / 5026 珊瑚金器，共 7 帧）完整保留在 `art/runtime/native-final-d48dead2/map-optional-die/` 与 Unity `LinghuArtRegistry`。

---

## 五、作图与工程分工规范

- 架构、协议、服务端/客户端代码、资源接入、编译与自动化测试全部由 Gemini 完成。
- 后续新增/修补 UI 与美术优先调用本机多 Key 轮换脚本 `%LOCALAPPDATA%\DaoGameImageApi\Invoke-ImageApi.ps1`（锁定 `gpt-image-2.6-sunburst` + `max` 最高画质，实际传入 `F:\work\image` 道家 Q 版参照原图并自然融入春节招财元素，每次汇报四项来源与 `.generation.json` 回执；严禁提交任何明文 Key）；仅当全部 Key 不可用（返回 `fallback: "CODEX"`）时交由 Codex 纯作图切图。
