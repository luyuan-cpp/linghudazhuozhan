# 《灵葫大作战》全栈交付与换电脑无缝接续清单 (`HANDOFF_PROGRESS.md`)

> 更新时间：2026-12-08 · 所有仓库统一归属美术对应账号 **`luyuan-cpp`**。

## 1. 仓库矩阵与远端核验 Commit SHA

| 角色 | 仓库地址 | 可见性 | 分支 | 当前核验 Commit SHA |
|---|---|---|---|---|
| 主控仓 | `https://github.com/luyuan-cpp/linghudazhuozhan` | Public | `main` | 随本次主控仓提交更新 |
| 美术子模块 (`art/`) | `https://github.com/luyuan-cpp/linghudazhuozhan-art` | **Private (LFS)** | `main` | `280e3af75540ed78bfbb983ec83529f06499750b` |
| Unity 客户端 (`client/`) | `https://github.com/luyuan-cpp/linghudazhuozhan-client` | Public | `main` | `d3e3ef333f27223a7dfa91921424aa342a6df45c` |
| 平台服 (`server-platform/`) | `https://github.com/luyuan-cpp/linghudazhuozhan-server-platform` | Public | `main` | `4093a56a9223f3830aa19afa046e6957a84182fa` |
| 独立战斗服 (`server-battle/`) | `https://github.com/luyuan-cpp/linghudazhuozhan-server-battle` | Public | `main` | `c76557dce8f08827aed660674bcf35d21fddcc69` |

- **美术源私库基线**：`luyuan-cpp/qqtang-daoist-art-backup` 提交 `d48dead250316a4634682859f579f304601e0596`（全量 377 张地图 721 条路径成品齐备，末批补齐 8 条原生图形路径 / 49 帧位，原仓 113/113 测试通过）。
- **平台服上游基线**：`luyuan-cpp/xuanming-server-mmo` `main` 提交 `921f7e89ce37e5382bf6974b1b87fd76a054f088`（零修改任何上游原有文件）。

## 2. 已完成并实机验证的功能项

- [x] **Git LFS 瘦身与无损/高清核验（`art/`）**：`tools/slim_art_from_backup.py` 提取 849 个正式运行时文件（含 670 项独立版运行时资源、春节 v6 英雄 UI 与 `.generation.json` 来源回执、糖泡皮肤 `1189`/`1445`、多帧火焰/玉罩/云爆/救援特效、21 首原生音频、17 项精确九宫格配置及 `d48dead2` 末批 8 条路径全部 49 帧）；较原始 7,168.14 MiB 交付目录瘦身 **98.85%** 至 **82.27 MiB**（698 个唯一二进制对象 100% 推入 Git LFS 远端）。
- [x] **小游戏 `< 4 MiB` 首包与远端 CDN 分包**：`tools/sync_art_to_unity.py` 同步 849 项运行美术到 gitignored 的 `client/Assets/Art/`；`tools/build_cdn_bundles.py` 生成 **2.719 MiB**（`2,851,080 B < 4 MiB` 硬红线）首包 `core-boot.zip` 与 5 个远端分包清单 `client/Assets/StreamingAssets/cdn_manifest.json`。
- [x] **零侵入隔离局外平台服（`server-platform/go/lh_lobby/`）**：零第三方依赖、零修改上游文件；`fairplay.Catalog.Validate()` 启动红线硬校验、全局 CORS 预检放行、Unity `JsonUtility` 扁平数组协议、多端登录、409 冲突保护云存档、0 数值直购与缺件 85 折礼盒/好友赠礼/`receipt_id` 幂等、强制插屏 403 拦截与永久免广告卡自动跳过激励视频、永不过期游历通行证、4 周滚存回归蓄水池、1–4 人房间共享春节视觉共鸣与房主共享 DLC、HMAC-SHA256 战斗建房/重连票据与 `room_id` 幂等结算、`LH_STATE_FILE` fsync+rename 原子持久化及 `LH_ENV=production` 强密钥护栏；`go test -v ./...` 全绿。
- [x] **独立 Go 多人实时战斗服（`server-battle/`）**：零第三方依赖、内置 RFC 6455 WebSocket + CORS、20Hz 15×13 格权威模拟（拐角平滑、连环引爆、被困 4 秒队友救援与铜针自救、踢泡、推箱、抢包山、合作探险 3 波露玉水团+盘龙铜灯兽首领）、4 种全员对称联机词缀、4 组 `d48dead2` 交互触发机关与露玉水团副层标记、1 人房自动 AI 演武、HMAC 票据断线重连与 3 次退避重试签名结算回调；`go test -v ./...` 全绿。
- [x] **Unity 7000.0.0a22 跨平台客户端批处理编译与自检全通**：3 大运行时底座 + `IPlatformService` + 主机手柄焦点预留 + UGUI `EventSystem` + 安全区 + `LinghuSocketBridge.jslib` WSS 桥接 + 8 个交互按钮接线；真实 `Unity.exe -batchmode -nographics -quit` 退出码 **0**，`client/IntegrationReports/unity_batch_verification.json` 核验：`ok: true`、684 Sprites + 21 AudioClips 绑定、17/17 九宫格边框非零、49/49 `d48dead2` 帧绑定、4/4 经典主角、2/2 糖泡皮肤、4/4 平台适配器、P2W/抽卡/强制插屏拦截、`JsonUtility` 往返、`EventSystem` 存在与 `< 4 MiB` 首包全部通过。
- [x] **生产模式跨仓真实全栈 E2E 全通**：`python ./tools/e2e_fullstack_test.py` 在 `LH_ENV=production` 下启动真实编译双服，全部 8 个阶段断言 `E2E_ALL_PASSED`（含弱密钥拒启、CORS 204、未鉴权 401、0-P2W 红线、多端登录与 409 冲突、良心商业化全闭环、1 人秒开 AI 真实 WebSocket 糖泡皮肤 `1189`、2 人合作探险共鸣/DLC/`d48dead2` 机关与露玉水团/断线重连、自动签名结算与重复幂等及重启原子持久化）。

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
