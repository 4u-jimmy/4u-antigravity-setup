---
name: antigravity-setup
description: 全自动状态机引导用户从 0 到 1 完成 Google Antigravity 的安装、账号地区合规、登录排障、Google AI Pro/Ultra 订阅与可选的每月开发者赠金激活。当用户需要安装或配置 Antigravity、检测本地网络/TUN 与出口 IP、核查或申请 Google 服务条款改区、排查 User location is not supported 或 Verify your account 等登录拦截、开通 Google AI 订阅或领取开发者云赠金时触发。不要用于普通代码编写、与 Antigravity 无关的代理软件配置，或普通 Google 账号日常使用问题。
license: MIT
compatibility: 已在 macOS 完成端到端实测（含 ego-browser 与无 ego-browser 内置浏览器双路径）；Windows 与 Linux 已内置跨平台 Python 3 标准库诊断脚本，待更多实机验证。支持双引擎浏览器适配：有 ego-browser 时自动探测全部页面；无 ego-browser 时优先使用可读取 DOM 的浏览器工具（Chrome DevTools MCP 或宿主内置 browser 子 Agent），仅在支付页或纯 CLI 宿主下用 open_url.py 兜底。
metadata:
  version: "0.3.0"
---

# Antigravity 全自动安装与订阅状态机

核心原则：**确定性脚本预检 → 可读 DOM 浏览器真实检测 → 已登录不提示登录 / 已订阅直接短路完成 → 仅在真实人工卡点暂停**。
- **硬规则 1（禁止盲判登录态）**：必须用可读取页面 DOM 的浏览器工具（`ego-browser` / Chrome DevTools MCP / 宿主内置 `browser` 子 Agent）真实检测登录态；**只有在 DOM 明确显示未登录时**才允许提示用户登录。严禁在存在上述工具时先用 `open_url.py` 盲开系统默认浏览器后猜测要求用户「请登录」，也严禁用 AppleScript 探测用户外部 Safari/Chrome。
- **硬规则 2（已订阅直接短路收尾）**：只要浏览器读到「Google 服务条款地区在支持区 + `one.google.com` 已开通 `Google AI Pro` 或 `Google AI Ultra`」，**主流程立刻结束并宣布就绪（`ALL_READY`）**——立即跳过 `payments.google.com`、改区、选档和绑卡。
- **硬规则 3（开发者赠金仅限用户主动要求）**：Pro/Ultra 附带的每月 \$10–\$100 开发者云赠金是**可选权益**（仅用于 Gemini API / Google Cloud，不影响 Antigravity 桌面端使用，且需要额外开通 Google Cloud 结算账号）。**严禁未经用户明确要求就自动打开 Google Developer Program、Google Cloud 免费试用（\$300）或 Cloud Billing 绑卡页。**

---

## Phase 0：脚本化本地预检（全自动）

立即运行本 Skill 自带的跨平台只读脚本（仅依赖 Python 3 标准库，不修改任何系统配置）：

```bash
python3 scripts/preflight.py --json
```

> Windows 若无 `python3` 命令，改用 `py -3 scripts/preflight.py --json`。

根据 JSON 结果分流：
- `tun.status == "fail"`、`egress_ip.status == "fail"` 或 `egress_ipv6.status == "fail"`：先明确指出哪项不达标（切换美国/日本节点、开启 TUN 模式，或关闭/代理泄露至不支持地区的 IPv6 出口），等用户回复「已改好」后重跑 `preflight.py --json` 复测通过再进入 Phase 1。
- `egress_ipv6.status == "warn"`（IPv6 与 IPv4 出口国家不一致）或 `env_overrides.status == "warn"`（存在 `ANTIGRAVITY_ENDPOINT` / `CLOUDCODE_API_ENDPOINT` 自定义覆盖）：记入诊断清单提醒排查，不阻塞正常未报错用户的后续探测。
- `egress_ip.status == "unknown_sandbox_or_offline"`：终端处于无网沙盒时不要误判网络不通，结合 `tun.status` 直接进入 Phase 1 由浏览器核实。
- `antigravity_app.status == "warn"`（仅在桌面/下载目录）：记录待提示拖入 `/Applications`，不阻塞后续账号与订阅检查。

