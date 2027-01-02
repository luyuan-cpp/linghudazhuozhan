# 《灵葫大作战》全栈交付与换电脑无缝接续清单 (`HANDOFF_PROGRESS.md`)

> 先看 [本轮实测与未通过项](docs/DELIVERY_STATUS.md) 和 [七个状态的像素评分卡](docs/VISUAL_SCORECARD.md)。下表为 2027-01-02 核验版本。第 2 节是 2026-12-10 的历史记录，旧结论不用于本轮签收。

> [自己出题，好友破阵](docs/PUZZLE_EDITOR.md) · 战术工坊 → 我的残局。按格摆箱、摆墙，自己试玩通关自动发布。用六位码邀请好友挑战同一版棋盘。[双端实测](docs/reports/puzzle_editor.json)

> [战术工坊与限泡残局](docs/TACTIC_WORKSHOP.md) 支持六位挑战码同图单挑、双人对战双 AI、限泡破箱。可选三种对手、三档难度、60/90/120 秒和四种规则。见[联机实测](docs/reports/workshop.json)和[5,400 局自动对战](docs/PRACTICE_BALANCE.md)。

> [四人组队与双人回归](docs/FRIEND_ROOMS.md) 覆盖六位码和链接、换搭档、断线恢复、飞针、合体与原班再战。参见[三种四人组合连打实测](docs/reports/squad_rematch.json) 和 [5,000 局仿真](docs/SQUAD_BALANCE.md)。

> [主城冷启动](docs/reports/webgl_cold_c61e0c9.json) 实测 4,183,829 B。[完整大厅](docs/reports/webgl_full_c61e0c9.json) 单独发行目录 19,667,810 B。微信与抖音[小游戏预览主包](docs/reports/mini_c61e0c9.json) 各 2,739,116 B，未做渠道编译。现有四张横屏稿，竖屏与另外两套主题尚未定稿。平台服基于上游快照独立建仓，按基线差异选取修复，不直接合并无共同祖先的分支。

## 1. 仓库矩阵与远端核验 Commit SHA

| 角色 | 仓库地址 | 可见性 | 分支 | 当前核验 Commit SHA |
|---|---|---|---|---|
| 主控仓 | `https://github.com/luyuan-cpp/linghudazhuozhan` | Public | `main` | 随本次主控仓提交更新 |
| 美术子模块 (`art/`) | `https://github.com/luyuan-cpp/linghudazhuozhan-art` | **Private (LFS)** | `main` | `e115459ce6060928ff21856f594eabe3ab1e3454` |
| Unity 客户端 (`client/`) | `https://github.com/luyuan-cpp/linghudazhuozhan-client` | Public | `main` | `c61e0c993ca226d08f2b2ebc0ff3ffcec1992d3b` |
| 平台服 (`server-platform/`) | `https://github.com/luyuan-cpp/linghudazhuozhan-server-platform` | Public | `main` | `9340214b0397dbb2981e9f3e7d58fd93499a6d95` |
| 独立战斗服 (`server-battle/`) | `https://github.com/luyuan-cpp/linghudazhuozhan-server-battle` | Public | `main` | `2af77f31d1a0cc1eb2b8d87ed2a91d3f54b50f99` |

- **美术源私库基线**：`luyuan-cpp/qqtang-daoist-art-backup` 提交 `d48dead250316a4634682859f579f304601e0596`（全量 377 张地图 721 条路径成品齐备，末批补齐 8 条原生图形路径 / 49 帧位，原仓 113/113 测试通过）。
- **平台服上游基线**：`luyuan-cpp/xuanming-server-mmo` `main` 提交 `921f7e89ce37e5382bf6974b1b87fd76a054f088`（零修改任何上游原有文件）。

## 2. 历史记录（仅为旧版本记录，需按本轮门槛重新验证）

