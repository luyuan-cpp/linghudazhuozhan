# 《灵葫大作战》（LinghuDazhuozhan） AI 协作与必装游戏开发 Skills 入口

> `CLAUDE.md` 通过 `@AGENTS.md` 单行导入本文件，Codex / Claude Code / Antigravity / Copilot 共同遵守。

- **技术栈**：Unity 客户端 + Go 权威战斗服 + 平台服
- **核心品类**：道家轻竞技派对/泡泡炸弹多人乱斗

## 1. 红线与优先级（强制）

1. **优先级**：`本轮用户显式指令 > 本仓规范（README/CLAUDE/AGENTS） > 全局良心商业化与零拒审红线 > 外部 GameDev Skills`。
2. **良心商业化 & 零拒审 & 反「像上班」红线**：严禁 Pay-to-Win 卖数值、概率抽卡赌数值、强制插屏广告、绕过官方支付/个人收款码/外链捐赠；严禁每日签到/定时领体力/日清一条龙打卡焦虑；坚持**有空就玩、随时能停、零数值外显纯外观/永久免广/买断 DLC**。
3. **版本安全**：动手前先看 `git status -sb`，严禁覆盖或回退既有未提交改动；第十节已授权验证后正常推送，严禁未经明确授权执行 `git tag`；仓库文档与脚本一律使用相对路径或 `~/.agents/...`，禁止写死本机盘符。

## 2. 本项目 5 维度优化优先调用的 GameDev Skills

> 所有 38 仓游戏开发 Skills 已统一安装到 **Codex (`~/.codex/skills`)、Claude Code (`~/.claude/skills`)、Antigravity (`~/.gemini/config/skills`)、Copilot (`~/.copilot/skills`) 与 `~/.agents/skills`**；全量仓库缓存位于 `~/.agents/gamedev-skills-repos/`，跨仓检索优先调用总路由 **`gamedev-skills-hub`**。

| 优化维度 | 本项目优先调用 Skills | 核查重点 |
|---|---|---|
| **① 代码、联机与客户端性能** | `claude-code-game-studios`、`unity-csharp-scripting`、`unity-build-pipeline`、`optimize-web`、`multiplayer-networking`、`game-arch-patterns`、`game-perf-patterns`、`gamedev-security-audit`、`gamedev-perf-profile`、`gamedev-soak-test` | GC 热路径、合批/图集、WebGL/IL2CPP 裁剪、服务端输入校验与限体、断线重连与压测/Soak |
| **② 策划文档与数值平衡** | `gamedev-balance-check`、`level-design`、`ai-behavior-trees-utility-ai`、`game-ai`、`procedural-gen`、`gamedev-launch-checklist` | 数值成长曲线、产出/消耗闭环、防退化策略、类人 PvE AI 节奏、反上班合规与上线清单 |
| **③ UI / UX 与字体排版** | `game-ui-workflow`（全套 8 件）、`game-ui-ux`、`ui-ux-pro-max`、`create-ui`、`optimize-text-mesh-pro` | 安全区/小游戏胶囊避让、事件驱动 HUD、手柄/键鼠焦点导航、TMP 字体回退与 1:1 视觉还原 |
| **④ 角色、骨骼动画与特效** | `sprite-gen`、`spine-animation-ai`、`unity-animation`、`sprite-editor`、`manage-sprite-atlas`、`pixelfx`、`pixelcore`、`create-vfx-effects`、`create-game-assets` | 角色骨骼/状态机过渡、SpriteAtlas V2 合批、受击闪白与命中粒子特效、像素/道家 Q 版画风统一 |
| **⑤ 场景、手感、相机与音频** | `game-feel`、`camera-systems`、`shader-programming`、`unity-tilemap-2d`、`audio-design`、`optimize-audio`、`route-audio-to-mixer-groups`、`craft-game-floors`、`input-systems`、`physics-tuning` | 帧率无关指数相机跟随、`trauma^2` 震屏与顿帧、移动端 Shader 精度、AudioMixer 总线与分贝音量滑块 |

## 2.5 成品标杆四大品质门禁（强制，2026-12-10 负责人定）

> **当前定位**：本项目**核心代码逻辑均已实现**，现阶段唯一目标是从“60 分功能 Demo”打磨至**「90 分成品游戏标杆」**。严禁把 38 仓 Skills 仅当“顺手参考”，必须将其作为**强制质量门禁**——没有实机截屏对照、视觉评分卡或 Python 万局仿真数据，一律不得宣称品质过关。

| 品质板块 | 强制绑定 Skills | 核心落地动作（告别程序美术与拍脑袋调表） | 必交过关证据 |
|---|---|---|---|
| **① UI 品质** | `ui-commercial-1to1-pipeline`（玄冥 1:1 同源标准 V2）、`game-ui-workflow`、`game-ui-ux`、`optimize-text-mesh-pro` | 停掉“代码硬拼面板”：先锁 1 页视觉契约（色板/3 级字号/描边/圆角）→ `gpt-image-2.6-sunburst (max)` 定稿 3 张基准母图（大厅/战斗 HUD/结算）→ 同源拆件（`shell_empty.png` + `slices/` + `layout.json`、`static_max_diff == 0`）+ 商用楷体 `LXGWWenKaiLite` → 客户端 `1920×1080` `scale=1.000` 1:1 落地 | 实机/Editor 1920×1080 离屏截屏与基准母图并排对照 + 安全区/胶囊避让全绿 |
| **② 场景品质** | `dream-loop`、`craft-game-floors`、`shader-programming`、`camera-systems` | 截取现有实机画面生成同构图成品目标图（`.dream-loop/target.png`）→ 强制**三层明度/饱和度分离**（地面远景低饱和，角色/弹幕高对比+脚底投影+边缘光）→ 补环境粒子/水波 Shader + 指数平滑相机 + 色彩分级/暗角 | 优化前后实机截屏对比 + `visual-scorecard` 逐项评分记录 |
| **③ 角色动作与手感** | `spine-animation-ai`/`sprite-gen`、`unity-animation`、`game-feel`、`create-vfx-effects`/`pixelfx`、`audio-design`、`route-audio-to-mixer-groups` | 动作补齐 **4 段节奏**（前摇 → 挤压拉伸爆发帧 → 30–60ms 命中定帧 → 收招缓冲）+ **受击三连击**（0.08s 白闪 Shader + 击退 + 命中粒子 + `trauma^2` 微震 + 弹跳跳字）+ **音效绑定**（3–5% 随机音高、`AudioMixer` 分贝总线与爆发 Ducking） | 关键动作/受击反馈实测分帧截屏或录屏 + `AudioMixer` 总线核验 |
| **④ 策划与数值品质** | `gamedev-balance-check` + 品类 Skill（`roguelike`/`card-game`/`tower-defense`/`rpg`）+ `level-design` | 先定硬体验指标（TTK、单局时长、1/3/5 分钟爽点节奏、主流流派胜率差 ≤ 8%）→ **强制写 Python 蒙特卡洛仿真跑 5,000–10,000 局**抓出退化策略与刮痧/暴毙断点 → 严守反「像上班」与零 P2W 红线 | 可复现 Python 仿真脚本 + 通关率/流派/经济曲线报告落盘 `docs/` |

