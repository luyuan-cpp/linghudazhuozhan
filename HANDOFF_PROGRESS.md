# 《灵葫大作战》全栈交付与换电脑无缝接续清单 (`HANDOFF_PROGRESS.md`)

> 更新时间：2026-12-10 · 所有仓库统一归属美术对应账号 **`luyuan-cpp`**。

## 1. 仓库矩阵与远端核验 Commit SHA

| 角色 | 仓库地址 | 可见性 | 分支 | 当前核验 Commit SHA |
|---|---|---|---|---|
| 主控仓 | `https://github.com/luyuan-cpp/linghudazhuozhan` | Public | `main` | 随本次主控仓提交更新 |
| 美术子模块 (`art/`) | `https://github.com/luyuan-cpp/linghudazhuozhan-art` | **Private (LFS)** | `main` | `280e3af75540ed78bfbb983ec83529f06499750b` |
| Unity 客户端 (`client/`) | `https://github.com/luyuan-cpp/linghudazhuozhan-client` | Public | `main` | `784370b36724d1ed5fca1ed8699e94861135c7e9` |
| 平台服 (`server-platform/`) | `https://github.com/luyuan-cpp/linghudazhuozhan-server-platform` | Public | `main` | `79363cd3e556fbed9f9eb2d4fc36879d85e8c0ed` |
| 独立战斗服 (`server-battle/`) | `https://github.com/luyuan-cpp/linghudazhuozhan-server-battle` | Public | `main` | `f32b394b0bb4b79accc0b4cdbec39ff44847f414` |

- **美术源私库基线**：`luyuan-cpp/qqtang-daoist-art-backup` 提交 `d48dead250316a4634682859f579f304601e0596`（全量 377 张地图 721 条路径成品齐备，末批补齐 8 条原生图形路径 / 49 帧位，原仓 113/113 测试通过）。
- **平台服上游基线**：`luyuan-cpp/xuanming-server-mmo` `main` 提交 `921f7e89ce37e5382bf6974b1b87fd76a054f088`（零修改任何上游原有文件）。

## 2. 已完成并实机验证的功能项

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

# 3) 同步运行美术并生成 < 4 MiB 小游戏首包与 CDN 分包清单
python ./tools/sync_art_to_unity.py
python ./tools/build_cdn_bundles.py

# 4) 运行全栈生产模式 E2E（需 Go 1.24+、Python 3.11+）
python ./tools/e2e_fullstack_test.py

# 5) 本地一键拉起联调双服（:19500 战斗服 + :19480 平台服），再用 Unity 7000.0.0a22 打开 client/
pwsh ./tools/dev_stack.ps1

# 6) 生产 Linux 一键 Docker 启动
LH_SHARED_SECRET="<32位以上随机密钥>" LH_PUBLIC_WS_URL="wss://your-domain" docker compose -f deploy/docker-compose.yml up -d --build
```

## 4. 后续接续待办

- **真机与多渠道 SDK 签收**：在 PC（Steam/WeGame）、原生移动/鸿蒙与微信/抖音小游戏真机环境核验实际渲染、触控/手柄手感及正式渠道登录/支付回调。
- **后续新增 UI/美术作图规范**：优先调用本机多 Key 轮换脚本 `%LOCALAPPDATA%\DaoGameImageApi\Invoke-ImageApi.ps1`（锁定 `gpt-image-2.6-sunburst` + `max` 最高画质，实际传入道家 Q 版参照原图并融入春节招财元素，汇报四项来源与 `.generation.json` 回执；全部 Key 不可用时交由 Codex 纯作图切图）。