- [x] **Git LFS 瘦身与无损/高清核验（`art/`）**：`tools/slim_art_from_backup.py` 提取 849 个正式运行时文件（含 670 项独立版运行时资源、春节 v6 英雄 UI 与 `.generation.json` 来源回执、糖泡皮肤 `1189`/`1445`、多帧火焰/玉罩/云爆/救援特效、21 首原生音频、17 项精确九宫格配置及 `d48dead2` 末批 8 条路径全部 49 帧）；较原始 7,168.14 MiB 交付目录瘦身 **98.85%** 至 **82.27 MiB**（698 个唯一二进制对象 100% 推入 Git LFS 远端）。
- [x] **小游戏 `< 4 MiB` 首包与远端 CDN 分包**：`tools/sync_art_to_unity.py` 同步 849 项运行美术到 gitignored 的 `client/Assets/Art/`；`tools/build_cdn_bundles.py` 生成 **2.719 MiB**（`2,851,080 B < 4 MiB` 硬红线）首包 `core-boot.zip` 与 5 个远端分包清单 `client/Assets/StreamingAssets/cdn_manifest.json`。
- [x] **零侵入隔离局外平台服（`server-platform/go/lh_lobby/`）**：零第三方依赖、零修改上游文件；`fairplay.Catalog.Validate()` 启动红线硬校验、全局 CORS 预检放行、Unity `JsonUtility` 扁平数组协议、多端登录、409 冲突保护云存档、0 数值直购与缺件 85 折礼盒/好友赠礼/`receipt_id` 幂等、强制插屏 403 拦截与永久免广告卡自动跳过激励视频、永不过期游历通行证、4 周滚存回归蓄水池、1–4 人房间共享春节视觉共鸣与房主共享 DLC、HMAC-SHA256 战斗建房/重连票据与 `room_id` 幂等结算、`LH_STATE_FILE` fsync+rename 原子持久化及 `LH_ENV=production` 强密钥护栏；`go test -v ./...` 全绿。
- [x] **独立 Go 多人实时战斗服（`server-battle/`）**：零第三方依赖、内置 RFC 6455 WebSocket + CORS、20Hz 15×13 格权威模拟（拐角平滑、连环引爆、被困 4 秒队友救援与铜针自救、踢泡、推箱、抢包山、合作探险 3 波露玉水团+盘龙铜灯兽首领）、4 种全员对称联机词缀、4 组 `d48dead2` 交互触发机关与露玉水团副层标记、1 人房自动 AI 演武、HMAC 票据断线重连与 3 次退避重试签名结算回调；`go test -v ./...` 全绿。
- [x] **良心增收与差异化玩法全栈闭环（`server-platform/go/lh_lobby` + `server-battle` + `client`）**：
  - 永不绝版「双卷书架制」游历手记（`pass_spring_vol1` + `pass_lantern_vol2`，`/api/v1/pass/select` 0 消耗切卷、满点自动顺延）；
  - 1 小时免费试穿（`/api/v1/wardrobe/trial`，绝不写入永久拥有集合）+ 0 数值双阶段陪伴灵伴（`companion_jade_panda` / `companion_cloud_alpaca`，陪打满 3 局自然幼体→成年）+ 0 数值局内道具变身座驾（`mount_golden_pumpkin_cart` / `mount_jade_spring_basin`）+ 局部染色卡 + 一键穿搭码 `LH1:...` 与缺件 85 折抄作业补齐（`/api/v1/wardrobe/outfit_code` & `/api/v1/wardrobe/copy_outfit`）；
  - 明码四选一自选匣（`choice_spring_treasure_box`）+ 6 元「请作者喝杯热茶」纯纪念徽章 + 派对房主轻享卡（30/90 天，180 天叠加上限，解锁全员对称双词缀自定义房与周 3 次随心试穿）+ 搭子/金兰契约（`pact_sworn_bond`，1 人买双人用，局内互救触发 `bond_rescue` 特效）+ 全房同乐庆功烟花（周上限 300 铜钱防刷、单局上限 5 发）+ 2 元朱金公开战帖（开局成功才实扣，流局零损）+ 探险三章（第 1 章免费、第 2/3 章房主买全房 1–4 人免票同玩）+ PVE 单局唯一 1 次自愿复活（PVP 双端 403/引擎硬拦截）+ 竞技清晰模式（`competitive_clarity_mode`）。
  - **6 季自动轮换徽章回溯 + 周末杯 0 押注助威/冠军橱窗抄穿搭 + 15×13 自证残局工坊（双端+客户端全闭环）**：平台服 `/api/v1/season/{state,retro_target}`、`/api/v1/cup/{state,predict,showcase_register}`、`/api/v1/workshop/{list,save,play,like}`，独立战斗服 `workshop_puzzle` 模式与权威 `walls` / `bubbles_remaining` 快照，以及客户端 `LinghuBattleArenaView` 动态工坊墙体/0-P2W 染色座驾灵伴展示（纯净模式自动隐藏）与大厅三键直达。
