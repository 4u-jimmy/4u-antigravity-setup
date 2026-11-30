# 订阅档位、绑卡与防封红线

## 1. 订阅档位对比

Antigravity 桌面端复用 Google AI 订阅体系：

| 档位 | 核心模型与额度 | 适用人群 |
| :--- | :--- | :--- |
| **Free（免费版）** | 开放 Gemini 4 Hydrogen | 体验界面、跑轻度单步任务（重度使用易触发限流） |
| **Google AI Pro** | 解锁 Gemini 4 Neon 等主力模型与更高额度 | 大多数个人用户的日常主力选择 |
| **Google AI Ultra（5x / 20x）** | 超高并发与额度上限 | 高频复杂工程、长期挂 `/teamwork` 或 `/boost` 的重度用户 |

## 2. 合规绑卡与免税州配置

无需购买高手续费虚拟卡或使用第三方代充：
1. 打开 `https://payments.google.com`，确认或新建目标国家付款资料（例如美国免税州俄勒冈 Oregon，或日本）。
2. 前往 Google One 套餐页面选择 **Google AI Pro** 或 **Ultra**。
3. 绑定国内正规银行发行的 **Visa 或 Mastercard 双币信用卡**直接扣款（不支持纯银联卡）。

## 3. 激活每月开发者赠金（Pro / Ultra）

开通 Pro 或 Ultra 订阅后，可使用同一 Google 账号免费加入 **Google Developer Program** 并绑定结算账号，手动激活每月的官方云额度赠金：
- **Google AI Pro**：每月 \$10 赠金
- **Google AI Ultra**：每月 \$40–\$100 赠金
- 用途：可用于 Gemini API 按量调用或 Google Cloud 服务。

## 4. 三条防封号红线与误封申诉

1. **严禁反代 OAuth 登录态给其他工具**：将 Antigravity 的登录态反代或桥接进其他第三方编程客户端，极易触发 `403 TOS_VIOLATION`，导致 Antigravity 与 Gemini CLI 权限一并封禁（付费 Ultra 账号同样会被封）。如需跨工具调用，请使用按量计费的 Gemini API。
2. **远离灰产 Bug 价与第三方代管号**：不要使用抓包改数据的低价内购或第三方渠道（如 Jio）代管号。低价内购已有大批账号被清退并连带取消原订阅；第三方代管号常无法使用最新模型且会占用官方订阅位。
3. **固定节点减少跨国跳变**：日常尽量固定使用美国或日本节点。若正常个人账号因网络波动被误封，在申诉入口**使用中文如实说明个人正常使用情况与网络原因**即可提交人工申诉。