**单项目 4 步推进闭环**：① 截实机 3 屏定视觉契约与 `target.png` 靶图 → ② 跑 Python 万局仿真调表并补齐动作 4 段手感与 `AudioMixer` → ③ 按靶图 1:1 换装成品 UI 与三层明暗场景 → ④ 真实编译/冒烟/截屏过关并沉淀复用。

## 2.6 本地 Codex 生图

仅使用本机已登录 Codex 通道和完整规范第九节规定的最高规格。生图脚本必须带 -ForceCodexFallback，禁止使用外部图片 API Key。无法核实实际模型、画质或尺寸时停止生图并交接，不把请求参数当作调用证明。

## 3. 必装游戏开发专项 Skills 清单（38 仓全量，来源于 `luyuan-cpp/gamedev-agent-skills-list`）

- **来源仓库**：`https://github.com/luyuan-cpp/gamedev-agent-skills-list`
- **换电脑一键装齐**（在主控工作区根目录运行，自动克隆全部 38 仓到 `~/.agents/gamedev-skills-repos/` 并同步 96 项核心直装 + `gamedev-skills-hub` 到 Codex / Claude Code / Antigravity / Copilot）：
  ```powershell
  pwsh -NoProfile -File scripts/install-gamedev-skills.ps1
  ```

### 全部 38 个必装游戏开发仓库明细

| 分类 | 仓库 | 核心覆盖 |
|---|---|---|
| **一站式全流程 (5)** | `Donchitos/Claude-Code-Game-Studios` | 49 岗位 Agent + 78 工作流 Skill + 14 条分目录规则（Gameplay/Networking/UI/AI/Shader） |
| | `gamedev-skills/awesome-gamedev-agent-skills` | 79 细分 Skill + 智能路由（12 引擎 + 手感/UI/音频/相机/Shader/AI/类型模板） |
| | `htdt/godogen` | `engine-guide` + `asset-gen`（2D/3D/音频资产生成） |
| | `nexu-io/opengame` | 跨 20+ Agent 游戏模板与 3C/动画/美术 Skill |
| | `OpenDCAI/GameFactory-3A` | 3A 角色/场景/绑定/动作/VFX 全链路 QA 与生成 |
| **游戏 UI 专项 (5)** | `majidmanzarpour/threejs-game-skills` | 10 个 Three.js 游戏 UI/画面/VFX/移动端适配/QA Skill |
| | `guiguiyan930-source/game-ui-design-workflow` | 8 个中文游戏 UI 垂直工作流 Skill（PRD→规范→页生成→组件拆解→切图图集） |
| | `zimo-xiao-zheng/godot-ui-integration` | 设计稿转 Godot UI 与运行时视觉一致性比对 |
| | `winyunq/UnrealMotionGraphicsMCP` | UE5 UMG 界面与 HLSL 材质 MCP + Skill |
| | `nextlevelbuilder/ui-ux-pro-max-skill` | 通用 UI/UX 配色、排版层级与设计系统补强 |
| **场景与 3D 资产 (6)** | `arjun988/blender-skills` | 94 个 Blender 专家 Skill + `blender-director` |
| | `EL4CTEO/blender-skills` | 28 个 CI 验证 Blender 5.3 生产级 Skill |
| | `scenario-labs/skills` | 风格统一贴图/场景道具/音频/3D 资产与 DCC 管线 |
| | `achimala/dream-loop` | Blender + 生图 + Critic 多轮自检 3D 场景 |
| | `sixtysevenlf/dsh-blender-plugin` | GUI Blender 建模与事务回滚配方库 |
| | `viettranx/3dviz-pro-max` | 交互式 Three.js / Blender 3D 场景构建 |
| **角色/动画/特效 (7)** | `patch-gg/pixelfx` | 244 个代码驱动像素风游戏特效与编写 Skill |
| | `aldegad/sprite-gen` | 2D 角色精灵表与动画图集（分状态行/去底/切帧） |
| | `xikhar/pixelcore` | 分层动态光照像素风角色/动画/场景/UI |
| | `danielwh2/sprite-stacking` | 四视图像素角色转可旋转伪 3D 堆叠精灵 |
| | `GenielabsOpenSource/spine-animation-ai` | Spine 2D 角色骨骼自动绑定与动作生成 |
| | `with-pebbly/aseprite-ai-artist` | 直连 Aseprite 绘制像素角色与帧动画 |
| | `majidmanzarpour/blender-game-skills` | 概念图转可绑定 3D 游戏角色 |
| **客户端 & 引擎直连 (9)** | `IvanMurzak/Unity-MCP` | Unity Editor 直连 MCP + CLI + PlayMode 闭环测试 |
| | `Besty0728/Unity-Skills` | Unity 自动化 Skill 套件（权限分级/`dryRun`/失败回滚） |
| | `Unity-Technologies/skills` | **Unity 官方** 37 个生产级 Skill（WebGL 优化/SpriteAtlas/TMP/音频/UI/QA） |
| | `Unity-Technologies/unity-agent-plugin` | **Unity 官方** Agent 插件索引（`using-unity`） |
| | `EpicGames/unreal-engine-skills-for-claude-code-plugin` | **Epic 官方** UE5 MCP 与工具集 Skill |
| | `quodsoler/unreal-engine-skills` | 31 个 UE5 C++ 专项 Skill（GAS/Replication/多线程/UMG） |
| | `thedivergentai/Game-Dev-Agentic-Skills` | 184 个 Godot 4.7+ 与 Bevy ECS 玩法蓝图 Skill |
| | `jame581/GodotPrompter` | 70 个 Godot 4.x 架构与编码规范 Skill |
| | `op7418/guizang-game-skill` | 中文 3D 浏览器动作游戏端到端 Skill |
| **服务器与多人联机 (6)** | `FlameskyDexive/Legends-Of-Heroes` | ET 10（.NET 10 + Unity）双端实战与 YAML/AI Bridge Skill |
| | `ShrugYu/game-client-to-server-reverse` | 从 Unity/UE/Cocos 客户端反推协议并生成服务端 |
| | `HermeticOrmus/claude-code-game-development` | 跨引擎多人网络/游戏架构/性能/AI/特效插件 Skill |
| | `colyseus/skill` | Colyseus v0.18 房间制多人后端官方 Skill |
| | `sickn33/antigravity-awesome-skills` | 通用后端/工程超大索引（落盘 `CATALOG.md` 按需检索，**禁整仓盲装**） |
| | `alirezarezvani/claude-skills` | 工程与后端架构技能库（落盘 `engineering/` 按需检索） |

