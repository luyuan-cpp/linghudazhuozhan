# 《灵葫大作战》拟人 PVE 策略与可选免费大模型接入指南

[战术工坊](TACTIC_WORKSHOP.md)允许选择对手性格、难度和时长。军师按模板单独开关，默认关闭，仍受服务端配置约束。组队电脑对手的飞针救援和双葫接招由本地引擎负责。参考[5,400 局仿真](PRACTICE_BALANCE.md)。

## 1. 为什么采用「快脑 + 慢脑」双脑架构

泡泡竞技是 **20Hz（每 50ms 一帧）15×13 格实时动作模拟**：
- **快脑（本地确定性引擎，零网络延迟、100% 离线可用）**：位于 `server-battle/internal/sim/ai_humanlike.go` 与 `coop_pve.go`。
  - **时空危险场 `computeBlastFieldLocked`**：精确计算墙壁/木箱遮挡、滑动踢泡落点、连环引爆引信传播，彻底根治瞎躲或死胡同自杀（放泡前做 BFS 逃生预检）。
  - **去机器感微操**：开局热身延迟、右偏反应抖动（`160–380ms`）、`~200ms` 延迟感知（不读当前帧按键）、目标粘性防抽搐、**延迟扎针 + 队友靠近时省针等救**、偶发停顿假动作、放泡后安全车道撤退、踢泡防误炸队友与触发式 `emote`/`ai_callout`。
  - **三档 0-P2W 拟人难度（全链路透传 `bot_difficulty`）**：支持 `casual`（陪练：1 跳连环视野、更慢反应与更高次优率，玩家可用连环泡轻松阴到）、`normal`（常规：2 跳连环视野 + 拐角/双泡封路 + 心流防挫败微调）、`master`（宗师：完整连环视野 + 快速逼位），由 `LinghuGameApp` / 平台服 `lh_lobby` `/api/v1/rooms/create` 透传至 `server-battle` 与快照，三档基础战斗数值与人类完全一致。
  - **离线习惯教练（`ai_coach.go`）与离线拟人沙盒（`LinghuLocalSandbox.cs`）**：战斗服每 12s 根据人类走位与放泡习惯自动适应对手风格（外部 LLM 刚下发指令时自动礼让）；Unity 离线演武与离线合作探险同样内置同构拟人快脑（含 AI 搭子救援/踩机关破招、小怪分工避火、首领读招预警与狂暴），断网离线也不再是机械转圈。
  - **4 套人格模板**：`rusher`（莽夫压迫）/ `farmer`（发育老六）/ `trickster`（拉扯老油条）/ `partner`（单人合作探险自动配搭子，优先救人、踩机关破 Boss、让道具给人类，抢包山支持 `escort_bun` 护送）。
  - **合作探险 PVE 博弈**：小怪分 `chaser` / `flanker`（提前 2 格包抄）/ `harasser`（施压被困玩家）且会绕开即爆火线；三章 Boss（盘龙铜灯兽 / 机关炉魁 / 潮玉龙君）带清晰读招前摇（`boss_telegraph`）、半血狂暴躲泡阵（`boss_enrage`）与地图 4 组机关破防联动（`boss_trigger_stun`）。
- **慢脑（可选免费大模型异步战术导演，非阻塞）**：位于 `server-battle/internal/ai/llm_director.go`。
  - 每 `8s`（可配 `4–60s`）在独立 goroutine 发送 ~150 tokens 极简战局摘要给通过校验的兼容模型，动态调整 AI 人格偏置、Boss 战术风格、拟人 `emote` 与简短道家新春台词（`ai_callout`）。
  - **0 阻塞 + 熔断兜底**：单次超时默认 `2500ms`，连续失败 3 次自动熔断 `30s`，断网/429 限流/未配置时快脑无缝接管，绝不影响 20Hz 手感。
  - **0-P2W 硬红线**：慢脑只能改策略倾向与表情，服务端硬校验禁止改写任何移速/泡数/威力/铜针数值。

## 2. 接入可验证的免费模型（全环境变量，严禁写入明文 Key）

不配置任何 `LH_AI_LLM_*` 环境变量时，战斗服自动以纯快脑运行。需要开启慢脑时，只需在启动 `lh-battle` 前设置 2–3 个环境变量即可（换电脑克隆后同样适用）：

### 方案 A：本地完全免费离线（推荐首选 · Ollama，无需 API Key，无配额上限）

```powershell
# 1. 安装 Ollama 后拉取轻量中文模型（3B 速度极快）
ollama pull qwen2.5:3b

# 2. 启动本地联调双服前设置环境变量
$env:LH_AI_LLM_ENDPOINT = "http://127.0.0.1:11434/v1/chat/completions"
$env:LH_AI_LLM_MODEL    = "qwen2.5:3b"
pwsh ./tools/dev_stack.ps1
```

### 方案 B · 按序选择和热更新

在主控仓根目录运行以下命令。默认离线，启用注册表后优先于单源环境变量。远端凭证只通过环境变量注入，切勿写入配置。

~~~powershell
$env:LH_AI_LLM_REGISTRY = (Resolve-Path ./server-battle/config/free_llm_providers.json).Path
pwsh ./tools/dev_stack.ps1
~~~

- 每次异步决策读取 providers，按数组顺序尝试，修改文件下一次决策生效。每个地址只允许出现一次。请求使用各自 keyEnv，未配置密钥的远端自动跳过。禁止 Gemini 和已知的云端模型别名。
- model 为 auto 时发现同一服务的 models 列表，缓存五分钟。prefer 指定经过评估的能力顺序，未列出的候选按创建时间排序。发布日期无法证明能力最强。
- 直连仅接受本机回环和 OpenRouter 的 :free 型号。其余已登记云端必须在列表明示输入、输出均为零价，缺少价格或出现非零计费字段即跳过。账号赠送额度不能保证永久免费。未验证外部服务的实际可用性。
- 注册表模式单源失败立即冷却，默认 30 秒。整个请求最多三个单源超时窗口。健康检查的 llm_director_enabled 表示配置已启用，llm_model 记录最近选择或 local-coach。缓存和网络访问均不占用战斗线程。
- 决策自采样起最多 18 秒有效。回包及每帧检查角色受困、阵亡、包子归属、比分、波次、首领登场与狂暴。局势改变就恢复本地人格和策略，不保留过期权重。模型收不到房号。
- 回归测试用 go -C server-battle test ./... 和 python tools/test_free_llm_director.py。后者默认只访问本机模拟服务。
