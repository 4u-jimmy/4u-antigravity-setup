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

与传统图文教程相比，本 Skill 把可自动化的检测全部交给 Agent 执行：

- **登录态优先**：检测到浏览器未登录或触发 Google 身份重验证时，立即停在登录页并引导登录，避免先输出一堆无效报错。
- **按浏览器能力自动分流**：本机装有 `ego-browser` 时优先复用已登录会话并自动读取 `payments.google.com`；未安装时依赖 Antigravity 内置 `browser` 子 Agent，且主动避开会被安全策略拦截的支付页域名。
- **沙盒断网防误判**：区分「终端沙盒无网」与「代理未通」，结合虚拟网卡路由与浏览器实测综合判定。

---

## 兼容性、依赖与数据边界

| 项目 | 说明 |
| :--- | :--- |
| **支持平台** | 项目已报告完成 macOS 端到端实测；Windows 检测待实机验证；Linux 为实验性支持，部分命令与应用路径仍需适配 |
| **本地依赖** | 仅使用系统自带只读命令（`uname`、`curl`、`netstat`、`ls` / PowerShell `Get-NetAdapter` 等），无需额外运行时 |
| **浏览器能力** | 优先使用 `ego-browser`；未安装时依赖 Antigravity 内置 `browser` 子 Agent。其他宿主需适配与验证。不支持直接读取用户日常外部 Chrome 会话（可直接截图提供） |
| **配置与密钥** | Skill 不要求提交密码、Cookie 或银行卡明文；账号登录与付款在官方页面由用户操作。宿主 Agent 和浏览器工具的数据处理取决于各自设置与政策 |
| **数据去向** | 本地网络检测仅请求 `https://ipinfo.io/json` 获取出口地区；浏览器核查仅访问 Google 官方域名（`policies.google.com`、`one.google.com`、`payments.google.com`、`myaccount.google.com`、`console.cloud.google.com`、`antigravity.google`） |

---

## 适用边界

- **适用**：安装与启动 Google Antigravity、排查地区/TUN/登录验证报错、核查或申请 Google 账号改区、选择 Google AI 订阅档位与领取开发者赠金。
- **不适用**：日常代码开发、与 Antigravity 无关的代理软件进阶规则编写、普通 Google 账号日常使用咨询，或任何违规反代 OAuth / 低价灰产代充操作。

---

## 本地校验与排查

本仓库目录结构如下：

```text
4u-antigravity-setup/
├── README.md
├── SKILL.md
├── LICENSE
├── .gitignore
├── assets/readme/
│   ├── hero.svg
│   └── workflow.svg
└── references/
    ├── account-and-region.md
    ├── login-troubleshooting.md
    └── subscription-and-safety.md
```

如在修改后需要做结构与发布校验，可使用 `oil-skill-creator` 提供的校验脚本：

```bash
python3 /path/to/oil-skill-creator/scripts/validate_skill.py . --public --strict
```

---

## License

本项目基于 [MIT License](./LICENSE) 开源。