### 三端直装 96 项核心 GameDev Skills 汇总

- **聚合总路由与工作室规则（4）**：`gamedev-skills-hub`（38 仓总索引）、`claude-code-game-studios`（14 规则 + 49 岗位 + 78 技能）、`gamedev-router`、`unity-mcp`
- **跨引擎核心学科与玩法类型（19）**：`ai-behavior-trees-utility-ai`、`audio-design`、`camera-systems`、`create-game-assets`、`game-ai`、`game-feel`、`game-ui-ux`、`input-systems`、`level-design`、`physics-tuning`、`procedural-gen`、`save-systems`、`shader-programming`、`steam-publish`、`roguelike`、`card-game`、`tower-defense`、`rpg`、`create-vfx-effects`
- **Unity 官方与高星实战（24）**：`unity-animation`、`unity-build-pipeline`、`unity-csharp-scripting`、`unity-input-system`、`unity-navmesh`、`unity-physics`、`unity-scriptableobjects`、`unity-tilemap-2d`、`optimize-web`、`manage-sprite-atlas`、`optimize-text-mesh-pro`、`optimize-audio`、`route-audio-to-mixer-groups`、`craft-game-floors`、`create-ui`、`project-auditor-fixes`、`configure-2d-pixel-perfect`、`sprite-editor`、`implement-in-app-purchases`、`instrument-game-telemetry`、`build-multiplayer-game`、`using-unity`、`unity-skills`、`unity-yaml-editing`
- **Unreal Engine 5（14）**：`unreal-mcp`、`unreal-skill`、`ue-networking-replication`、`ue-gameplay-abilities`、`ue-actor-component-architecture`、`ue-async-threading`、`ue-ui-umg-slate`、`umg-mcp-authoring`、`umg-material-mcp`、`unreal-behavior-trees`、`unreal-cpp-gameplay`、`unreal-enhanced-input`、`unreal-niagara`、`unreal-packaging`
- **游戏 UI / 美术 / 动画 / 特效 / Web（25）**：`game-ui-workflow`、`game-ui-product-design`、`game-ui-specification`、`game-ui-page-generator`、`game-ui-extension`、`game-ui-component-breakdown`、`game-ui-sprite-sheet-splitter`、`game-ui-asset-pipeline`、`ui-ux-pro-max`、`godot-ui-integration`、`asset-gen`、`engine-guide`、`pixelfx`、`sprite-gen`、`pixelcore`、`sprite-stacking`、`spine-animation-ai`、`blender-image-to-3d`、`dream-loop`、`blender-modeling`、`3dviz-pro-max`、`guizang-game-skill`、`threejs-game-director`、`threejs-aaa-vfx-builder`、`threejs-qa-release`
- **多人联机与工作室质量门禁（10）**：`multiplayer-networking`、`game-arch-patterns`、`game-perf-patterns`、`game-client-to-server-reverse`、`colyseus-multiplayer`、`gamedev-balance-check`、`gamedev-perf-profile`、`gamedev-security-audit`、`gamedev-soak-test`、`gamedev-launch-checklist`

<!-- linghu-spec:start -->
## 《灵葫大作战》完整开发与验收规范

以下十节是验收要求。实际完成状态以交接记录、版本和复测证据为准。Codex 接管工程与美术，停用 Gemini，包括慢脑路由。对已有仓库、依赖和模块先核实再补缺。逐项对齐范围限于项目自有或提供的授权基线，商业竞品只比较通用机制。每步验证后按第十节执行普通提交和推送，禁止改写历史。

### 一、仓库与 Submodule 管理 + LFS 瘦身
1. 在当前目标 GitHub 账号下建立主控仓库，把当前已有美术/基础内容作为 submodule 纳入；客户端、平台服、战斗服也分别在该账号下建仓并作为主控仓的 submodule 统一管理。
2. 做好 Git LFS 瘦身：拆分大二进制与文本代码，压缩冗余/非必要大文件，避免历史包袱膨胀以及后续各类小游戏首包超限，同时保证正式运行时素材画质与可用性不受损。

### 二、服务端架构评估与实现（平台服跟进上游 + 独立多人战斗服）
1. 局外平台服基于/Fork `https://github.com/luyuan-cpp/xuanming-server-mmo` 并保留 `upstream` 上游同步链路，方便以后上游修复普通 Bug 或严重 Bug 时低冲突同步跟进；本项目新增的局外业务逻辑一律放在独立目录中，零修改上游原有文件，彻底解耦隔离。
2. **本游戏要做的是多人联机游戏，不是单人游戏**，但**不要依赖**原 `xuanming-server-mmo` 仓库里的战斗服；请在本项目下新建一套**独立的本游戏多人实时/联机战斗服**，通过清晰、轻量的接口与平台服解耦对接（建房、鉴权/重连票据、结算回调）。
3. 接口层默认做好 WebGL / 小游戏所需的 **CORS 预检放行**，以及兼容 Unity `JsonUtility` 序列化的扁平数组字段（不要只返回无法反序列化的动态 map）。

### 三、全主流热门平台 Unity 客户端（3 大运行时底座 + 统一 `IPlatformService` 适配层）
客户端使用 **Unity** 开发，采用 **3 大运行时底座 + 1 层 `IPlatformService` 平台适配接口** 解耦设计（登录、账号票据、好友邀请、支付、广告、云存档与上报统一收口至 `IPlatformService`，核心玩法与联机同步逻辑零平台耦合），覆盖国内外全主流热门平台：
1. **PC / 桌面端底座（Windows / macOS）**：覆盖 **Steam（含 Steam Deck）**、**WeGame**、**Epic Games Store**、**TapTap PC**、**itch.io**；支持键鼠 + 手柄双输入，预留 Steamworks 适配与 16:9 / 16:10 宽屏安全区。
2. **原生移动端底座（Android / iOS / 鸿蒙）**：覆盖 **TapTap**、**好游快爆**、**B 站游戏中心**、**4399**、**App Store（国区/海外）**、**Google Play**、国内主流安卓商店（华为/小米/OPPO/vivo/应用宝）以及 **鸿蒙原生（HarmonyOS NEXT）**；适配触控操作/摇杆、刘海屏/折叠屏安全区、ASTC 压缩与分包热更。
3. **WebGL / WASM 小游戏与网页底座**：覆盖国内小游戏（**微信 `wx.*`、抖音 `tt.*`、快手、QQ、B 站、支付宝、手机厂商快游戏**）与海外网页小游戏（**Discord Activities、YouTube Playables、Poki、CrazyGames、Telegram Mini Apps**）；严禁裸 TCP Socket，统一走 **WSS / HTTPS**，JS 桥接层自动识别各小游戏 Socket，运行时美术走 Addressables / CDN 远端分包加载并严控首包体积（<= 4 MiB）。
4. **主机平台预留（后期移植）**：预留 **Nintendo Switch（含 Switch 2）**、**PlayStation 5**、**Xbox Series X|S** 的统一手柄映射与 UI 焦点导航，不写死纯鼠标交互，并确保场景完整挂载 UGUI `EventSystem` 与输入模块。