- [x] **Unity 7000.0.0a22 跨平台客户端批处理编译与自检全通**：3 大运行时底座 + `IPlatformService` + 主机手柄焦点预留 + UGUI `EventSystem` + 安全区 + `LinghuSocketBridge.jslib` WSS 桥接 + 触控 D-Pad/动作群 + 大厅全功能九宫格按钮全接线；真实 `Unity.exe -batchmode -nographics -quit` 退出码 **0**，`client/IntegrationReports/unity_batch_verification.json` 核验：`ok: true`、684 Sprites + 21 AudioClips 绑定、17/17 九宫格边框非零、49/49 `d48dead2` 帧绑定、**22/22 商城目录 `AssetKey` 100% 实图核验通过（覆盖全部 27 件商品）**、4/4 经典主角、2/2 糖泡皮肤、4/4 平台适配器、P2W/抽卡/强制插屏/周末杯对赌拦截/赛季永不绝版校验全部通过、含 `walls`/`puzzle_id`/`SeasonState`/`WorkshopList` 在内的 `JsonUtility` DTO 往返、`EventSystem` 存在与 `< 4 MiB` 首包全部通过。
- [x] **拟人 PVE 双脑策略、全链路三档难度、离线拟人沙盒与 5 维度全栈优化（`server-battle/` + `server-platform/` + `client/` + `docs/PVE_AI_AND_FREE_LLM.md` + `docs/FIVE_DIMENSION_AUDIT_REPORT.md`）**：
  - **快脑（20Hz 本地零延迟保底，0-P2W）**：时空危险场（墙壁/木箱遮挡 + 踢泡轨迹 + 分难度 `casual`/`normal`/`master` 链爆预判深度）+ BFS 放泡逃生预检与安全车道撤退（零自杀）+ `~200ms` 延迟感知 + 4 套人格模板（`rusher`/`farmer`/`trickster`/`partner`）+ 离线习惯教练（`ai_coach.go`）+ 踢泡防误炸队友与抢包山护送 + 延迟扎针与队友靠近省针等救 + 单人合作探险自动配搭子 AI + 触发式 `emote`/`ai_callout`；
  - **全链路难度透传与离线拟人沙盒**：平台服 `lh_lobby` `/api/v1/rooms/create` → `/api/v1/rooms/start` → `server-battle` → WebSocket 快照与 `LinghuGameApp` 全链路打通 `bot_difficulty`；Unity `LinghuLocalSandbox.cs` 彻底升级为同构拟人快脑（含离线合作探险搭子 AI、追击避火水团与读招预警/狂暴首领）；
  - **合作探险 PVE 与 5 维度工程加固**：双边拐角绕柱滑动、180° 严格对称地图与加权掉落（铜针上限 3）、同 Tick 火焰去重、非阻塞 WS 发送泵、60Hz 插值竞技场视图、分层音频与触控/焦点导航、URP + `SpriteAtlasV2` 合批、`workshop_puzzle` 与社区赛季接口；
  - **慢脑（可选免费大模型异步战术导演）**：纯 Go 标准库 OpenAI Chat Completions 兼容适配器（`LH_AI_LLM_*` 一键接本地 Ollama/云端免费模型），独立 goroutine 非阻塞运行 + 3 次失败 30s 熔断兜底；`server-battle` 全量单测、`lh_lobby` 全量单测、`tools/test_free_llm_director.py` 3/3、生产全栈 E2E 10/10 及 Unity 7000.0.0a22 `VerifyOnly` + `StandaloneWindows64` 实包构建全部绿灯通过。
