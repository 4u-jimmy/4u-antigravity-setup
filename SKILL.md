---
name: antigravity-setup
description: 全自动检测并引导用户从 0 到 1 完成 Google Antigravity 的安装、账号地区合规、登录排障与订阅配置。当用户需要安装 Antigravity、检测本地网络/TUN 与出口 IP、核查或修改 Google 服务条款地区与付款资料、排查 User location is not supported 或 Verify your account 等登录拦截，或选择 Google AI Pro/Ultra 订阅并领取开发者赠金时触发。不要用于普通代码编写、与 Antigravity 无关的代理软件配置，或普通 Google 账号日常使用问题。
license: MIT
compatibility: 项目已报告完成 macOS 端到端实测；Windows 检测待实机验证；Linux 为实验性支持，部分命令与应用路径仍需适配。本地诊断使用系统只读命令；浏览器核查优先使用 ego-browser，否则依赖 Antigravity 内置 browser 子 Agent，其他宿主需适配与验证。
metadata:
  version: "0.1.0"
---

# Antigravity 全自动安装、检测与订阅向导

本 Skill 的核心原则是**全自动检测、零手动脚本、精准停在卡点**：
- **禁止甩链接让用户自己打开网页查状态**，也**禁止让用户自己去确认 TUN 开没开、写脚本排查**。
- 只要能通过本地命令或浏览器（优先使用 `ego-browser` 复用用户已登录会话；若无则使用内置 `browser` 子 Agent）自动检查的项目，Agent 必须**一次性全部查完**，最后直接给出「✅ 已满足 / ❌ 不满足」清单。
- 仅在发现**某项条件不满足**，或遇到**登录 / 扫码验证 / 提交改区表单 / 绑卡付款**时，暂停并明确告诉用户：**哪里不满足、去当前打开的哪个页面/软件里改什么**。

---

## Step 0：本地环境与网络自动诊断（全自动执行）

先根据用户描述判断切入点（从零检查 / 已遇特定报错）。对于任何涉及环境、网络或安装的问题，立即执行对应系统的全量只读检测（禁止修改用户配置）：

### macOS / Linux 检测命令
```bash
echo "=== OS ===" && uname -sm
echo "=== Egress IP ===" && curl -sS --max-time 6 https://ipinfo.io/json || echo "ipinfo unreachable"
echo "=== TUN Status ===" && netstat -rn -f inet | grep -E '^(default|0/1|128\.0/1)' | grep -E 'utun|tun' || echo "no utun route detected"
echo "=== Antigravity App ===" && ls -d /Applications/Antigravity.app ~/Applications/Antigravity.app ~/Desktop/Antigravity.app 2>/dev/null || echo "not found"
echo "=== Ego Browser ===" && which ego-browser 2>/dev/null || echo "ego-browser not found"
```

### Windows (PowerShell) 检测命令
```powershell
Write-Output "=== OS ==="
[System.Environment]::OSVersion.VersionString
Write-Output "=== Egress IP ==="
try { (Invoke-RestMethod -Uri "https://ipinfo.io/json" -TimeoutSec 6) | ConvertTo-Json -Compress } catch { "ipinfo unreachable" }
Write-Output "=== TUN Status ==="
Get-NetAdapter | Where-Object {$_.InterfaceDescription -match 'Wintun|Clash|Mihomo|TAP|WireGuard' -and $_.Status -eq 'Up'} | Select-Object Name, InterfaceDescription, Status
Write-Output "=== Antigravity App ==="
Get-ChildItem "$env:LOCALAPPDATA\Programs\Antigravity\Antigravity.exe", "$env:ProgramFiles\Antigravity\Antigravity.exe" -ErrorAction SilentlyContinue | Select-Object FullName
Write-Output "=== Ego Browser ==="
Get-Command ego-browser -ErrorAction SilentlyContinue | Select-Object Source
```