### 四、一端三风格配置驱动换皮 + 主城首包优先/分城按需下载架构（UI + 角色 + 地图，1 个客户端 = 3 套风格游戏）
核心目标：**玩法逻辑、数值、碰撞/棋盘规则、联机协议 100% 同一套，仅视觉皮肤与风格不同**；**绝不把 3 套风格或全部城市/地图一次性全塞进首包撑爆包体**，而是由配置决定默认优先首包风格、首次只下载主城资源包，其余风格与未开启城市均按需拉取：
1. **三套独立美术风格版本（UI + 角色/单位 + 地图/场景全覆盖）**：
   - **`dao_q`（道家 Q 版国风）**：明快雅致的国风道家 Q 版角色/单位、朱砂/鎏金/青玉/宣纸质感 UI、国风仙山/古建筑地图；
   - **`coc_cartoon`（部落冲突式欧美明亮卡通奇幻风）**：高饱和明亮日景、欧美 3D 渲染感转 2D 粗轮廓大头 Q 比例、厚涂暖木/石砖/草地场景与强触感立体圆角按钮 UI（**全部角色/建筑/图标均为原创美术，严禁照搬或侵犯任何既有受版权保护的形象与商标**）；
   - **`native`（按本游戏自身题材定制的原生风格）**：贴合本游戏自身品类与辨识度的专属原创风格（若本游戏原生风格本身就是道家 Q 版，则改为差异化的第三套高辨识度原创风格，确保三套风格视觉反差鲜明）。
2. **2D / 2.5D 与 3D 角色的务实制作与换肤策略（不硬做、不降质）**：
   - **2D / 2.5D 游戏角色**：优先采用 **2D 骨骼动画（Spine 2D / Unity 2D Animation `SpriteSkin` 分层部件绑定，可配合 `spine-animation-ai` / `unity-animation` Skill）**制作，实现流畅动作与「一套骨骼多套风格/外观换装」，既大幅省包体又天然适配一端三风格与纯外观皮肤；
   - **3D 游戏模型**：如需新建或重做 3D 角色/建筑/道具模型，**优先检测并调用本机已安装的 Tripo（如有）生成**；在三风格切换时，**能直接给现有 3D 模型换贴图/材质球（Material/Texture Swap）实现风格统一的就直接换贴图（100% 复用原骨骼、动画与碰撞盒），如果 3D 模型结构或 UV 不支持直接换贴图、硬换会穿帮或变丑的就保持原样不强行硬换**（或按需走本地 Tripo 重做）。
3. **无原画/无 UI 预览图必须先重做定稿，且横屏/竖屏 UI 两套分开制作，再严格在定稿基础上继续往下做（硬前置门禁）**：
   - 三套风格分别归档在独立资源目录（如 `art/themes/<dao_q|coc_cartoon|native>/{ui/landscape, ui/portrait, characters, maps}/`）；
   - **凡是原本没有角色/场景原画、或没有完整 UI 预览图（或已有图平淡粗糙/残缺）的模块，严禁无图盲拼或凭空写界面！必须先用本地已登录 Codex（`gpt-image-2.6-sunburst` + `max` 最高画质）把 3 套风格的完整原画与「横屏版 + 竖屏版两套分开的 UI 预览母图」（主界面/核心弹窗/局内 HUD/结算、角色/单位原画、地图实景预览图）全部重做补齐并验收定稿**；
   - 后续所有切图、Unity `SpriteAtlas V2` 独立风格图集、2D 骨骼部件、3D 贴图/Tripo 资产与横/竖屏客户端装配，**一律严格以该定稿原画和预览母图为唯一基准继续往下做下去**，绝不中途另起炉灶或跑偏。
4. **配置驱动默认首包 + 独立风格远端包 + 运行期按需拉取热切换**：
   - **逻辑资源键彻底解耦**：客户端所有 UI、Icon、角色/骨骼皮肤、3D 贴图材质、地图加载**严禁写死具体风格路径**，统一通过 `ThemeManifest` / `IThemeAssetResolver` 按逻辑键（如 `ui/<panel>`、`icon/<key>`、`character/<id>`、`map/<stage>`）与当前横/竖屏朝向解析到当前激活风格的 `SpriteAtlas V2`、骨骼皮肤/材质表与 `layout.landscape.json` / `layout.portrait.json`；
   - **三套风格物理基准严格对齐**：角色脚底根点 Pivot、碰撞/判定框、地图逻辑坐标系三版本 100% 一致，不同风格的客户端可无缝同房联机；
   - **出包按配置决定默认优先包（绝不 3 套全塞进首包）**：提供统一风格打包配置（如 `config/theme_build_config.json` 及构建参数 `-DefaultTheme dao_q | coc_cartoon | native`、`-Orientation landscape | portrait | both`、`allow_runtime_theme_switch: true|false`）：
     - 出包时**只把配置指定的默认优先风格（例如默认优先 `dao_q` 或默认优先 `coc_cartoon`）的 1 套主城核心资源打进首包**，确保小游戏首包仍严格 ≤ 4 MiB；
     - 其余 2 套风格分别打包为**独立的远端风格资源包**（Addressables / CDN 分包：`pack_theme_dao_q` / `pack_theme_coc_cartoon` / `pack_theme_native`，各自附带清单 `theme_catalog.json`、版本号、体积与 SHA-256 校验）；
   - **运行期按需拉取资源并无缝热切换**：当玩家在游戏内选择切换到另一套风格时，客户端读取 `theme_catalog.json`，若本地未缓存则**按需从远端下载并校验目标风格资源包（带进度条与失败回退）**，就绪后释放旧风格图集/贴图并加载目标风格包完成热切换；若某个资源偶发缺失自动回退默认优先风格资源，绝不出现白块或红叉；若某渠道包体不想开放切风格，只需在配置中把 `allow_runtime_theme_switch` 设为 `false` 即可一键锁定。