---

## Phase 1：可读 DOM 浏览器探测与短路判定

按以下严格优先级选择**能读取页面 DOM 的浏览器引擎**（参考 [account-and-region.md](references/account-and-region.md)）：

### 优先级 1：`ego-browser`（`preflight.py` 检测到 `ego-browser` 时首选）
1. 先执行 `ego-browser skill` 确认用法，再运行预置探测脚本：
   ```bash
   ego-browser nodejs < scripts/ego_probe.mjs
   ```
2. 按 JSON 的 `state` 自动处理：
   - `NEEDS_LOGIN`：脚本已停在登录页并 `handOff()`；macOS 执行 `open -a "/Applications/ego lite.app"` 置顶窗口，**仅用一句话引导用户登录**，完成后重跑 `ego_probe.mjs`。
   - `ALL_READY`：条款合规 + 已订阅 Pro/Ultra → **直接输出全绿清单并跳到 Phase 3 收尾**（不要打开 `payments.google.com` 或 Google Cloud）。
   - 其他状态（`NEEDS_REGION_CHANGE` / `READY_TO_SUBSCRIBE` / `NEEDS_PAYMENTS_REAUTH`）→ 进入 Phase 2。

### 优先级 2：无 `ego-browser` 时，使用 Chrome DevTools MCP 或宿主内置 `browser` 子 Agent
1. 先访问 `https://policies.google.com/terms` **真实读取 DOM 判断登录态**（检查是否有账号头像/无 `ServiceLogin` 登录按钮）：
   - **DOM 显示未登录**：不要输出一堆原因，直接停在登录页用一句话请用户在浏览器面板完成 Google 登录，登录后继续同一会话。
   - **DOM 显示已登录**：绝不再提示用户登录，立即在同一会话顺次读取 `https://policies.google.com/terms`（国家/地区版本）与 `https://one.google.com`（现有套餐）。
2. **已订阅直接短路**：若条款地区已合规且 `one.google.com` 已显示 `Google AI Pro` / `Google AI Ultra` → **立刻结束探测并跳到 Phase 3 宣布就绪**（不要去访问 `payments.google.com`、`me.developers.google.com` 或 `console.cloud.google.com`）。
3. **支付页边界**：内置 `browser` 子 Agent **禁止访问 `payments.google.com`**（会触发宿主硬拦截 `PAYMENT_PAGE_BLOCKED`）。**仅在确认未订阅且需要配置免税州付款资料或结账时**，才运行 `python3 scripts/open_url.py payments_settings` 或 `ai_plans` 拉起用户本机默认浏览器。

### 优先级 3：仅限纯 CLI 宿主（完全没有任何可读 DOM 的浏览器工具）
- 使用 `python3 scripts/open_url.py terms` / `one_home` 打开页面；**禁止默认要求用户「请登录」**，改为直接询问：「页面已在默认浏览器打开，请直接告诉我顶部地区和当前 Google One 套餐（若已开通 Pro/Ultra 直接跳过后续订阅流程）。」

---

## Phase 2：输出诊断清单并推进当前第一个未完成卡点

一次性输出简洁清单（只对 `❌ / ⚠️` 给出动作；若 Phase 1 已触发 `ALL_READY` 短路，则直接跳到 Phase 3）：

```markdown
### 环境与订阅状态
- 网络出口与 TUN：✅ / ❌
- Antigravity 客户端：✅ / ⚠️（拖入 /Applications） / ❌（自动打开下载页）
- Google 服务条款地区：✅ United States / ❌（已自动预填改区表单）
- Google AI 订阅状态：✅ Pro / Ultra（主流程已就绪） / ℹ️ Free 或未订阅
```

