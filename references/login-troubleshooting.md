# 登录报错与验证拦截排障

## 1. `User location is not supported for the API use.`

**报错表现**：登录或发送对话时返回 `HTTP 400 Bad Request` / `FAILED_PRECONDITION`，提示 `User location is not supported for the API use.`。

**排查顺序**：
1. **检查出口 IP**：通过 `ipinfo.io` 确认当前公网出口不是 `CN`、`HK`、`MO` 等未开放地区（注意避开香港节点）。
2. **开启 TUN 模式**：Antigravity 的后台服务进程（`language_server` / `Antigravity Helper`）可能不读取系统浏览器 HTTP 代理设置。需在代理客户端（如 Clash Verge、Surge、Shadowrocket 等）中开启 **TUN 模式（虚拟网卡）**，或在扩展脚本中匹配 `Antigravity` 进程路径强制走美国/日本节点。
3. **重启客户端**：切换节点或开启 TUN 后，完全退出并重启 Antigravity 以清除旧连接缓存。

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
