<p align="center">
  <img src="./assets/readme/hero.svg" width="100%"
       alt="antigravity-setup — Google Antigravity 环境体检与全自动安装配置">
</p>

<p align="center">
  <a href="https://github.com/jimmypeng-ai/antigravity-setup/releases"><img src="https://img.shields.io/github/v/release/jimmypeng-ai/antigravity-setup?style=flat-square&color=0EA5E9" alt="Release"></a>
  <a href="https://skills.sh/jimmypeng-ai/antigravity-setup/antigravity-setup"><img src="https://img.shields.io/badge/skills.sh-indexed-111827?style=flat-square" alt="skills.sh"></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-10B981?style=flat-square" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B%20stdlib%20only-3B82F6?style=flat-square" alt="Python 3.10+ stdlib only">
  <img src="https://img.shields.io/badge/platform-macOS%20%7C%20Windows%20%7C%20Linux-64748B?style=flat-square" alt="Platforms">
</p>

# Antigravity Setup

**简体中文** | [English](./README.en.md)

面向 **Google Antigravity** 的开源环境预检脚本与 Agent Skill。既支持**还没装好任何 AI Agent 时单行直接跑本地体检**，也支持安装为 Agent Skill 后跑通从环境检测、Google 服务条款改区、登录验证排障到 Google AI Pro / Ultra 订阅核查的完整状态机。

全程走官方合规路径：**只读预检、不修改系统网络配置、不做 OAuth 反代、不碰改包补丁**，只在需要人工操作（账号登录、确认提交改区表单、绑卡结账）时停在对应官方页面。

---

## 方式 A：还没装好 Agent？30 秒单行本地体检（零依赖）

如果你正卡在 `FAILED_PRECONDITION (code 400): User location is not supported`、`Verify your account` 或客户端无法登录，且电脑上还没有可用的 Coding Agent，可以直接用系统自带的 Python 3 跑一遍只读预检：

```bash
curl -fsSL https://raw.githubusercontent.com/jimmypeng-ai/antigravity-setup/main/scripts/preflight.py | python3 - --redact
```

如果你想先看源码再运行（推荐对安全敏感的环境）：

```bash
curl -fsSLO https://raw.githubusercontent.com/jimmypeng-ai/antigravity-setup/main/scripts/preflight.py
less preflight.py
python3 preflight.py --redact
```

> 可选参数：`--redact`（对公网 IP 和本地家目录路径脱敏，方便直接贴进 Issue 或社区求助）、`--lang en`（输出英文报告）、`--json`（输出结构化 JSON）。Windows 无 `python3` 命令时改为 `py -3 preflight.py --redact`。

真实 macOS arm64 脱敏运行输出示例（一次查出 IPv4/IPv6 双栈出口不一致、TUN 路由、客户端位置、自定义接口环境变量和会话缓存路径）：

<p align="center">
  <img src="./assets/readme/demo-preflight.png" width="100%"
       alt="antigravity-setup preflight.py 真实脱敏终端运行输出示例">
</p>

---

## 方式 B：安装为 Agent Skill（全自动端到端状态机）

如果你已在使用 Claude Code、Cursor、Codex、Gemini CLI 或其他支持 Agent Skills 的宿主，安装后可把「本地预检 + 浏览器查条款地区 + 预填改区表单 + 查 Google One 订阅状态」串成完整流程。Skill 本身不需要额外 API Key。

### 1. 让 Agent 自动安装

直接把下面这句话发给你的 Agent：

```text
请帮我安装这个 Skill：https://github.com/jimmypeng-ai/antigravity-setup
```

### 2. 使用 Skills CLI 安装

```bash
npx skills add jimmypeng-ai/antigravity-setup
```

> `npx` 仅用于可选的命令安装，并非本 Skill 的运行依赖。没有 Node.js 时也可以直接 `git clone` 到你的 Skills 目录（例如 `~/.agents/skills/antigravity-setup`）。

### 常用触发说法

安装后用自然语言提问，或直接输入 `/antigravity-setup`：

- 「帮我从零检测并配置 Google Antigravity 环境」
- 「Antigravity 登录报错 `User location is not supported`，帮我排查」
- 「帮我检查 Google 账号服务条款地区，不在支持区的话帮我准备改区表单」
- 「Antigravity 弹出 `Verify your account` 国际短信验证怎么办」

---

## 覆盖的高频报错与排障场景

| 报错或卡点 | 常见根因 | 本项目怎么帮你处理 |
| :--- | :--- | :--- |
| `FAILED_PRECONDITION (code 400): User location is not supported` | 出口 IP 在未开放地区、**IPv6 泄露到未开放地区或与 IPv4 地区不一致**、未开启 TUN 导致后台 `language_server` 绕过代理、或 Google 服务条款地区未迁移 | `preflight.py` 一次性检测 IPv4 / IPv6 双栈出口、TUN 虚拟网卡路由及环境变量覆盖；Skill 自动读取条款地区并预填官方地区关联表单（停在提交前等你确认） |
| `Verify your account`（要求向美国短码发国际短信） | 新号或刚改区账号首次登录触发验证，`+86` 手机号无法发送国际短码 | 引导走两条官方合规通道：通过官方 Google App（Google Lens）扫码确认，或通过 Google Cloud Shell 触发网页同源验证 |
| 更新或切换节点后陷入登录循环 / 400 报错 | 残留过期的 `ANTIGRAVITY_ENDPOINT` / `CLOUDCODE_API_ENDPOINT` 环境变量或旧会话缓存 | `preflight.py` 自动扫描相关环境变量覆盖（代理 URL 凭证自动脱敏），并列出本机存在的会话目录供按需清理 |
| 重复开通订阅或误触 Google Cloud 绑卡试用 | 未先核对现有 Google One 套餐，或盲目点进 Cloud 免费试用页 | 读取到已开通 Google AI Pro / Ultra 时直接短路收尾；每月开发者云赠金默认严格 opt-in，绝不未经要求自动打开 Cloud Billing 绑卡页 |
| 担心账号触发 `403 TOS_VIOLATION` 封禁 | 使用第三方 OAuth 反代桥接、低价灰产代充或修改客户端二进制补丁 | 全流程坚持官方客户端与官方页面，并在收尾提示三条防封基线 |