5. **只下载主城资源包 + 未开启城市/场景按需分包下载门禁（极速进服，零全量等待）**：
   - **冷启动/首次进游只下载主城资源包**：首包与首次热更**仅拉取当前激活风格下的「主城 / 初始核心大厅与新手区资源包（`pack_<theme>_city_main`）」**，严禁把未开启的其他城市、高阶区域、后续章节或远端秘境地图在进游时一次性全量下载；
   - **未开启城市/区域进入前强制检测与提示下载**：其余每个城市/大区/场景均拆分为独立远端资源包（`pack_<theme>_city_<id>`，登记于 `city_pack_catalog.json`，含城市名、包体大小、版本号、SHA-256）；玩家点击传送或进入某个城市/场景时，统一经过 `ICityPackageGate` 校验：
     - **未下载（或本地版本过期）**：拦截进图并弹出**下载提示弹窗**（清晰展示目标城市名、包体体积与「立即下载并进入 / 暂不进入」按钮）；确认后展示实时下载进度、速率与校验状态，支持取消与失败重试，**下载校验完成后自动进入该城市**（未完成下载绝不强行切场景导致黑屏/缺地）；
     - **已下载且版本有效**：命中本地缓存直接正常秒进，不再重复弹窗；
   - 切换美术风格时，同样只优先拉取当前主城（及当前所在城市）对应的新风格资源包，其余未进入城市仍保持按需延迟下载。

### 五、游戏体验红线、高转化良心商业化与按需冲流水内容资产（「不肝、不氪、不像上班、随时玩」）
请将以下体验红线与高转化变现闭环完整写入设计文档并落地到服务端接口、客户端 UI 与数据校验中（可参照 `xuanming` 良心商业化 V2 经验）：
1. **玩家体验四条硬红线（写进校验逻辑，不可违背）**：
   - **不像上班（绝不逼打卡）**：绝不做定点领体力、强制每日一条龙、错过血亏的限时日常、滚服战力榜逼氪。
   - **不氪（零 Pay-to-Win）**：绝不卖数值（商城/外观硬约束 `combat_bonus == 0`）、不做概率抽卡赌数值；免费或买断玩家靠正常游玩即可体验全部核心玩法与完整流派。
   - **不肝（随时玩、随时停）**：单局节奏紧凑可控（短/中/长局可选或随进随退，单人支持随时暂存续局）、无体力卡死，支持单人秒开与好友随时开黑，长时间不上线再回来也不掉队。
   - **无痛成长与过审零风险**：局外成长与手记进度随正常游玩自然积累；国内无版号小游戏物理隐藏真钱内购与赠礼，激励视频默认关闭并按端门控。
2. **好玩又拉收入的按端分层变现组合（拒绝硬扩）**：
   - **PC / 主机端**：低价买断本体 + 高性价比内容扩展 DLC（支持「房主买断、全队共享游玩」与创始支持者典藏包）。
   - **小游戏与网页端**：严禁强制插屏与误触广告；仅提供周限额按需自愿激励视频 ＋ 一次性低价**「永久免广告特权卡」**（买断后直接跳过所有广告领奖）。
   - **高情感转化纯外观体系（物理隔离实付 SKU 与免费货币）**：
     - **同屏高频陪伴与排面**：角色/单位主题皮肤、**0 数值陪伴宠物**（全员送免费默认宠物保证 100% 公平，付费宠物主打同屏陪伴、高光欢呼、房间与战绩卡同框）、特效/数字/表现皮肤、入场与结算演出、聊天气泡、主题房间外观与分享卡底纹。
     - **转化三板斧**：① **1 局免费试穿/试带**（结算自动回收直推收藏，不授永久权）；② **Steam 式缺口 8.5 折套装/礼盒补齐包**（自动扣减已拥有单品并带报价防并发错买）；③ **好友纯外观赠礼**（带黑卡退款位图精准回收硬闸）。
   - **「永不过期」主题手记/通行证书架**：多卷自由切换、先玩后买（免费轨 + 典藏轨并行、零虚假红点、绝不赛季清零逼肝）。
   - **多人联机社交氛围消费**：开黑房内一人装备主题场景或点燃庆典气氛道具（如氛围烟火/全队单局外观共享体验）即可全队共享视觉氛围（0 战力加成、严格周上限防蹲点）。
3. **冲流水用的商业化内容资产（按需分批产出，严守零数值红线）**：
   - 优先补齐**最易展示、最易冲动消费的视觉与情绪资产**而非堆砌冗余系统（低门槛破冰档 ¥1~¥12、中坚复购皮肤/宠物/8.5 折礼盒与永不过期手记档 ¥18~¥68、PC 买断与全队共享 DLC 档）；所有资产均先在定稿风格预览图基准下通过本机已登录 Codex（`gpt-image-2.6-sunburst / max`，3D 按需走本地 Tripo）统一样式产出、落盘 `.generation.json` 回执、合入对应 Icon `SpriteAtlas V2` 图集并打通预览/局内/结算全链路。

### 六、原版/参考仓库 100% 玩法对齐 + 「凭什么选我们」核心特色玩法创造 + 零说教新手引导 + 双脑拟人 PVE & 自定义模板
1. **第一优先级硬红线：先与参照单机 / GitHub 原始参考仓库的玩法 100% 对齐，再做增量扩展**：
   - 如果本项目是参照某款项目自有单机版本或已获授权且可用的原始参考仓库开发，**动手扩展前必须先逐条清点原版/原始仓库的全部核心玩法机制、规则边界、数值节奏、角色/单位/技能/道具、关卡/模式与核心手感，做到 100% 完整对齐并实测跑通**（绝不允许漏做原版核心循环、偷工减料或把原版最好玩的手感改没了）；
   - 在原版 100% 完整对齐的基础上，再按「不肝、不氪、不像上班」红线，把市面同类型头部爆款的高乐趣精华玩法全面补齐（坚决剔除抽卡卖数值、体力卡死、每日打卡与滚服战力榜）。
2. **核心灵魂拷问与强制破局：「市面上那么多和我一模一样的游戏，玩家凭什么选择玩我们？特色吸引点在哪？」**：
   - **严禁做平庸换皮或廉价复刻！** 必须先做一轮残酷的竞品对比自查，明确回答「玩家为什么放着市面成熟同款不玩，要来玩我们的游戏？」——**绝不能拿“换了皮/是 AI 做的/加了个普通联机房”敷衍**；
   - **如果当前版本还没有足够让人一眼心动、玩 30 秒就想分享给朋友的突出特色，你必须主动构思、设计并完整实装 2~3 个竞品没有的『凭什么玩我们』独创杀手锏玩法**（结合本游戏品类量身打造，严守不肝不氪不像上班），例如：
     - **① 强互动多人协同化学反应与合体高光**：让跨端 6 位码秒开黑的队友之间产生真实「1+1>3」的技能/资源/规则联动，并可协同触发满屏「联机合体绝招/高光演出」（单人局由默认宠物/AI 搭档对等触发），天然适合 15 秒短视频传播；
     - **② 活人感双脑 PVE + 玩家自创 6 位码整活规则工坊**：把单调的死板电脑对手升级成会读局势、会骗招、会喊话的拟人对手，并让玩家/主播自定义趣味规则与难度生成 6 位码发群/发评论区一键拉人挑战，打造免费 UGC 裂变；
     - **③ 零门槛极速高潮模式 & 好友同图残局挑衅**：提供 60 秒~3 分钟开局即高潮的极速爽局，并支持每局结算生成 6 位挑衅码让好友一键复刻同种子/同配置对决。
