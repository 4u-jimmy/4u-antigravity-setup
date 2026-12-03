---
name: antigravity-setup
description: 全自动状态机引导用户从 0 到 1 完成 Google Antigravity 的安装、账号地区合规、登录排障、Google AI Pro/Ultra 订阅与每月开发者赠金激活。当用户需要安装或配置 Antigravity、检测本地网络/TUN 与出口 IP、核查或申请 Google 服务条款改区、排查 User location is not supported 或 Verify your account 等登录拦截、开通 Google AI 订阅或领取开发者云赠金时触发。不要用于普通代码编写、与 Antigravity 无关的代理软件配置，或普通 Google 账号日常使用问题。
license: MIT
compatibility: 已在 macOS 完成端到端实测（含 ego-browser 与无 ego-browser 内置浏览器双路径）；Windows 与 Linux 已内置跨平台 Python 3 标准库诊断脚本，待更多实机验证。支持双引擎浏览器适配：有 ego-browser 时自动探测全部页面；无 ego-browser 时使用宿主内置 browser 子 Agent + 本机默认浏览器兜底支付页，纯 CLI 宿主同样可通过 open_url.py 逐步拉起官方页面。
metadata:
  version: "0.2.0"
---

# Antigravity 全自动安装与订阅状态机

核心原则：**确定性脚本预检 → 状态机自动推进 → 仅在人工卡点精准暂停 → 操作后自动复测闭环**。
- 禁止甩一堆链接或排查命令让用户自己折腾；能用脚本和浏览器查完的必须一次查完。
- 人工确认边界固定为 4 处：Google 账号登录/2FA、点击改区最终提交、填写银行卡与点击最终扣款、在开发者权益页确认绑定结算账号。

---

## Phase 0：脚本化本地预检（全自动，零手动命令）

立即运行本 Skill 自带的跨平台只读脚本（仅依赖 Python 3 标准库，不修改任何系统配置）：

```bash
python3 scripts/preflight.py --json
```

> Windows 若无 `python3` 命令，改用 `py -3 scripts/preflight.py --json`。

根据 JSON 结果直接分流：
- `tun.status == "fail"` 或 `egress_ip.status == "fail"`：先明确指出哪项不达标（切换美国/日本节点或开启 TUN 模式），等用户回复「已改好」后重跑 `preflight.py --json` 复测通过再进入 Phase 1。
- `egress_ip.status == "unknown_sandbox_or_offline"`：终端处于无网沙盒时不要误判网络不通，结合 `tun.status` 直接进入 Phase 1 由浏览器核实。
- `antigravity_app.status == "warn"`（仅在桌面/下载目录）：记录待提示拖入 `/Applications`，不阻塞后续账号与订阅检查。

---

## Phase 1：双引擎浏览器状态机（兼容有无 `ego-browser`）

根据 `preflight.py` 返回的 `browser.engine` 自动选择执行引擎（参考 [account-and-region.md](references/account-and-region.md)）：

### 路径 A：检测到 `ego-browser`（增强路径）
1. 先执行 `ego-browser skill` 确认用法，再直接运行预置探测脚本：
   ```bash
   ego-browser nodejs < scripts/ego_probe.mjs
   ```
2. 根据输出 JSON 的 `state` 自动响应：
   - `NEEDS_LOGIN` 或 `NEEDS_PAYMENTS_REAUTH`：脚本已停在登录/验证页并 `handOff()`；在 macOS 执行 `open -a "/Applications/ego lite.app"` 置顶窗口，**仅用一句话引导用户登录**（不先列一堆未登录原因），完成后重跑 `ego_probe.mjs`。
   - 其他状态直接进入 Phase 2 汇总与推进。

### 路径 B：未安装 `ego-browser`（大多数用户的默认路径）
1. **有宿主内置 `browser` 子 Agent 时**：
   - 先打开 `https://policies.google.com/terms` 检查顶部是否已登录：
     - **未登录**：不要输出长篇原因，直接停在登录页用一句话引导用户在内置浏览器面板完成 Google 登录，登录后继续同一会话。
     - **已登录**：在同一次浏览器任务内顺次读取 `https://policies.google.com/terms`（国家/地区版本）、`https://one.google.com`（现有套餐）；若已开通 Pro/Ultra，顺便读取 `https://me.developers.google.com/benefits`（赠金状态）。
   - **严禁让内置 `browser` 子 Agent 访问 `payments.google.com`**（会触发宿主硬拦截 `PAYMENT_PAGE_BLOCKED`）。凡需配置付款资料或结账绑卡时，使用本 Skill 的安全拉起脚本直接打开用户本机日常浏览器（通常已登录 Google 账号）：
     ```bash
     python3 scripts/open_url.py payments_settings
     ```
