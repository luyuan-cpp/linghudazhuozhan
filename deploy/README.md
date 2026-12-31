# 联调部署与恢复

本地联调用 `tools/dev_stack.ps1`，禁止开放到公网。Compose 按生产模式启动，至少配置一组渠道凭据，沙箱账号和已验证账号必须使用不同存档卷。没有凭据时大厅拒绝启动。真实购买、付费解锁、穿搭补齐和广告发奖尚未接通验签，生产返回 503。日志、存档和备份不能提交 Git。

### WebGL 文件挂载

| 站点路径 | 发布来源 | 加载时机 |
|---|---|---|
| `/` | `client/Builds/WebGL/` | 主城和可玩对战。仅此目录计入首包 |
| `/full/` | `client/Builds/WebGLFull/` | 确认进入完整大厅后单独拉取 |
| `/cdn/themes/` | `cdn-dist/themes/` 的版本目录与清单 | 按选用的城市和功能请求相应 ZIP |

在服务器分别挂载三处，构建输出保持分离。在 `-Target WebGL` 或 `-Target WebGLFull` 构建后运行 `python tools/verify_full.py`。先发布城市以及 `web_features.json` 指向的七个功能 ZIP（摘要目录下的 `pack_dao_q_feature_*.zip`）。客户端内置功能清单，无需公开构建用的 `web_features.json`。保留旧版摘要目录，再更新两个页面。默认从站点根路径访问，子路径部署需要相应路由。独立 CDN 按 `-CityCdnBase` 指定 HTTPS 根目录，开放目标站点 GET 和预检，禁止重定向。静态服务器需保留 `.br` 的 `Content-Encoding: br` 及 WASM 的 `application/wasm`。

除回环调试外使用 HTTPS。轻量版需 Web Crypto、WebP 和 `DecompressionStream("deflate-raw")`。同源两版通过 CacheStorage 复用城市包，禁用存储或清除站点数据会影响复用。沙箱联机只在回环开启。完整 Unity 大厅保留登录桥，微信和抖音另有原生小游戏工程。真实渠道需单独验收。

### 微信和抖音小游戏

