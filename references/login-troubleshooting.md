# 登录报错与验证拦截排障

## 1. `FAILED_PRECONDITION (code 400): User location is not supported for the API use.`

**报错表现**：登录或发送对话时返回 `HTTP 400 Bad Request` / `FAILED_PRECONDITION`，提示 `User location is not supported for the API use.`。

**排查顺序**：
1. **检查 IPv4 / IPv6 双栈出口**：运行 `python3 scripts/preflight.py`，确认 IPv4 出口不在 `CN`、`HK`、`MO`、`RU` 等未开放地区（避开香港节点）；同时检查 **IPv6 是否泄露至未开放地区或与 IPv4 地区不一致**。
   - 若 IPv6 泄露或地区漂移：在代理客户端中将 IPv6 流量纳入代理或关闭系统 IPv6；Linux / VPS 环境可在 `/etc/gai.conf` 中提高 IPv4 优先级（`precedence ::ffff:0:0/96 100`）。
2. **开启 TUN 模式**：Antigravity 的后台服务进程（`language_server` / `Antigravity Helper`）可能忽略终端 `HTTP_PROXY` / `HTTPS_PROXY` 环境变量。需在代理客户端中开启 **TUN 模式（虚拟网卡）**，或按进程规则将 `Antigravity` 路由至美国/日本节点。
3. **排查自定义接口环境变量与残留会话缓存**：
   - 检查是否残留过期的 `ANTIGRAVITY_ENDPOINT`、`CLOUDCODE_API_ENDPOINT` 或 `GEMINI_API_BASE_URL` 环境变量覆盖；
   - 切换节点或开启 TUN 后，完全退出 Antigravity 并重开；若仍陷入旧态循环，可按需备份后清理本地会话目录（macOS：`~/.gemini`、`~/Library/Application Support/Antigravity`；Linux：`~/.gemini`、`~/.config/Antigravity`；Windows：`%USERPROFILE%\.gemini`、`%APPDATA%\Antigravity`）。

## 2. `Verify your account` 国际短信拦截

**报错表现**：新注册或刚改区的账号首次登录 Antigravity 时，弹出 `Verify your account`，要求扫描二维码并向美国短码发送国际短信（国内 `+86` 手机号无法完成发送）。

提供以下两套合规解法，请用户任选其一操作：

### 解法 A：通过官方 Google App 扫码确认
1. 在浏览器打开 `https://myaccount.google.com/connections`，找到并移除旧的 **Google Antigravity** 授权记录。
2. 在手机上安装并登录同一 Google 账号的官方 **Google App**（彩色 G 图标）。
3. 打开 Google App 搜索框旁的相机图标（**Google Lens**），扫描电脑屏幕上的验证二维码，在 App 内完成身份确认。

### 解法 B：通过 Google Cloud Shell 网页接码
1. 在浏览器使用同一 Google 账号登录 Google Cloud 控制台（`https://console.cloud.google.com`）。
2. 点击页面右上角的 **Activate Cloud Shell** 图标触发同源安全验证。
3. 网页端在已开启两步验证的情况下，通常允许使用 `+86` 手机号接收短信验证码。
4. 网页端验证通过后，**完全退出** Antigravity 桌面端并重新打开登录。