3. **零说教、可跳过的 45 秒互动新手引导（必须完整做完并实测验收）**：
   - 严禁做成灰屏锁死、连弹 10 页文字的传统手游坐牢引导！
   - 必须在首局实操中用**非阻断气泡提示 + 目标高亮箭头** 45 秒内自然教会核心闭环（① 基础操作与核心反馈 → ② 关键博弈/躲避/反制手感 → ③ 策略选择与防卡手机制 → ④ 核心爆发/大招/联机协同爽点），全程提供随时可点的 **「老玩家跳过引导」** 按钮，完成后持久化至存档/云存档永不重复打扰，并支持在设置页随时重温。
4. **PVE 策略必须「像真人博弈、不像呆板机器」**：
   - **本地快脑（高频实时决策，采用 Utility AI + 轻状态机，杜绝一眼看穿的死板脚本）**：具备目标/局势注意力惯性、空间走位与阵型意识、拟人反应延迟与适度操作误差、多种鲜明 AI 性格倾向，以及可被玩家预判反制的破绽博弈窗口，杜绝 0ms 读指令外挂感或木头人感。
   - **异步慢脑（只管宏观战略，永远用当前最好的免费大模型，每次出更强新免费模型就换）**：
     - 慢脑采用非阻塞异步协程（类似 C++ `co_await`），**只下达未来 15~18 秒内有效的宏观战术方针与贴合局势的对手台词**（绝不碰帧级微操、绝不卡战斗 Tick）。
     - **自动追踪最新最强免费大模型 + 免重启热换**：内置多源免费大模型配置注册表（如 `config/free_llm_providers.json`，绝不写明文 Key），按延迟与智能度排位级联 **Groq / Cerebras / OpenRouter `:free` / 硅基流动 / 智谱 GLM-Flash / 本地 Ollama**：
       - 支持 `model: "auto"` 定时查询 `/v1/models`，按能力优先级自动选中最新最强的免费模型（并强制校验 `:free` 等免费后缀防止误用收费模型，自动剥离 `<think>` 思考块与 Markdown 围栏）；
       - 每次行业发布更强的新免费大模型时，系统可通过 `/v1/models` 自动升级，或仅修改注册表一行（支持文件 mtime 热重载 / 可选远端配置刷新）即可**零重启秒切到最新最强免费模型**；
       - 单免费源触发 HTTP 429 限流/超时自动冷却并无缝切换下一免费源。
     - **强制实现异步回包「过时 & 局势突变拦截器」**：协程返回瞬间以**实时局内快照**复核（超时 TTL 过期作废、关键目标或战局状态已在等待期间发生反转时当场拦截并按实时局势纠偏），杜绝「异步回来时战场早变天」的过期指令；未配 Key 或全源不可用时 0 延迟回退实时本地启发式军师。
5. **玩家可自定义 PVE 战术模板（可玩、可存、可分享开黑）**：
   - 玩家可在局外工坊自定义模板名称、拟人 AI 性格倾向、核心难度/节奏/规则滑块、免费大模型军师开关与趣味彩蛋开关，服务端强制安全上下界校验并防刷收益；保存后生成 **6 位分享码**，好友或主播观众一键按码建房开黑挑战。

### 七、上线交付硬门槛（实机与 WebGL 实编 / 真实渠道 SDK 适配 / 公网生产部署加固）
开发不止于“本地单测通过”，每个里程碑均须按以下四条上线标准收口（若本机缺特定渠道凭证或云主机，须把可一键切换的代码适配器、配置模板、构建脚本与核验清单全部实装到位并标明待填项）：
1. **实机体验 & 真机/WebGL 真实出包验收**：
   - 必须提供可执行的批处理构建脚本（按第四节 `theme_build_config.json` / `-DefaultTheme` 与 `-Orientation` 配置打入对应默认优先风格的主城核心资源进首包，并同步产出独立远端风格包、分城资源包与 `theme_catalog.json` / `city_pack_catalog.json`），实际产出可运行构建包（优先验证 `client/Builds/WebGL` 首包体积 ≤ 4 MiB、远端风格包拉取切换与「未下载城市拦弹窗提示下载 → 下载完正常进入 → 二次进入直入」全链路无 404/无白块）；
   - 所有新增玩法界面、横竖屏布局与锚点、风格热切换流程、分城按需下载门禁、新手引导流程、安全区/小游戏胶囊避让、键鼠/手柄/触控手感，必须在 Unity Editor 或真包实跑中逐项点测验收，严禁把未实际编译出包或未实点验收的新界面宣称为已交付。
2. **真实渠道 SDK 接入预留与服务端验单闭环**：
   - 内测期允许走本地沙箱闭环以便零依赖全栈联调，但必须通过环境变量开关（如 `GAME_AUTH_MODE=sandbox|prod`、`GAME_PAY_MODE=sandbox|prod`）与统一渠道适配接口，完整落地**真实渠道登录鉴权**（微信 `jscode2session` / 抖音 `code2Session` / Steam `ISteamUserAuth` / 苹果谷歌商店）、**真实支付下单与服务端异步回调验签（幂等防重放 + 补单 + 退款回滚）**、以及**真实激励视频广告服务端回调与永久免广告卡核验**，确保拿到渠道 AppID/Secret 填入环境变量即可直接提审上架。
3. **公网生产部署加固（从本地内测平滑过渡到公测上线）**：
   - 在保留本地文件存储与一键本地启服的同时，必须沉淀公网生产就绪的加固能力与部署配置：
     - **HTTPS / WSS 与反向代理**：提供带 TLS、WSS 长连接超时保活与安全头的 Nginx / Caddy 配置及 Docker Compose / systemd 生产编排模板；
     - **持久化与自动备份**：抽象存储层支持平滑切至生产数据库（PostgreSQL / MySQL / SQLite WAL），附带定时全量/增量自动备份与一键恢复脚本；
     - **基础防刷与安全限流**：在 HTTP 网关与 WebSocket 战斗服实装 IP + 账号令牌桶限流、单 IP 最大并发连接数上限、单消息包大小上限、登录/下单/领奖接口防重放与结构化审计日志。
4. **完整联调核验**：所有原版 100% 对齐项、独创差异化玩法、新手引导、配置驱动默认首包与远端风格/分城包按需拉取门禁、横竖屏独立 UI 与锚点、商业化 0 数值约束、拟人 AI 与免费大模型自动热换/防过时拦截、自定义模板、UI 接线、渠道适配开关与限流加固均须通过实际编译、自动化单测与全栈 E2E 联调，并给出实测证据。

