<p align="center">
  <img src="./assets/readme/hero.svg" width="100%"
       alt="4u-antigravity-setup — Google Antigravity 全自动安装、地区合规、登录排障与订阅配置 Agent Skill">
</p>

# 4u Antigravity Setup

**简体中文** | [English](./README.en.md)

Agent Skill for Google Antigravity setup, environment checks, and sign-in troubleshooting.

一个面向 AI Coding Agent 的 **Google Antigravity 端到端安装与环境配置 Skill**。它会自动检查你的本地出口 IP、TUN 虚拟网卡、桌面客户端安装位置、Google 服务条款地区与 Google AI 订阅状态，一次性输出明确结果，并只在真正需要人工操作（账号登录、确认提交改区表单、绑卡付款）时停在对应页面。

---

## 你会得到什么

- **一次性全量诊断清单**：直接标出每项是 `✅ 已满足` 还是 `❌ 需修改`，无需自己翻文档或写排查命令。
- **自动避坑的账号改区协助**：在改区前自动核查旧地区 Google One 订阅（防清空），并预填官方地区关联表单停在提交按钮前等你确认。
- **常见登录拦截直达通道**：覆盖 `User location is not supported` 与 `+86` 手机号无法发送国际短信的 `Verify your account` 拦截。
- **订阅与开发者赠金衔接**：自动识别已开通的 Google AI Pro / Ultra 套餐（避免重复购买），并引导激活每月官方云额度赠金（Pro \$10 / Ultra \$40–\$100）。

---

## 安装

Skill 本身无需填写额外的 API Key；执行检查仍需要宿主提供命令行与受支持的浏览器工具。提供两种安装方式：

### 1. 让 Agent 自动安装（推荐）

直接把下面这句话发给你的 Agent：

```text
请帮我安装这个 Skill：https://github.com/4u-jimmy/4u-antigravity-setup
```

### 2. 使用命令安装

```bash
npx skills add 4u-jimmy/4u-antigravity-setup
```

> 若本机未安装 Node.js（`npx` 仅用于可选的命令安装，并非本 Skill 的运行依赖），也可以直接手动克隆到你的 Agent Skills 目录（例如 `~/.agents/skills/antigravity-setup`）。

---

## 如何触发

安装后无需记复杂命令，直接用自然语言提问，或使用 `/antigravity-setup`：

- 「帮我从零检测并配置 Google Antigravity 环境」
- 「Antigravity 登录报错 `User location is not supported`，帮我排查」
- 「帮我检查 Google 账号服务条款地区，不在美区的话帮我准备改区表单」
- 「Antigravity 弹出 `Verify your account` 国际短信验证怎么办」

---

## 工作流与机制

<p align="center">
  <img src="./assets/readme/workflow.svg" width="100%"
       alt="4u-antigravity-setup 五步端到端工作流：本地只读诊断、浏览器自动查、一次性报清单、登录拦截排障、订阅与赠金">
</p>

与传统图文教程相比，本 Skill 将重复检测脚本化，并通过状态机自动推进到当前第一个人工卡点：

- **确定性本地预检脚本（`scripts/preflight.py`）**：零第三方依赖（仅用 Python 3 标准库），一次输出结构化 JSON（系统、出口 IP、TUN 路由、客户端目录、浏览器引擎），自动区分「终端沙盒无网」与「代理未通」。
- **登录态优先**：检测到浏览器未登录或触发 Google 身份重验证时，立即停在登录页并引导登录，避免先输出一堆无效报错。
- **双引擎浏览器适配（没有 `ego-browser` 也能跑通）**：
  - **已装 `ego-browser`**：直接运行 `scripts/ego_probe.mjs` 一次读完服务条款地区、Google One 套餐、付款资料与开发者赠金状态。
  - **未装 `ego-browser`（默认路径）**：使用宿主内置 `browser` 子 Agent 查完服务条款地区、Google One 全档位套餐与 `me.developers.google.com/benefits` 赠金页；遇到会被内置浏览器拦截的 `payments.google.com` 或支付结账页时，通过白名单脚本 `scripts/open_url.py` 直接在用户本机日常浏览器拉起对应页面。
  - **纯 CLI 宿主**：同样可运行 `scripts/preflight.py` 并通过 `scripts/open_url.py` 逐步拉起官方页面推进闭环。

---

## 兼容性、依赖与数据边界

| 项目 | 说明 |
| :--- | :--- |
| **支持平台** | macOS 已完成端到端实测（含 `ego-browser` 与无 `ego-browser` 双路径）；Windows 与 Linux 已内置跨平台 Python 3 标准库脚本，待更多实机验证 |
| **本地依赖** | Python 3.10+ 标准库（`scripts/preflight.py`、`scripts/open_url.py`）与系统自带只读网络命令，无需额外 `pip` / `npm` 运行时依赖 |
| **浏览器能力** | 有 `ego-browser` 时全自动覆盖全部页面；无 `ego-browser` 时依赖宿主内置 `browser` 子 Agent + 系统默认浏览器兜底支付页；纯 CLI 宿主通过 `open_url.py` 配合系统浏览器使用 |
| **配置与密钥** | Skill 不要求提交密码、Cookie 或银行卡明文；账号登录、改区提交、付款与绑定结算账号均在官方页面由用户完成 |
| **数据去向** | 本地预检仅请求 `https://ipinfo.io/json`；浏览器核查与 `open_url.py` 仅允许访问白名单内的官方域名（`antigravity.google`、`policies.google.com`、`one.google.com`、`payments.google.com`、`myaccount.google.com`、`console.cloud.google.com`、`developers.google.com`、`me.developers.google.com`、`accounts.google.com`） |

---

## 适用边界

- **适用**：安装与启动 Google Antigravity、排查地区/TUN/登录验证报错、核查或申请 Google 账号改区、开通 Google AI Pro / Ultra 订阅与激活每月开发者赠金（`me.developers.google.com/benefits`）。
- **不适用**：日常代码开发、与 Antigravity 无关的代理软件进阶规则编写、普通 Google 账号日常使用咨询，或任何违规反代 OAuth / 低价灰产代充操作。

---

## 本地校验与测试

本仓库目录结构如下：

```text
4u-antigravity-setup/
├── README.md
├── README.en.md
├── SKILL.md
├── LICENSE
├── .gitignore
├── scripts/
│   ├── preflight.py       # 跨平台只读环境预检（JSON / Markdown）
│   ├── open_url.py        # 官方白名单 URL 系统浏览器安全拉起
│   └── ego_probe.mjs      # ego-browser 状态机探测脚本
├── tests/
│   └── test_preflight.py  # 预检与白名单单元测试
├── assets/readme/
│   ├── hero.svg
│   └── workflow.svg
└── references/
    ├── account-and-region.md
    ├── login-troubleshooting.md
    └── subscription-and-safety.md
```

运行本地单元测试与只读预检：

```bash
python3 -m unittest discover -s tests -v
python3 scripts/preflight.py
```

使用 `oil-skill-creator` 运行公开校验：

```bash
python3 /path/to/oil-skill-creator/scripts/validate_skill.py . --public --strict
```

---

## License

本项目基于 [MIT License](./LICENSE) 开源。