---

## 工作流与机制

<p align="center">
  <img src="./assets/readme/workflow.svg" width="100%"
       alt="antigravity-setup 五步端到端工作流：本地只读诊断、浏览器自动查、一次性报清单、登录拦截排障、订阅与赠金">
</p>

与零散图文教程相比，项目把可确定的检查全部脚本化，再由状态机自动推进到第一个真实人工卡点：

- **确定性本地预检（`scripts/preflight.py`）**：零第三方依赖（仅 Python 3 标准库），一次输出结构化 JSON 或脱敏 Markdown（系统、IPv4/IPv6 双栈出口、TUN 路由、客户端位置、环境变量覆盖、本地会话目录与浏览器引擎），自动区分「终端沙盒无网」与「代理未通」。
- **可读 DOM 优先判定登录态**：在 `ego-browser`、Chrome DevTools MCP 或宿主内置浏览器中真实读取页面 DOM，未登录才停在登录页提示，已登录且已订阅则直接短路收尾。
- **双引擎浏览器适配（没有 `ego-browser` 也能跑通）**：
  - **已装 `ego-browser`**：运行 `scripts/ego_probe.mjs` 一次读完服务条款地区、Google One 套餐与付款资料状态。
  - **未装 `ego-browser`（默认路径）**：通过 Chrome DevTools MCP 或宿主内置 `browser` 子 Agent 核查条款与套餐；遇到会被内置浏览器拦截的 `payments.google.com` 或结账页时，通过白名单脚本 `scripts/open_url.py` 在系统默认浏览器拉起。
  - **纯 CLI 宿主**：运行 `scripts/preflight.py` 并通过 `scripts/open_url.py` 逐步拉起官方页面推进。

---

## 兼容性、隐私与数据边界

| 项目 | 说明 |
| :--- | :--- |
| **支持平台** | macOS 已完成端到端实测（含 `ego-browser` 与无 `ego-browser` 双路径）；Windows 与 Linux 已内置跨平台 Python 3 标准库脚本，欢迎在 [Issues](https://github.com/jimmypeng-ai/antigravity-setup/issues) 贴 `--redact` 实测反馈 |
| **本地依赖** | Python 3.10+ 标准库（`scripts/preflight.py`、`scripts/open_url.py`）与系统只读网络命令，无需 `pip` / `npm` 运行时依赖 |
| **凭据与隐私** | 不收集密码、Cookie 或银行卡信息；代理环境变量如含 `user:pass@` 会自动脱敏；`--redact` 会隐藏公网 IP 后段与家目录路径 |
| **外部请求范围** | 本地预检仅请求 `https://ipinfo.io/json`（IPv4）与 `https://v6.ipinfo.io/json`（IPv6）；浏览器与 `open_url.py` 仅允许访问白名单内的官方域名（`antigravity.google`、`policies.google.com`、`one.google.com`、`payments.google.com`、`myaccount.google.com`、`console.cloud.google.com`、`developers.google.com`、`me.developers.google.com`、`accounts.google.com`） |
| **适用边界** | 不用于日常代码开发、代理客户端进阶分流规则编写，也不提供任何 OAuth 反代或灰产代充方案 |

---

## 目录结构与本地测试

```text
antigravity-setup/
├── README.md
├── README.en.md
├── SKILL.md
├── LICENSE
├── scripts/
│   ├── preflight.py       # 跨平台只读环境预检（IPv4/IPv6、TUN、环境变量、缓存路径）
│   ├── open_url.py        # 官方白名单 URL 系统浏览器安全拉起
│   └── ego_probe.mjs      # ego-browser 状态机探测脚本
├── tests/
│   └── test_preflight.py  # 预检、双栈检测、脱敏与白名单单元测试
├── assets/readme/
│   ├── hero.svg
│   ├── hero-en.svg
│   ├── workflow.svg
│   ├── demo-preflight.png
│   └── social-preview.png
└── references/
    ├── account-and-region.md
    ├── login-troubleshooting.md
    └── subscription-and-safety.md
```

运行本地单元测试与脱敏预检：

```bash
python3 -m unittest discover -s tests -v
python3 scripts/preflight.py --redact
```

---

## 反馈与贡献

- 遇到新的报错形式、Google 页面文案变动，或在 **Windows / Linux** 上跑过 `python3 scripts/preflight.py --redact`：欢迎提交 [Issue](https://github.com/jimmypeng-ai/antigravity-setup/issues) 或前往 [Discussions](https://github.com/jimmypeng-ai/antigravity-setup/discussions) 交流。
- 提交日志前请优先加 `--redact`，切勿粘贴任何密码、Cookie、验证码或支付信息。

本项目为独立社区开源项目，与 Google 无隶属或背书关系，基于 [MIT License](./LICENSE) 开源。
