# 2026-12-31 本机联调交付记录

**可本地体验，不可据此上线。** 客户端 84ecf31（运行时代码 7c70887），平台服 4bd154e05，独立战斗服 10f414b，美术 e115459。完整版本见 [仓库矩阵](../HANDOFF_PROGRESS.md)。本轮由 Codex 接管，未调用 Gemini，未请求真实支付、广告或在线战术模型。

## 直接体验与证据

- 需要 Git LFS 和美术私库读取权限，Unity 7000.0.0b2 与 WebGL 模块，Go 1.24+、Python 3.11+、PowerShell 7，像素对照另需 Pillow 和 NumPy。通道桥测试使用 Node。设置 UNITY_EDITOR_EXE 指向编辑器。
- 若已生成 `client/Builds/WebGL`，运行 `pwsh -NoProfile -File tools/dev_stack.ps1 -WebPort 28749`，用浏览器打开 [本机预览](http://127.0.0.1:28749/)。后端仅在本机 19480 和 19500 端口提供开发沙箱。按 Ctrl+C 停止。追加 `-SmokeTest` 会验证状态后退出。本次 Windows 应用程序控制曾间歇拦截新编译的 Go 文件。未修改系统策略，随后相同启动脚本通过。受管理的机器若持续拦截，须由组织批准签名。
- 浏览器先在基线包验证「离线演武 → 放泡 → 受困 → 结算 → 返回」。随后在 0049e96 上登录本机沙箱，点「1-4人竞技」，完成普通局与免费试用局。第二局放泡后向右移动，看到红色春雷灯笼，结算提示试用结束。最终 924a14d 重载登录后第三局恢复默认泡泡并正常结算。平台存档核对为 3 个结算房间、0 笔订单、0 件永久外观，玉璧保持 1000，外观币 200 → 350。试用已用列表仅含 bubble_1189。未执行购买。
- 网页为一个真人输入席位对服务器 AI。双账号同房、独立票据、断线重连、自证残局发布及持久化靠两服自动化验证。尚未做双设备真人跨端试玩。网页启动日志仍可能出现音频元数据尚未加载、缓存或持久化提示。

## 硬门槛

| 项目 | 已实测 | 尚未通过 |
|---|---|---|
| Unity 与 WebGL | Unity 批处理成功，18 个发行文件均通过本机 HTTP 和 SHA-256 校验。[分项字节数](reports/webgl_924a14d.json) | 整包 65,204,639 B（62.18 MiB），上限 4,194,304 B。data.br 58,959,855 B，wasm.br 6,124,584 B。单独移出贴图仍超标，当前禁止作为合规小游戏发布。 |
| 风格与城市 | dao_q 横屏生成主城 3,048,189 B、沙海 65,732 B、秘境 2,596,495 B、小猪村 64,372 B 和共享资源 88,552,834 B。HTTP 工具仅先取主城，随后逐包核对 CRC、版本与 SHA，二次命中缓存，破坏测试缓存后重拉通过。 | Unity 已接入探险秘境下载，其他城市无可用传送入口。普通竞技共用的沙海石墙与小猪村木箱仍在本地注册表，尚未完成全量 Addressables 迁移、仅主城冷启和热切换。没有另外两套主题及竖屏，不以占位资源代替。 |
| 真实渠道 | 已接微信、抖音小游戏取码桥与服务端两种 code 换身份，Steam 服务端验票。模拟响应测试成功、异常、重复票、未配置渠道、存档隔离，生产禁止沙箱身份。 | [配置及待填项](../deploy/README.md)。未接真实 AppID 验证、Steam 客户端 SDK、苹果与谷歌、支付补单退款和广告回调。生产经济入口返回 503，客户端部分入口尚需按端隐藏。 |
| 部署和存储 | 平台服变更仅在 go/lh_lobby 和既有上游版本记录内。已保留 upstream。HTTP 账号/IP 限流、WS 并发与消息限额、JSON 备份恢复、Compose 配置检查通过。 | Docker 守护进程不可用，未实跑容器、Nginx、证书或外网 WSS。缺生产数据库迁移、增量容灾、跨实例防重、完整审计与压力测试。 |

## 合作探险的按需下载

- 构建时将本次生成的城市清单写入场景。导出或更换版本后须重建客户端。上线前先部署匹配清单的 ZIP，保留旧版本资源，避免旧包访问 404。Editor 与桌面默认使用本机 28749 端口，WebGL 使用同源 `/cdn/themes/`。可通过 `-CityCdnBase` 指定 HTTPS 资源根目录。
- 探险的两张怪物图已从注册表和战斗图集剔除。用户确认后校验压缩包总长度和 SHA-256，按固定资源键读取两张 PNG。地图规则与战斗同步不变。缓存按包名、版本和摘要分开，重启后的命中仍需校验。未登录走本地演武，已登录才会申请建房。没有可用缓存时首次进入需要网络。
- Unity Editor 的 `tools/probe_city_gate.py` 运行通过。测试使用真实 2,596,495 字节 ZIP、回环 HTTP 和独立空缓存，覆盖同意前拦截、请求中取消、404、截断、等长篡改、重试、进度、两张 1254×1254 PNG 解码、无可用下载地址时的缓存命中、版本变化及缓存被改写。测试只操作临时目录。
- [横屏评分卡](VISUAL_SCORECARD.md) 记录三个弹窗状态。详细图留在本地，公开报告只保留验收结果与摘要。

## 五维验收

1. **代码和联机**。真实编译双服的十阶段 E2E 通过，包括生产弱密钥和沙箱拒启，业务使用隔离沙箱。单局试用由服务器在成功建房后消费，建房失败保留。已限制队友间票据泄漏。仍缺长时间多机压测、GC 与绘制调用分析。
2. **玩法和平衡**。[6000 局对照](BALANCE_SIM.md) 的经典房中位时长 53.15 秒，三种初始人格胜率相差 1.87 个百分点。未测完整 PvE 通关曲线。[AI 路由](PVE_AI_AND_FREE_LLM.md) 加入过期局势拦截、免费条件筛选、配置重载和冷却回退。模拟服务通过 3 项测试，未对实时模型强度排名。未取得授权玩法基线版本，[一泡两救和换位破局](BASELINE.md) 保留为设计。玩家六位码战术模板、45 秒互动引导和单人续局待实装。
3. **UI 和字体**。[前后评分卡](VISUAL_SCORECARD.md) 记录 787,631 个静态采样像素全部一致。新工程副本复跑四张 PNG 的 SHA-256 均一致。35 个文楷 SDF 文本、2 组图集、17 项九宫格、22 个商品资源键通过预检。手柄、胶囊、全面屏和运行时图集合批待验。
4. **角色和反馈**。本地绑定 711 个精灵，另有 2 张从秘境包解码，49 个特定动作帧绑定通过。缺三风格定稿、分件与骨骼换装、动作四段和打击反馈分帧实测，未制作新 3D 模型。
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
pwsh -NoProfile -File tools/build_client.ps1 -Target WebGL -DefaultTheme dao_q -Orientation landscape
~~~

WebGL 构建当前会保留本机可玩副本，随后按真实发行体积返回 WEBGL_OVER_BUDGET。不得跳过此失败。实际验证在隔离的 Unity 工程副本运行，已核对运行时代码、编辑器代码和 JS 桥一致。网页包、原画和完整截图不进公开主仓。美术私库 main 已用空缓存重新拉取 698 个 LFS 对象并通过 fsck。

## 美术交接

[可复制的竖屏大厅需求](BASELINE.md) 已归档。本机登录 Codex 仅尝试一次，未得到规定规格的可验证产物。仓内工具已改为仅走本机通道，拒绝 API Key、低规格和仅由文字声称成功的回执。离线控制测试已过。CLI 无法报告实际模型和质量时仍会中止，新工具未再次请求出图。