### 八、缺失原画/预览图先重做 + 横屏/竖屏独立两套 UI（每 UI 独立定锚点）+ Unity 1:1 `SpriteAtlas V2` 图集 Icon 模式 + 全量 Skills 5 维度优化
1. **彻底保证「无图先重做定稿、横竖屏 UI 两套独立、每 UI 各自显式定锚点、接入 Unity 后与预览图 100% 完全一致」+ `SpriteAtlas V2` 图集 Icon 模式（强制执行）**：
   - **必看方案 & 必装 Skill**：参考 `https://github.com/luyuan-cpp/xuanming-ai-workspace`（重点读 `docs/rules/ui-commercial-generation-and-1to1-pipeline.md`），先核查并安装 **`xuanming-ui-1to1-fidelity`** 与 **`manage-sprite-atlas`** Skill（同步到 Codex / Claude Code / Antigravity / Copilot），严格按 V2 三阶段零差别流水线执行：
   - **原本没有原画或没有 UI 预览图的必须先重做预览图，再严格在那个基础上继续往下做**：
     - 盘点三套风格（`dao_q` / `coc_cartoon` / `native`）的每一屏界面（主界面、核心弹窗、局内 HUD、结算）、角色/单位与场景地图——**凡是原本就没有原画或没有 UI 预览图、或者原图平淡粗糙/和实机差太多的，必须先用本地已登录 Codex（`gpt-image-2.6-sunburst` + `max` 最高画质）重做并补齐整套高水准商业级原画与 UI 预览母图**；
     - 预览图与原画定稿后，**后续一切切图、部件拆分、图集打包、骨骼/贴图落地、Unity 界面组装与功能扩展，全部严格在该定稿预览图基础上继续往下做下去**，绝不允许绕开预览图拿代码硬拼凑合。
   - **横屏版本与竖屏版本 UI 严格分开独立制作（严禁横屏硬缩充当竖屏，反之亦然）**：
     - **横屏版 UI（Landscape）**：独立基准画布 `1920×1080`（标准横屏弹窗母图 `1680×944`，16 的倍数整数像素），适配 PC / Steam / 主机 / 横屏平板与横屏小游戏，导出独立 `ui/landscape/` 三件套与 `layout.landscape.json`；
     - **竖屏版 UI（Portrait）**：独立基准画布 `1080×1920`（标准竖屏弹窗母图 `960×1568` 或 `944×1680`，16 的倍数整数像素），针对单手操作、刘海屏、底部 HomeBar 与右上角小游戏胶囊单独排版，导出独立 `ui/portrait/` 三件套与 `layout.portrait.json`；
     - 两套布局分别对应独立 Prefab / 布局文件，**高频共用的小图标与九宫格按钮切片复用同一风格的 `SpriteAtlas V2` 图集**，做到「版式完全独立、图标零重复占包体」。
   - **每个 UI 面板与控件各自显式定义锚点（Per-UI Anchor Contract，禁止全屏一刀切）**：
     - 每个 UI 根节点、HUD 挂件与面板内部控件都必须在 `layout.<orientation>.json` 与 Unity Prefab 中**单独明确配置 `anchorMin`、`anchorMax`、`pivot` 与安全区归属**（例如：全屏遮罩 `Stretch-Full (0,0)-(1,1)`；顶部状态栏/标题条 `Top-Center` 或 `Top-Stretch` 并避让刘海与胶囊；角落功能栏/头像/小地图按 `Top-Left / Top-Right`；底部技能栏/摇杆/导航条按 `Bottom-Left / Bottom-Right / Bottom-Stretch` 并避让底部安全区；浮动弹窗主容器 `Middle-Center`，弹窗内部子元素按 `layout.json` 相对容器左上 `(0,1)` 整数落位），确保在不同宽屏（16:9 / 16:10 / 21:9）与全面屏（9:16 / 9:19.5 / 折叠屏）下都不偏位、不裁边、不重叠。
   - **根除 R1~R5 五大走样死因 + 强制 `SpriteAtlas V2` 图集 Icon 模式**：
     1. **阶段 A（商业母图定稿）**：横屏（如 `1680×944`）与竖屏（如 `960×1568`）分别按各自 `1920×1080` / `1080×1920` 1:1 像素取 16 的倍数原生整数分辨率，透明底四角 `alpha == 0`、零错别字、零过曝泛光；
     2. **阶段 B（同源三件套原位直切 + 规范化 Icon 切片）**：严禁另画通用空框！必须从同一张定稿 `master_approved.png` 原位掏空 `shell_empty.png`（严格泛洪+内缩 2px，静态外框/饰件与母图 `max_diff == 0`）、原位直切 `slices/*.png` 与标准尺寸 Icon 切片（清理 `alpha <= 3` 隐形脏点，小图标一律用 Lanczos3 离线预缩至 `1x/2x` 目标像素，严禁大原图运行时硬缩），并导出含显式锚点字段的单源整数坐标 `layout.json` 与真字体离线 `qa_composite.png` 预检；
     3. **阶段 C（Unity `SpriteAtlas V2` 图集 Icon 合批 + 1:1 整数还原与横竖屏双截屏硬验收）**：
        - **图集 Icon 模式（严禁零散散图裸加载）**：全部 UI 图标（技能/道具/货币/宠物/徽章/状态）、按钮、页签、九宫格切片按功能与主题风格统一打包为 **Unity `SpriteAtlas V2`**（如 `Atlas_UI_Common_<theme>.spriteatlasv2`、`Atlas_Icons_<theme>.spriteatlasv2`），运行时统一经 `SpriteAtlas.GetSprite(key)` 读取；图集强制配置 **`Padding >= 4px`、`Allow Rotation = Off`、`Tight Packing = Off`、关闭 Mipmap、sRGB 正确、平台按 ASTC/WebGL 规格压缩**（防止边缘渗色、九宫格错位与清晰度下降），超大底壳 `shell_empty.png` 与高频小图标图集合理分层不互相挤爆 2048 贴图；
        - **Unity 1:1 像素零差别装配**：横/竖屏各自独立 `CanvasScaler`（`1920×1080` 或 `1080×1920`，`scale = 1.000`），严格按每个 UI 自身定义的锚点与 `layout.json` 整数坐标落位，杜绝代码盲猜坐标、`new Color` 硬糊底板、`.font =` 覆写字体材质及图片字/动态字混排；
        - **实机硬验收**：横屏与竖屏每个界面及局内画面（对照 `.dream-loop/target.png` 三层明度/饱和度分离）必须分别输出 **Unity 1:1 实机/离屏截屏与对应预览图并排对照**，确认静态区还原度、多比例锚点贴合、无模糊/渗色/错位/遮挡与 DrawCall 合批达标，哪里不一致就重修到完全一致才算过关。
