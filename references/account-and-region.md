# 账号门槛、两层地区与改区指南

## 1. 账号基础要求

- **年龄要求**：Google 账号必须年满 18 岁。
- **账号类型**：
  - **个人 Gmail**：最省心，推荐优先使用。
  - **Google Workspace（企业/教育账号）**：需要工作区管理员在后台开启 `Gemini Enterprise` 权限后才能登录 Antigravity。

## 2. 分清两层地区设置

Antigravity 登录时会同时校验「账号资格」「服务条款归属国家」与「当前访问网络 IP」。

| 地区类型 | 查看/设置入口 | 实际作用 |
| :--- | :--- | :--- |
| **Google 服务条款地区** | `https://policies.google.com/terms`（页面顶部「国家/地区版本」） | **决定账号能否使用 Antigravity** |
| **Google 付款资料地区** | `https://payments.google.com` | **决定订阅扣款币种与账单地址** |

> [!WARNING]
> 只修改 `payments.google.com` 的付款资料地区，**不会**自动改变服务条款归属国家。必须核对 `policies.google.com/terms` 顶部的国家版本。

## 3. 非支持区改区流程与避坑

### 改区前必查：旧订阅清空风险
如果账号在旧地区还有**未到期的 Google One 订阅**，不要直接强行申请改区，否则剩余订阅时长可能被直接清空且不予退款。
- **安全做法**：临近到期时，先在 Google 账号服务管理页取消并删除旧服务，再切换地区并新建目标国家的付款资料。

### 提交改区申请
1. 挂上稳定的**美国（或日本）代理节点**，并确认代理开启了 TUN 模式。
2. 打开官方地区关联申请表单：`https://policies.google.com/country-association-form`。
3. 申请目标国家选择 **United States（美国）** 或 **Japan（日本）**。
4. 理由选择「其他原因（Other）」，附上英文说明（由 Agent 按下方模板生成并微调，避免千篇一律）。
5. 提交后通常 **1–2 小时**出审核结果。审核通过后，重新打开 `https://policies.google.com/terms` 确认顶部地区已变更为目标国家。

### 英文申请理由参考模板（Agent 可按用户情况改写）
> I am a software developer and would like to update my Google account country association to the United States in order to access Google Antigravity and Gemini 4 developer tools for my daily coding and research workflows. My current residence and network access align with this request. Thank you.