2. **纯 CLI 宿主（无浏览器自动化能力）**：
   - 使用 `python3 scripts/open_url.py <preset>` 逐个在系统默认浏览器中打开当前卡点页（`terms` / `one_home` / `ai_plans` / `payments_settings` / `dev_benefits`），结合用户的口述或截图推进状态机。

---

## Phase 2：输出全量诊断清单并自动推进当前卡点

一次性输出清晰清单（只对 `❌ / ⚠️` 给出动作）：

```markdown
### 环境与订阅状态
- 网络出口与 TUN：✅ / ❌
- Antigravity 客户端：✅ / ⚠️（拖入 /Applications） / ❌（自动打开下载页）
- Google 服务条款地区：✅ United States / ❌（已自动预填改区表单）
- Google AI 订阅状态：✅ Pro / Ultra / ℹ️ Free 或未订阅
- 付款资料与开发者赠金：✅ 已生效 / ⏳ 待配置或待领取
```

然后按状态机优先级**自动把浏览器推进到当前第一个未完成卡点**：

1. **卡点 1 — 条款地区不在支持区（如中国/香港/澳门）**：
   - 先核对 `one.google.com` 是否有旧区未到期订阅（若有，提醒改区会清空剩余时长）。
   - 自动打开 `https://policies.google.com/country-association-form`，预选 `United States`（或 `Japan`）与「其他原因」，填入申请使用 Antigravity 和 Gemini 4 的英文说明，**停在提交按钮前交由用户确认提交**（审核约 1–2 小时，通过后复测确认变绿）。

2. **卡点 2 — 客户端未安装或登录报错拦截**（参考 [login-troubleshooting.md](references/login-troubleshooting.md)）：
   - 未安装时打开 `https://antigravity.google`（或 `python3 scripts/open_url.py download`）。
   - 遇 `Verify your account` 国际短信拦截时，自动打开 `https://myaccount.google.com/connections`（移除旧授权后用手机 Google App 的 Google Lens 扫码）或 `https://console.cloud.google.com`（右上角激活 Cloud Shell 走网页 `+86` 接码）。

3. **卡点 3 — 尚未开通 Google AI Pro / Ultra 或需升级**（参考 [subscription-and-safety.md](references/subscription-and-safety.md)）：
   - 先用一句话确认用户目标档位：**Pro（\$19.99/月，含 \$10/月赠金，主力推荐）** / **Ultra 5x（\$99.99/月，含 \$40/月赠金）** / **Ultra 20x（\$199.99/月，含 \$100/月赠金）**。
   - 如尚未配置美区免税州（如俄勒冈）或日区付款资料：
     - `ego-browser`：直接打开 `https://payments.google.com/gp/w/home/settings` 停在新增/编辑资料页并置顶交由用户填写；
     - 无 `ego-browser`：执行 `python3 scripts/open_url.py payments_settings` 在用户本机默认浏览器直接拉起。
   - 自动打开官方全档位页 `https://one.google.com/about/google-ai-plans/`（注意不要只停在可能隐藏 Ultra 的 `/plans`），定位到对应档位按钮交由用户用国内 **Visa / Mastercard 双币卡**完成结账（不支持纯银联卡）；若内置浏览器在结账页触发 `PAYMENT_REQUIRED`，立即提醒用户在面板内自行点击或执行 `python3 scripts/open_url.py ai_plans` 在系统默认浏览器完成。
   - 用户回复「已付款」后，自动复测 `https://one.google.com` 确认套餐变更为 Pro/Ultra，无缝进入卡点 4。

4. **卡点 4 — 激活每月开发者赠金（Pro \$10 / Ultra \$40–\$100）**：
   - 未加入 Google Developer Program 时，自动打开 `https://me.developers.google.com/u/me` 引导先创建开发者档案（未加入前不补发）。
   - 已加入时，直接打开 `https://me.developers.google.com/benefits`，提示用户选择 Google Cloud 结算账号并**勾选 `Always use this billing account`**（后续每月自动到账）；若页面给出兑换码，则自动打开 `https://console.cloud.google.com/billing/redeem`。

---

## Phase 3：收尾交付与防封红线

全部状态变绿（网络合规 + 客户端可用 + 目标订阅生效 + 赠金已领）后，关闭临时探测标签页，并附带三条防封红线收尾：
1. 严禁将 Antigravity 的 OAuth 登录态反代或桥接给其他编程工具（防触发 `403 TOS_VIOLATION`）。
2. 不使用抓包低价内购或第三方代管号。
3. 日常固定使用美国或日本节点；若正常个人号误封，使用中文如实提交人工申诉。
