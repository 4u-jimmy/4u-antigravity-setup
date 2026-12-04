<p align="center">
  <img src="./assets/readme/hero-en.svg" width="100%"
       alt="antigravity-setup — Google Antigravity preflight diagnostics and setup Agent Skill">
</p>

<p align="center">
  <a href="https://github.com/jimmypeng-ai/antigravity-setup/releases"><img src="https://img.shields.io/github/v/release/jimmypeng-ai/antigravity-setup?style=flat-square&color=0EA5E9" alt="Release"></a>
  <a href="https://skills.sh/jimmypeng-ai/antigravity-setup/antigravity-setup"><img src="https://img.shields.io/badge/skills.sh-indexed-111827?style=flat-square" alt="skills.sh"></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-10B981?style=flat-square" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B%20stdlib%20only-3B82F6?style=flat-square" alt="Python 3.10+ stdlib only">
  <img src="https://img.shields.io/badge/platform-macOS%20%7C%20Windows%20%7C%20Linux-64748B?style=flat-square" alt="Platforms">
</p>

# Antigravity Setup

[简体中文](./README.md) | **English**

An open-source **read-only preflight CLI & Agent Skill** for **Google Antigravity** installation, environment diagnostics, and sign-in troubleshooting.

- **No AI agent required for local diagnostics:** run `scripts/preflight.py` directly with Python 3 to check IPv4/IPv6 dual-stack egress, TUN routes, app installation, custom endpoint env overrides, and local session cache paths in under 30 seconds.
- **Full end-to-end Agent Skill:** install into Claude Code, Cursor, Codex, Gemini CLI, or compatible hosts to inspect Google Terms region, prepare official region-association forms, troubleshoot sign-in blocks, and verify existing Google AI Pro / Ultra plans.
- **Official-path only:** read-only local checks, zero system modifications, no OAuth reverse proxies, no binary patchers. Sign-in, form submission, verification, and payments stay user actions on official Google pages.

---

## Option A: 30-Second Standalone Preflight (No Agent Required)

Stuck on `FAILED_PRECONDITION (code 400): User location is not supported` or `Verify your account` before you even have an agent running? Run the read-only Python 3 standard-library check directly:

```bash
curl -fsSL https://raw.githubusercontent.com/jimmypeng-ai/antigravity-setup/main/scripts/preflight.py | python3 - --lang en --redact
```

Prefer inspecting the script before running it?

```bash
curl -fsSLO https://raw.githubusercontent.com/jimmypeng-ai/antigravity-setup/main/scripts/preflight.py
less preflight.py
python3 preflight.py --lang en --redact
```

> Flags: `--lang en` (English output, default `zh`), `--redact` (masks public IP addresses and replaces `$HOME` with `~` for safe sharing in issues/forums), `--json` (structured output for automation). On Windows without `python3`, run `py -3 preflight.py --lang en --redact`.

Real redacted output captured on macOS arm64 (highlighting an IPv4 vs. IPv6 country mismatch caught automatically):

<p align="center">
  <img src="./assets/readme/demo-preflight.png" width="100%"
       alt="Real redacted terminal output of antigravity-setup preflight.py on macOS arm64">
</p>

---

## Option B: Install as an Agent Skill (Guided End-to-End Workflow)

The skill requires no extra API key.

### 1. Ask your agent to install it

```text
Install this skill: https://github.com/jimmypeng-ai/antigravity-setup
```

### 2. Install via the Skills CLI

```bash
npx skills add jimmypeng-ai/antigravity-setup
```

> Node.js / `npx` is only needed for this optional install command, not at runtime. You can also clone this repository directly into your agent's skills directory (for example `~/.agents/skills/antigravity-setup`).

### Example prompts

```text
Check my environment before I install Google Antigravity.
```

```text
Antigravity says "FAILED_PRECONDITION: User location is not supported". Help me investigate.
```

```text
Run antigravity-setup and report which setup requirements need attention.
```

---

## Common Issues Covered