2. **全量安装 `gamedev-agent-skills-list` 并做 5 维度对照优化**：
   - 对照 `https://github.com/luyuan-cpp/gamedev-agent-skills-list` 核查并安装全部 38 仓游戏开发 Skills 与 `gamedev-skills-hub`（已装齐则跳过重复克隆，换新电脑自动补装），按 **5 大维度**逐项体检当前项目并直接落地高价值优化（不做无意义堆砌，每项须交实测证据）：
     - **① 代码、联机、性能与安全**：GC 热路径、对象池、`SpriteAtlas V2` 合批、WebGL/IL2CPP 裁剪、防刷限流、断线重连与 Soak 压测。
     - **② 策划与数值平衡**：结合对应品类 Skill 跑 **Python 蒙特卡洛 5,000–10,000 局仿真**抓出退化策略与体验断点并落盘 `docs/`。
     - **③ UI / UX 与字体排版**：配合 `xuanming-ui-1to1-fidelity` + `manage-sprite-atlas` + `game-ui-workflow` / `optimize-text-mesh-pro`，确保横竖屏双端锚点、事件驱动 HUD、手柄/键鼠焦点导航与 WebGL 字体不缺字。
     - **④ 角色、骨骼动画与特效**：2D/2.5D 优先 2D 骨骼动画（`spine-animation-ai` / `unity-animation`），3D 优先本地 Tripo 与材质贴图复用，补齐核心动作 **4 段节奏**（前摇 → 挤压拉伸爆发 → 30–60ms 命中顿帧 → 收招缓冲）与**受击/反馈三连击**（闪白/反馈 Shader + 物理反馈 + 命中粒子 + 弹跳跳字）。
     - **⑤ 场景、手感、相机与音频**：三层明暗/饱和度分离、帧率无关指数平滑相机、`trauma^2` 震屏、3–5% 随机音高与 `AudioMixer` 分贝总线/Ducking。

### 九、模型分工与美术生产规范（本地已登录 Codex 2D 生图 + 本地 Tripo 3D 模型 + 2D 骨骼动画，原 OpenAI API Key 已删除）
1. **代码与工程（Codex 负责）**：架构设计、通信协议、服务端/客户端代码、资源导入与 `SpriteAtlas V2` UI / 横竖屏锚点 / 风格分包热切 / 分城按需下载门禁 / 骨骼动画 / 3D 贴图接线、编译与自动化测试全部由 Codex 完成，禁止调用 Gemini。
2. **2D UI / 角色 / 地图作图（统一调用本机已登录 Codex 账号，锁定 `gpt-image-2.6-sunburst` + `max` 最高画质）**：
   - 原先的 OpenAI API Key 已删除，**不再依赖明文或外部 OpenAI API Key**；所有 2D 生图、三套风格原画与横/竖屏预览母图、角色分层部件与贴图统一通过本机已登录的 **Codex CLI（`codex exec --enable image_generation`，锁定 `gpt-image-2.6-sunburst` + `max` 最高规格）**执行（可通过本机统一脚本 `%LOCALAPPDATA%\DaoGameImageApi\Invoke-ImageApi.ps1 -ForceCodexFallback` 或随仓 `./tools/Invoke-ImageApi.ps1 -ForceCodexFallback` / 主控工作区 `scripts/Invoke-ImageApi.ps1 -ForceCodexFallback` 调用，支持 Windows / macOS / Linux，换新电脑只需执行一次 `codex login` 即可无缝继续生图）。
   - 保持明亮柔和日景、禁止光污染、不遮挡文字与操作区，独立弹窗/组件与角色透明图传 `-Background transparent` 并校验 PNG 透明通道与四角 `alpha == 0`；**严禁降档画质或用其他低档生图冒充**。
   - **每次作图后必须诚实汇报四项来源信息**：① 实际生成通道（`本地已登录 Codex 账号 · local_codex_cli`）；② 实际调用模型与画质规格；③ 实际传入参考图路径（如有）；④ 成图与 `.generation.json` 回执路径。
3. **3D 模型与 2D/2.5D 角色动画专项分工**：
   - **3D 模型**：需要生成或补齐 3D 资产时，优先检测并调用本机已安装的 **Tripo**（如有）制作并导出标准网格/贴图；已有 3D 模型能直接通过替换贴图/材质实现风格切换的直接换贴图，不支持或不适合换贴图的保持原模型不强行硬换；
   - **2D / 2.5D 角色**：优先用 **2D 骨骼动画（Spine 2D / Unity 2D Animation）**绑定分部件角色，实现一套骨骼复用多风格皮肤与流畅动作。
4. **最终降级兜底（仅当本机 `codex` 未安装/未登录或调用失败时）**：
   - 立即停止生图并通知改用手动 Codex 窗口；**手动作图窗口只作图和切图**，工程窗口继续负责协议、代码、编译与测试；除本地留档 `.md` 外，必须在回复中直接贴出完整可复制的纯功能正文（只写场景/区域/横竖屏朝向/交互态/文件名/尺寸/透明留白，绝不替 Codex 定画风或夹带 Unity/脚本/协议术语，只要求其参照本项目对应风格的已确认规范与标准原图去制作）。

### 十、规范落盘各自项目 `.md` + 每完成一个功能立即提交并推送（换电脑无缝接续）
1. **必须同步落盘本项目 `.md`**：将本套完整开发规范（含原版/参考仓 100% 玩法对齐、「凭什么玩我们」独创特色卖点、无原画/预览图先重做定稿再沿基准推进、横屏/竖屏两套独立 UI 与每 UI 独立锚点契约、配置驱动默认首包风格与远端按需拉取热切换、只下载主城首包+未开启城市按需分包下载门禁、2D 骨骼/3D 贴图及本地 Tripo 策略、Unity 1:1 `SpriteAtlas V2` 图集 Icon 模式、零说教新手引导、免费大模型热换、本地已登录 Codex 生图与上线四项硬门槛）写入本项目自身的 `AGENTS.md`、`README.md` 与 `HANDOFF_PROGRESS.md` 并随仓维护，确保新开窗口或换新电脑都能直接按同一套高标准接续。
2. 每完成一个独立功能、修复、图片/UI/模型产出或文档更新并验证通过后，立即执行正常的 `git add`、`git commit` 与 `git push`，不要积压在本地。
3. 先提交并推送发生变动的子模块（确认 **Git LFS 实图对象** 100% 推上远端、`git lfs status` 无残留），再更新并推送主控仓 submodule 指针；禁止 `force push` / 破坏性 `reset --hard`；严禁提交任何明文 Key，核验远端 `origin/main` SHA 回执后再汇报。
4. 仓内代码、脚本、配置与文档一律使用**仓库相对路径**，并随仓维护环境依赖、一键启动/联调说明、进度文档与 `.generation.json` 回执，保证换一台新电脑 `git clone --recurse-submodules` 并执行一次 `codex login` 后即可无缝接续开发。
<!-- linghu-spec:end -->