1. 准备 Python 3.11+、fonttools、Node.js 22+、npm 和美术 LFS 文件，运行 `python tools/build_minigames.py`。生成 `client/Builds/WeChatPreview/` 和 `client/Builds/DouyinPreview/`，复用轻量主城 Canvas 画面，用渠道触摸、音频、请求、Socket 和分包接口连接双服。小游戏开局需要网络，未包含 Unity 离线模拟和完整 UGUI 大厅。
2. 在另一个终端运行 `pwsh -NoProfile -File tools/dev_stack.ps1` 后执行 `node tools/test_mini_runtime.cjs --live`。测试替身提供 wx、tt 回调，预览工程使用本机沙箱 HTTP 和 WebSocket，断言启动与登录不拉战场、选城可取消、进局下发快照并发送放泡指令。预览地址为电脑回环地址，不能用于手机或生产。
3. [预览工程计量](../docs/reports/mini_9d4e20c.json) 包含源码、配置和素材。微信与抖音各自的主包均为 2,705,660 B，对战包 2,408,111 B，沙海 65,716 B，小猪村 64,239 B，探险秘境 2,718,364 B。主包和各分包分别限制 4 MiB。小游戏按 `loadSubpackage` 成功回调读取图片，平台管理分包缓存。参考[微信小游戏接口定义](https://github.com/wechat-miniprogram/minigame-api-typings)和[抖音分包说明](https://developer.open-douyin.com/docs/resource/zh-CN/mini-game/develop/guide/basic-function/subpackages/basic)。
4. 正式构建仅向客户端构建环境提供对应的 `WX_APP_ID` 或 `TT_APP_ID`、同源 HTTPS 的 `LH_CLIENT_API_ORIGIN`。按需执行 `python tools/build_minigames.py --channel wechat --release` 或 `python tools/build_minigames.py --channel douyin --release`，分别生成 WeChatRelease 或 DouyinRelease。服务端 `LH_PUBLIC_WS_URL` 应使用同域名的 WSS 路径 `/ws`。在对应渠道配置请求与 Socket 合法域名，导入各自开发者工具，核对平台编译后体积、分包、真机登录、拒绝登录和重连。本轮缺少真实渠道配置，未上传或验收正式包。

### 渠道配置与核验

- `LH_ENV=production` 强制 `GAME_AUTH_MODE`、`GAME_PAY_MODE`、`GAME_AD_MODE` 均为 `prod`。本地三者默认为 `sandbox`。设置真实身份模式时另外两个也须设为 prod。拒绝未知值。
- 部署端注入 `WX_APP_ID` 与 `WX_APP_SECRET`、`TT_APP_ID` 与 `TT_APP_SECRET` 或 `STEAM_APP_ID` 与 `STEAM_APP_SECRET`（Steamworks 发行商 Web API 密钥）。仅发布配置完整且通过实机验收的端。不要将密钥带入客户端或打印环境变量。不要记录渠道上游请求 URL。
- Unity 构建前设置 `LH_CLIENT_API_ORIGIN` 为实际 HTTPS 域名，禁止包含路径、查询或凭据。微信和抖音小游戏通过登录桥取得临时 code。向 `/api/v1/auth/login` POST 扁平字段 `platform`、`nickname`、`channel_ticket`。原生小游戏还发送 `channel_app_id`，与服务端配置不符时拒绝。服务端从渠道响应派生账号，忽略自报 user_id。小游戏正式入口只接受 `verified_channel=true`、未过期且渠道匹配的会话，禁止回落沙箱。支持 minigame_wechat、minigame_douyin 和 pc_steam。Steam 客户端待接 Steamworks，要求 GetAuthTicketForWebApi 的 identity 为 linghu-lobby，票据编码为十六进制。
- [微信接口参数参考](https://www.xbcit.com/docs/7ne4ub9k8996.html)、[抖音小游戏 code2Session](https://developer.open-douyin.com/docs/resource/zh-CN/mini-game/develop/server/log-in/code-2-session)、[Steam AuthenticateUserTicket](https://partner.steamgames.com/doc/webapi/ISteamUserAuth?l=english)。渠道测试使用本地模拟响应。仍需逐端验证有效票、拒绝过期票、重复票、不同 AppID、切后台重登、过期账号、身份归属、封禁与购买许可。进程内防重窗口为十分钟，多实例须接共享票据存储，重启后依赖渠道作废。苹果与 Google、支付补单退款和广告验签均未接通。

### 部署步骤

1. 在主控仓根目录运行。通过部署密钥管理注入 LH_SHARED_SECRET 和 LH_PUBLIC_WS_URL。将 LH_TRUSTED_PROXY_IP 设为容器实际看到的可信反向代理源地址，仅信任一个地址。未设置时所有客户端按直连源地址限流。
2. 用 docker compose -f deploy/docker-compose.yml config --quiet 验证编排，再用 docker compose -f deploy/docker-compose.yml up -d --build 启动。宿主仅通过回环地址暴露两个端口。首次启动确认 /data 可由应用用户写入，旧卷权限须单独检查。
3. 将 nginx-wss-cdn.conf 纳入 Nginx 的 http 段，替换示例域名，提供证书与私钥，按注释放置 WebGL 与版本化 CDN 资源。先执行 nginx -t。在受控环境检查 HTTPS、WSS、未知路径 404、CORS 预检和浏览器实际 Brotli/MIME。检查访问日志不包含 ticket 参数。
4. lh-backup 每六小时将原子 JSON 存档完整备份到 .local/backups。检查日志和磁盘，另做异机加密副本。本机卷没有容灾能力，尚无数据库增量备份。

## 单机文件存档恢复

停止平台服与定时备份，确保无并发写入。还原前会核对文件名中的摘要、解析结构，并保存现存文件。摘要只能检测损坏，必须使用可信来源。以实际存档位置和归档名替换示例参数。

~~~powershell
python deploy/state_backup.py .local/data/lh_lobby_state.json .local/backups
python deploy/state_backup.py .local/data/lh_lobby_state.json .local/backups --restore .local/backups/<UTC>.<SHA256>.json.gz
~~~

容器卷需在维护环境挂为读写并以应用用户执行同一恢复命令，保持文件属主与 0600 权限。恢复后先在隔离环境查询一名测试账号、重复提交已结算房间并核对余额，再放行入口。
