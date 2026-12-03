# 订阅档位、绑卡、开发者赠金与防封红线

## 1. Google AI 订阅档位对比（美区官方实测）

官方全档位套餐入口：`https://one.google.com/about/google-ai-plans/`（注意：未登录访问 `/plans` 可能隐藏 Ultra 档位，优先使用 `/about/google-ai-plans/`）。

| 档位 | 美区参考价 | 存储空间 | Antigravity 额度 | 每月开发者云赠金 | 适用人群 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Free** | \$0 | 15 GB | 基础免费额度 | 无 | 体验界面、轻度任务 |
| **Google AI Plus** | \$4.99/月 | 400 GB / 2 TB | Limited（受限） | 无 | 轻度日常 |
| **Google AI Pro** | \$19.99/月（年付 \$199.99） | 5 TB | Expanded（主力） | **\$10/月** | 大多数个人开发者主力 |
| **Google AI Ultra 5x** | \$99.99/月 | 20 TB | Higher | **\$40/月** | 高频工程与多 Agent 协作 |
| **Google AI Ultra 20x** | \$199.99/月 | 30 TB | Highest | **\$100/月** | 重度并发与长时任务 |

> 注：原独立的 Google Developer Program Premium / Enterprise 订阅已停止新购与续费，目前统一通过 **Google AI Pro / Ultra** 解锁。

## 2. 合规绑卡与免税州配置

无需购买高手续费虚拟卡或使用第三方代充：
1. 打开付款资料设置页：`https://payments.google.com/gp/w/home/settings`，确认或新建目标国家付款资料（推荐美国免税州如俄勒冈 Oregon，或日本）。
2. 前往 `https://one.google.com/about/google-ai-plans/` 选择 **Google AI Pro** 或 **Ultra**。
3. 绑定国内正规银行发行的 **Visa 或 Mastercard 双币信用卡**完成扣款（不支持纯银联卡）。

## 3. 激活每月开发者赠金（Pro \$10 / Ultra \$40–\$100）

开通 Pro 或 Ultra 后，按以下顺序激活每月 GenAI & Google Cloud 开发者赠金（未加入前的月份**不补发**，建议订阅完立即操作）：

1. **加入 Google Developer Program**：访问 `https://me.developers.google.com/u/me` 创建并激活开发者档案。
2. **前往我的权益页领取**：访问 `https://me.developers.google.com/benefits`，找到每月 Google Cloud / GenAI credits 权益卡片。
3. **绑定结算账号并开启自动领取**：在卡片中选择你的 Google Cloud Billing 结算账号，**勾选 `Always use this billing account`**（勾选后后续每月会在首次领取日自动到账，无需每月手动点领）。
4. **若显示兑换码而非下拉框**：复制权益页中的 Promo Code，前往 `https://console.cloud.google.com/billing/redeem` 兑换（需具备 `billing.accounts.redeemPromotion` 权限；赠金有效期为发放后 1 年）。

## 4. 三条防封号红线与误封申诉

1. **严禁反代 OAuth 登录态给其他工具**：将 Antigravity 的登录态反代或桥接进其他第三方编程客户端，极易触发 `403 TOS_VIOLATION`，导致 Antigravity 与 Gemini CLI 权限一并封禁（付费 Ultra 账号同样会被封）。如需跨工具调用，请使用按量计费的 Gemini API。
2. **远离灰产 Bug 价与第三方代管号**：不要使用抓包改数据的低价内购或第三方渠道代管号，极易被清退并连带取消原订阅。
3. **固定节点减少跨国跳变**：日常固定使用美国或日本节点。若正常个人账号因网络波动被误封，在申诉入口**使用中文如实说明个人正常使用情况与网络原因**即可提交人工申诉。