- [x] **生产模式跨仓真实全栈 E2E 全通（10/10 阶段）**：`python ./tools/e2e_fullstack_test.py` 在 `LH_ENV=production` 下启动真实编译双服，全部 10 个阶段断言 `E2E_ALL_PASSED`（含弱密钥拒启、CORS 204、未鉴权 401、0-P2W 红线、多端登录与 409 冲突、良心商业化全闭环、1 人秒开拟人 AI 真实 WebSocket 糖泡皮肤 `1189`、2 人合作探险共鸣/DLC/`d48dead2` 机关与露玉水团/断线重连、自动签名结算与重启原子持久化、第 9 阶段书架切卷/1 小时试穿/四选一自选匣/85 折穿搭抄作业/搭子契约/全房烟花/双词缀朱金公开赛与 0-P2W WebSocket 实测，以及第 10 阶段 6 季轮换回溯、周末杯 0 押注助威/冠军橱窗登记、与 15×13 残局工坊自证通关经 HMAC 结算自动发布及挑战者通关点赞全链路）。

## 3. 换电脑一键接续步骤

```powershell
# 1) 克隆主控仓、4 个子模块与 Git LFS 实图
git clone --recurse-submodules https://github.com/luyuan-cpp/linghudazhuozhan.git
cd linghudazhuozhan

# 2) 为 server-platform 挂接上游 xuanming-server-mmo 同步远端
pwsh ./tools/setup_remotes.ps1

# 3) 同步运行美术，生成素材 ZIP 与 CDN 分包清单。实际 WebGL 体积单独验证。
python ./tools/sync_art_to_unity.py
python ./tools/build_cdn_bundles.py

python ./tools/build_theme_packs.py
python ./tools/verify_theme_delivery.py

# 4) 验证生产拒启条件，再用沙箱账号运行双服联调（Go 1.24+、Python 3.11+）
python ./tools/e2e_fullstack_test.py

# 5) Unity 7000.0.0b2 + WebGL 模块，另需 Node.js 22+ 和 npm。
python -m pip install fonttools==4.69.1 Brotli==1.2.1
pwsh -NoProfile -File tools/build_client.ps1 -Target WebGL
python tools/verify_webgl.py
python tools/verify_full.py
python tools/build_minigames.py
node tools/test_city_cache.cjs
# 双服就绪后在另一个终端执行 node tools/test_mini_runtime.cjs --live
pwsh -NoProfile -File tools/dev_stack.ps1 -WebPort 28749

# 6) 渠道与密钥按 deploy/README.md 由环境注入后再检查生产模板
docker compose -f deploy/docker-compose.yml config --quiet
```

## 4. 后续接续待办

- dao_q 横屏 WebGL 主城首包已达标，沙海、小猪村、探险秘境可按需下载。继续核验真机渠道包、非回环登录、竖屏、其余风格与授权玩法版本。见 [分项实测](docs/DELIVERY_STATUS.md)。

- **真机与多渠道 SDK 签收**：在 PC（Steam/WeGame）、原生移动/鸿蒙与微信/抖音小游戏真机环境核验实际渲染、触控/手柄手感及正式渠道登录/支付回调。
- 美术只允许本机登录 Codex。见 [母图交接与玩法核对](docs/BASELINE.md)。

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