**判定标准（直接给结论，不要让用户自己猜）**：
- **出口 IP**：必须为支持地区（如 `US`、`JP` 等）；若为 `CN`、`HK`、`MO` 等，标记为 ❌。注意：若终端运行在无网沙盒中导致 `curl` 报 `Could not resolve host`，不要误判为网络不通，结合 `utun` 状态并在 Step 1 浏览器阶段核实出口地区。
- **TUN 模式**：若检测到 `utun` 接管了 `0/1` / `128.0/1` 或默认路由（Windows 检测到 `Up` 的虚拟网卡），标记为 ✅ 已开启；否则标记为 ❌ 未开启，提示用户去代理客户端打开 TUN 模式。
- **客户端状态**：若在 `/Applications`（或 Windows 安装目录）检测到，标记为 ✅；若仅在桌面检测到，提示拖入 `/Applications`；若未找到，标记为 ❌。

---

## Step 1：浏览器全自动核查 Google 账号与地区

参考详情见 [account-and-region.md](references/account-and-region.md)。**不要把网址贴给用户让他自己打开看**，按以下流程由 Agent 自动操作浏览器检查：

1. **选择浏览器工具**：
   - 若 Step 0 检测到 `ego-browser`，先运行 `ego-browser skill` 获取最新用法，并用 `ego-browser` 打开页面（可直接复用用户已登录的 Google 账号态）。
   - 若未安装 `ego-browser`，调用内置 `browser` 子 Agent 打开页面（在 Antigravity 侧边栏内置面板中渲染）。
   - 注意：Agent 无法直接读取用户日常使用的外部 Chrome 窗口会话；若用户自行截图提供了已登录的地区页面，可直接采信截图结果。

2. **登录态优先原则（先直达登录，不啰嗦原因）**：
   - 访问 `https://policies.google.com/terms` 时，先检查页面是否处于已登录态（顶部无「登录 / Sign in」按钮，或访问 `https://one.google.com` 未跳到未登录介绍页 / `accounts.google.com`）。
   - **若检测到未登录或触发 Google 身份重验证（如 `accounts.google.com/v3/signin/...`）**：
     - **不要**先输出一堆未登录状态下的诊断结论和原因说明，也不要继续去扫其他需要登录的页面。
     - 立即停在 Google 登录页并清理多余诊断标签页：走 `ego-browser` 时调用 `handOff()` 并将窗口切到前台（macOS 执行 `open -a "/Applications/ego lite.app"`）；走内置 `browser` 子 Agent 时直接停在内置面板的登录页。
     - 仅用一句话引导用户直接在该页面完成登录，等用户登录完成后再一次性跑完后续检查并汇报完整结果。
   - **若已登录**：全程不打断用户，一次性自动读完所有页面。

3. **登录态下自动读取以下页面**：
   - `https://policies.google.com/terms`：读取页面顶部的「国家/地区版本」。
   - `https://one.google.com`：读取当前 Google One / Google AI 订阅状态（既用于在改区前排查旧区未到期订阅防清空，也用于判断用户是否已开通 Pro/Ultra 避免后续重复推销）。
   - `https://payments.google.com`（**按浏览器能力分流**）：
     - **仅在使用 `ego-browser` 时自动打开读取**付款资料国家/地区及绑卡状态。
     - **使用内置 `browser` 子 Agent 时禁止访问 `payments.google.com`**（内置浏览器安全策略会硬性拦截支付类域名 `PAYMENT_PAGE_BLOCKED`）：若 `one.google.com` 已显示目标区有效订阅，则视为付款资料已生效；若尚未订阅，在汇总报告中简短提示用户在浏览器面板自行打开 `payments.google.com` 核对即可。
   - **若条款地区不在支持区（例如显示中国大陆或香港）**：
     - 自动打开 `https://policies.google.com/country-association-form`，尽可能替用户预选目标国家（United States 或 Japan）和「其他原因」，并填入英文申请理由（说明使用 Antigravity 和 Gemini 4），**停在提交按钮前交由用户确认并提交**（`ego-browser` 需同时置顶窗口并 `handOff()`）。