| Symptom / Error | Frequent Root Causes | How `antigravity-setup` Helps |
| :--- | :--- | :--- |
| `FAILED_PRECONDITION (code 400): User location is not supported` | Unsupported IPv4 region, **IPv6 egress leaking to an unsupported country or differing from IPv4**, missing TUN route so background `language_server` bypasses proxy, or unsupported Google Terms region | `preflight.py` checks IPv4 + IPv6 dual-stack egress, TUN routes, and env overrides in one pass; the Skill checks `policies.google.com/terms` and prepares the official country-association form (pausing before submit) |
| `Verify your account` (SMS / QR loop) | Fresh or recently migrated Google account blocked on international SMS short-code verification | Walks through two official paths: removing stale OAuth bindings at `myaccount.google.com/connections` + verifying via Google App / Google Lens, or verifying in Google Cloud Shell |
| Sign-in loops or unexpected 400/403 API errors | Stale `ANTIGRAVITY_ENDPOINT` / `CLOUDCODE_API_ENDPOINT` env overrides or outdated local session caches | Detects endpoint overrides (redacting proxy URL credentials) and lists existing local cache paths (`~/.gemini`, Antigravity config/app-support dirs) without deleting anything |
| Avoiding accidental double-billing or Cloud trials | Checking subscription pages blindly or opening Google Cloud Billing without realizing it is optional | Short-circuits immediately when Google AI Pro / Ultra is already active; monthly developer credits (`me.developers.google.com/benefits`) are strictly opt-in |
| Avoiding `403 TOS_VIOLATION` account bans | OAuth token proxies, third-party bridges, or client binary patchers | Keeps every step on official clients and official Google domains with explicit safety guardrails |

---

## Workflow Architecture

1. **Deterministic local preflight (`scripts/preflight.py`):** Python 3 stdlib only — reports OS, IPv4 egress, IPv6 egress & dual-stack mismatch, TUN routes/adapters, desktop app path, endpoint/proxy env overrides, existing local cache directories, and available browser tooling. Distinguishes sandboxed DNS from unsupported network regions.
2. **Dual-engine browser state machine:**
   - **With `ego-browser`:** runs `scripts/ego_probe.mjs` to inspect login state, Google Terms region, Google One plan, and Payments profile in one pass.
   - **Without `ego-browser` (default):** uses Chrome DevTools MCP or the host's built-in `browser` sub-agent to read DOM login state, `policies.google.com/terms`, and `one.google.com`; launches allowlisted payment/checkout pages in the user's system browser via `scripts/open_url.py` when built-in browsers block payment domains.
   - **CLI-only hosts:** runs `scripts/preflight.py` and opens each allowlisted official page step-by-step via `scripts/open_url.py`.
3. **Human-in-the-loop gates:** automatically stops whenever sign-in, verification, region-form submission, or checkout requires human action.

---

## Requirements, Privacy, and Validation Status

| Item | Details |
| :--- | :--- |
| **Local runtime** | Python 3.10+ standard library only (`scripts/preflight.py`, `scripts/open_url.py`). Unit tests pass via `python3 -m unittest discover -s tests -v`. |
| **Platform status** | **macOS:** end-to-end verified on both `ego-browser` and non-`ego-browser` paths. **Windows / Linux:** cross-platform Python preflight & URL opener included; real-device reports welcome in [Issues](https://github.com/jimmypeng-ai/antigravity-setup/issues). |
| **Privacy & redaction** | Never asks for passwords, cookies, or payment details. Embedded `user:pass@` proxy credentials are automatically stripped. `--redact` masks public IP addresses and replaces `$HOME` with `~`. |
| **Network scope** | Local preflight only queries `https://ipinfo.io/json` and `https://v6.ipinfo.io/json`. Browser automation and `open_url.py` enforce a strict allowlist of official Google/Antigravity HTTPS hosts. |
| **License** | [MIT](./LICENSE) |

Availability and eligibility are determined by Google; this tool does not guarantee account approval, verification outcomes, or subscription benefits.

---

## Feedback & Contributing

- Found a broken check, a changed Google page, or tested on **Windows / Linux**? Open an [Issue](https://github.com/jimmypeng-ai/antigravity-setup/issues) or post in [Discussions](https://github.com/jimmypeng-ai/antigravity-setup/discussions).
- Run `python3 scripts/preflight.py --lang en --redact` when attaching logs, and never share passwords, session cookies, payment details, or verification codes.

This is an independent community project and is not affiliated with or endorsed by Google. Google Antigravity and other product names belong to their respective owners.