仅推进**尚未完成**的主流程卡点（已达标项直接跳过）：

1. **卡点 1 — 条款地区不在支持区（如中国/香港/澳门）**：
   - 先核对 `one.google.com` 是否有旧区未到期订阅（防改区清空剩余时长）。
   - 自动打开 `https://policies.google.com/country-association-form`，预选 `United States`（或 `Japan`）与「其他原因」，填入申请使用 Antigravity 和 Gemini 4 的英文理由，**停在提交按钮前交由用户确认提交**。

2. **卡点 2 — 客户端未安装或登录报错拦截**（参考 [login-troubleshooting.md](references/login-troubleshooting.md)）：
   - 未安装时打开 `https://antigravity.google`。
   - 遇 `Verify your account` 国际短信拦截时，自动打开 `https://myaccount.google.com/connections`（移除旧授权后用手机 Google App 的 Google Lens 扫码）或 `https://console.cloud.google.com`（激活 Cloud Shell 走网页 `+86` 接码）。

3. **卡点 3 — 尚未开通 Google AI Pro / Ultra（已订阅用户自动跳过本步）**（参考 [subscription-and-safety.md](references/subscription-and-safety.md)）：
   - 一句话确认目标档位：**Pro（\$19.99/月，主力推荐）** / **Ultra 5x（\$99.99/月）** / **Ultra 20x（\$199.99/月）**。
   - 如尚未配置美区免税州（如俄勒冈）或日区付款资料：`ego-browser` 直接打开 `https://payments.google.com/gp/w/home/settings` 置顶交由用户填写；无 `ego-browser` 时执行 `python3 scripts/open_url.py payments_settings` 拉起本机默认浏览器。
   - 自动打开官方全档位页 `https://one.google.com/about/google-ai-plans/` 定位到目标档位，由用户使用国内 **Visa / Mastercard 双币卡**结账（不支持纯银联卡）；若内置浏览器在结账页触发 `PAYMENT_REQUIRED`，立即执行 `python3 scripts/open_url.py ai_plans` 在本机默认浏览器完成。
   - 用户回复「已付款」后，自动复测 `https://one.google.com` 确认升级生效，直接进入 Phase 3 收尾。

---

## Phase 3：收尾交付、防封红线与可选赠金提示

主流程全部就绪（网络合规 + 客户端可用 + 目标订阅生效）后关闭临时探测标签页，输出收尾提示：

1. **三条防封红线**：
   - 严禁将 Antigravity 的 OAuth 登录态反代或桥接给其他编程工具（防触发 `403 TOS_VIOLATION`）。
   - 不使用抓包低价内购或第三方代管号。
   - 日常固定使用美国或日本节点；若正常个人号误封，使用中文如实提交人工申诉。
2. **可选附赠权益（仅文字提示，绝不自动进入 Cloud 试用页）**：
   - 若用户已开通 Pro/Ultra，用一句话告知：「你的订阅另附每月 \$10–\$100 的 Gemini API / Google Cloud 开发者赠金（可选，不影响 Antigravity 桌面端使用，领取需开通 Google Cloud 结算账号）；如需要领取，回复我再帮你打开官方权益页。」

---

## 可选分支：领取每月开发者赠金（仅在用户明确要求时触发）

只有当用户明确表示「我要领每月开发者赠金」时才执行（参考 [subscription-and-safety.md](references/subscription-and-safety.md)）：
1. 未加入 Google Developer Program 时，打开 `https://me.developers.google.com/u/me` 创建开发者档案。
2. 打开 `https://me.developers.google.com/benefits`，提示绑定已有的 Google Cloud Billing 结算账号并**勾选 `Always use this billing account`**；若用户尚无结算账号，先如实告知需单独开通 Google Cloud 结算账号并经用户确认后再跳转，绝不擅自推进 Cloud 免费试用绑卡表单。
3. 若权益页显示兑换码，打开 `https://console.cloud.google.com/billing/redeem`。