---

## Step 2：一次性输出完整诊断报告与精确修改指引

完成 Step 0 和 Step 1 后，用简洁清单向用户汇报全部核查结果，**仅针对 ❌ 不满足条件的项目给出修改位置与动作**：

```markdown
### 环境与账号核查结果
- 网络出口 IP：✅ 美国 (US) / ❌ 当前为香港 (HK) → 请在代理客户端中切换至美国或日本节点
- TUN 虚拟网卡：✅ 已接管路由 / ❌ 未开启 → 请在代理软件「设置」中开启 TUN 模式
- 客户端安装：✅ 已安装于 /Applications / ⚠️ 仅在桌面检测到 → 拖入 /Applications / ❌ 未安装 → 前往 https://antigravity.google 下载（或由我帮你打开下载页）
- Google 服务条款地区：✅ United States / ❌ 当前为 China → 浏览器已停在改区表单并填好英文理由，请核对后点击提交（审核约 1–2 小时）
- Google AI 订阅状态：✅ 已开通 Google AI Pro / Ultra / ℹ️ 当前为 Free 免费版
- 付款资料地区：✅ United States（或已通过有效美区订阅确认） / ❌ 未配置或地区不符 → 请在 payments.google.com 添加美国免税州（如俄勒冈）或日本账单地址
```

若有阻塞项（如网络未切美国、改区审核尚未通过），等待用户改完并回复「已改好」后，由 Agent **自动复测**确认变绿再往下走。

---

## Step 3：安装、登录与验证拦截自动协助

参考详情见 [login-troubleshooting.md](references/login-troubleshooting.md)。

1. **下载与启动**：若未安装客户端，使用浏览器打开 `https://antigravity.google`（或直接定位对应系统的官方下载链接）协助用户下载安装，安装完成后启动客户端点击登录。
2. **若用户遇到 `Verify your account` 国际短信验证**（`+86` 手机号无法向美国短码发短信）：
   - 自动用浏览器打开 `https://myaccount.google.com/connections`，告知用户先在此页面移除旧的 Google Antigravity 授权，再用手机官方 Google App（彩色 G 图标）的 Google Lens 扫屏幕二维码确认。
   - 或自动用浏览器打开 `https://console.cloud.google.com`，提示用户点击右上角激活 Cloud Shell 触发网页端 `+86` 接码验证，验证完后完全退出重开 Antigravity。

---

## Step 4：订阅档位选择、绑卡与赠金领用

参考详情见 [subscription-and-safety.md](references/subscription-and-safety.md)。

- **若 Step 1 已检测到用户开通了 Google AI Pro / Ultra**：直接跳过选档与绑卡，仅引导领取每月官方赠金（Pro \$10 / Ultra \$40–\$100）。
- **若当前未订阅或需升级**：
  1. **根据用户需求快速定档**：
     - **Free**：含 Gemini 4 Hydrogen，适合轻度体验。
     - **Google AI Pro**：个人日常主力，解锁 Gemini 4 Neon 与更高额度。
     - **Google AI Ultra（5x / 20x）**：适合高频复杂工程与多 Agent 协作。
  2. **自动直达付款与赠金页**：
     - 用浏览器打开 Google One 套餐页停在对应档位，提示用户直接绑定国内正规银行的 **Visa 或 Mastercard 双币信用卡**完成付款（不支持纯银联卡）。
     - 订阅完成后，用浏览器打开 **Google Developer Program** 页面，提示用户绑定结算账号并手动激活每月官方赠金（Pro \$10 / Ultra \$40–\$100）。

---

## Step 5：防封红线提醒（仅在最终交付时确认）

全部配置完成后，附带三条防封提示收尾：
1. 严禁将 Antigravity 的 OAuth 登录态反代或桥接给其他编程工具（防触发 `403 TOS_VIOLATION`）。
2. 不使用抓包低价内购或第三方代管号。
3. 日常固定使用美国或日本节点；若正常个人号误封，使用中文如实提交人工申诉。
