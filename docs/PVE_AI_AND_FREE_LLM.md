# 《灵葫大作战》拟人 PVE 策略与可选免费大模型接入指南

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
  - 每 `8s`（可配 `4–60s`）在独立 goroutine 发送 ~150 tokens 极简战局摘要给任意 **OpenAI Chat Completions 兼容免费大模型**，动态调整 AI 人格偏置、Boss 战术风格、拟人 `emote` 与简短道家新春台词（`ai_callout`）。
  - **0 阻塞 + 熔断兜底**：单次超时默认 `2500ms`，连续失败 3 次自动熔断 `30s`，断网/429 限流/未配置时快脑无缝接管，绝不影响 20Hz 手感。
  - **0-P2W 硬红线**：慢脑只能改策略倾向与表情，服务端硬校验禁止改写任何移速/泡数/威力/铜针数值。

## 2. 一键接入任意免费大模型（全环境变量，严禁写入明文 Key）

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

### 方案 B：云端免费额度 API（均走标准 OpenAI 兼容端点）

| 免费平台 | `LH_AI_LLM_ENDPOINT` | 推荐免费模型 `LH_AI_LLM_MODEL` |
|---|---|---|
| 智谱 BigModel（免费版） | `https://open.bigmodel.cn/api/paas/v4/chat/completions` | `glm-4-flash` |
| Google Gemini（免费层） | `https://generativelanguage.googleapis.com/v1beta/openai/chat/completions` | `gemini-2.5-flash` |
| Groq（极速免费层） | `https://api.groq.com/openai/v1/chat/completions` | `llama-3.1-8b-instant` |
| 硅基流动 SiliconFlow | `https://api.siliconflow.cn/v1/chat/completions` | `Qwen/Qwen2.5-7B-Instruct` |
| OpenRouter（`:free` 路由） | `https://openrouter.ai/api/v1/chat/completions` | 任选带 `:free` 后缀模型 |

示例（PowerShell，仅在当前终端会话注入 Key，严禁提交到仓库）：
```powershell
$env:LH_AI_LLM_ENDPOINT     = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
$env:LH_AI_LLM_MODEL        = "glm-4-flash"
$env:LH_AI_LLM_API_KEY      = "<你的免费API Key>"
$env:LH_AI_LLM_INTERVAL_SEC = "8"
$env:LH_AI_LLM_TIMEOUT_MS   = "2500"
pwsh ./tools/dev_stack.ps1
```

启动后访问 `GET http://127.0.0.1:19500/healthz`，若返回 `"llm_director_enabled": true` 及对应 `"llm_model"` 即代表免费大模型慢脑已生效。
