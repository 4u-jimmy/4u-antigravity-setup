#!/usr/bin/env python3
"""Cross-platform read-only preflight diagnostics for Google Antigravity setup.

Uses Python 3 standard library only. Never modifies user files or system settings.
Outputs structured JSON (--json) or a concise human-readable checklist (--lang zh|en).
"""

from __future__ import annotations

import argparse
import copy
import ipaddress
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

VERSION = "0.3.0"
UNSUPPORTED_REGIONS = {"CN", "HK", "MO", "RU", "BY", "KP", "IR", "SY", "CU"}
PREFERRED_REGIONS = {"US", "JP", "SG", "GB", "CA", "DE", "AU", "KR", "TW"}

ENDPOINT_ENV_KEYS = (
    "ANTIGRAVITY_ENDPOINT",
    "CLOUDCODE_API_ENDPOINT",
    "GEMINI_API_BASE_URL",
)
PROXY_ENV_KEYS = (
    "HTTP_PROXY",
    "HTTPS_PROXY",
    "ALL_PROXY",
    "NO_PROXY",
    "http_proxy",
    "https_proxy",
    "all_proxy",
    "no_proxy",
)


def run_cmd(cmd: list[str], timeout: int = 8) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, "", str(exc)


def check_os() -> dict[str, str]:
    return {
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
    }


def _detect_ip_version(ip_str: str | None) -> int | None:
    if not ip_str:
        return None
    try:
        return ipaddress.ip_address(ip_str.strip()).version
    except ValueError:
        return None


def _is_sandbox_dns_error(reason: str) -> bool:
    lowered = reason.lower()
    return any(
        token in lowered
        for token in (
            "nodename nor servname",
            "temporary failure in name resolution",
            "name or service not known",
            "getaddrinfo failed",
            "operation not permitted",
        )
    )


def _fetch_ipinfo(url: str, timeout: int = 6) -> tuple[dict[str, Any] | None, str | None, bool]:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": f"antigravity-setup-preflight/{VERSION}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        return data, None, False
    except urllib.error.URLError as exc:
        reason = str(exc.reason)
        return None, reason, _is_sandbox_dns_error(reason)
    except Exception as exc:  # noqa: BLE001
        return None, str(exc), False


def check_egress_ip(timeout: int = 6) -> dict[str, Any]:
    data, error, sandbox_like = _fetch_ipinfo("https://ipinfo.io/json", timeout=timeout)
    if data is None:
        return {
            "status": "unknown_sandbox_or_offline" if sandbox_like else "fail",
            "country": None,
            "ip": None,
            "ip_version": None,
            "region": None,
            "city": None,
            "org": None,
            "error": error,
        }

    ip_val = data.get("ip")
    country = (data.get("country") or "").upper() or None
    if country in UNSUPPORTED_REGIONS:
        status = "fail"
    elif country:
        status = "pass"
    else:
        status = "unknown"

    return {
        "status": status,
        "country": country,
        "ip": ip_val,
        "ip_version": _detect_ip_version(ip_val),
        "region": data.get("region"),
        "city": data.get("city"),
        "org": data.get("org"),
        "preferred": country in PREFERRED_REGIONS if country else False,
        "error": None,
    }


def check_ipv6_egress(
    ipv4_report: dict[str, Any] | None = None,
    timeout: int = 5,
) -> dict[str, Any]:
    """Check IPv6 egress via v6.ipinfo.io to detect IPv6 region leaks or dual-stack mismatches."""
    if ipv4_report and ipv4_report.get("status") == "unknown_sandbox_or_offline":
        return {
            "status": "unknown_sandbox_or_offline",
            "country": None,
            "ip": None,
            "region": None,
            "city": None,
            "org": None,
            "country_mismatch": False,
            "error": ipv4_report.get("error"),
        }

    data, error, _ = _fetch_ipinfo("https://v6.ipinfo.io/json", timeout=timeout)
    if data is None:
        return {
            "status": "unavailable",
            "country": None,
            "ip": None,
            "region": None,
            "city": None,
            "org": None,
            "country_mismatch": False,
            "error": error,
        }

    ip_val = data.get("ip")
    if _detect_ip_version(ip_val) != 6:
        return {
            "status": "unavailable",
            "country": None,
            "ip": None,
            "region": None,
            "city": None,
            "org": None,
            "country_mismatch": False,
            "error": "Non-IPv6 response returned by v6 endpoint",
        }

    country = (data.get("country") or "").upper() or None
    ipv4_country = (ipv4_report or {}).get("country")
    mismatch = bool(country and ipv4_country and country != ipv4_country)

    if country in UNSUPPORTED_REGIONS:
        status = "fail"
    elif mismatch:
        status = "warn"
    elif country:
        status = "pass"
    else:
        status = "unknown"

    return {
        "status": status,
        "country": country,
        "ip": ip_val,
        "region": data.get("region"),
        "city": data.get("city"),
        "org": data.get("org"),
        "country_mismatch": mismatch,
        "error": None,
    }


def parse_tun_routes_unix(route_output: str) -> list[str]:
    matches: list[str] = []
    for line in route_output.splitlines():
        stripped = line.strip()
        if re.match(r"^(default|0/1|0\.0\.0\.0|128\.0/1)\b", stripped) and re.search(
            r"\b(utun\d*|tun\d*|wg\d*|Meta|mihomo|clash)\b", stripped, re.IGNORECASE
        ):
            matches.append(stripped)
    return matches


def check_tun(system: str | None = None) -> dict[str, Any]:
    sys_name = system or platform.system()
    if sys_name == "Darwin":
        rc, out, err = run_cmd(["netstat", "-rn", "-f", "inet"])
        routes = parse_tun_routes_unix(out) if rc == 0 else []
        return {
            "status": "pass" if routes else "fail",
            "routes": routes,
            "error": err if rc != 0 else None,
        }
    if sys_name == "Linux":
        rc, out, err = run_cmd(["ip", "route", "show"])
        if rc != 0:
            rc, out, err = run_cmd(["netstat", "-rn"])
        routes = parse_tun_routes_unix(out) if rc == 0 else []
        return {
            "status": "pass" if routes else "fail",
            "routes": routes,
            "error": err if rc != 0 else None,
        }
    if sys_name == "Windows":
        ps_cmd = (
            "Get-NetAdapter | Where-Object { "
            "$_.InterfaceDescription -match 'Wintun|Clash|Mihomo|TAP|WireGuard|Sing-Box|Surge' "
            "-and $_.Status -eq 'Up' } | Select-Object -ExpandProperty Name"
        )
        rc, out, err = run_cmd(["powershell", "-NoProfile", "-Command", ps_cmd])
        adapters = [line.strip() for line in out.splitlines() if line.strip()] if rc == 0 else []
        return {
            "status": "pass" if adapters else "fail",
            "routes": adapters,
            "error": err if rc != 0 else None,
        }
    return {"status": "unknown", "routes": [], "error": f"Unsupported OS: {sys_name}"}


def check_antigravity_app(system: str | None = None, home: Path | None = None) -> dict[str, Any]:
    sys_name = system or platform.system()
    home_dir = home or Path.home()

    if sys_name == "Darwin":
        standard = [Path("/Applications/Antigravity.app"), home_dir / "Applications/Antigravity.app"]
        misplaced = [home_dir / "Desktop/Antigravity.app", home_dir / "Downloads/Antigravity.app"]
        for p in standard:
            if p.exists():
                return {"status": "pass", "path": str(p), "action": None}
        for p in misplaced:
            if p.exists():
                return {
                    "status": "warn",
                    "path": str(p),
                    "action": "move_to_applications",
                }
        return {"status": "fail", "path": None, "action": "download_and_install"}

    if sys_name == "Windows":
        local_app = Path(os.environ.get("LOCALAPPDATA", str(home_dir / "AppData/Local")))
        prog_files = Path(os.environ.get("ProgramFiles", "C:/Program Files"))
        candidates = [
            local_app / "Programs/Antigravity/Antigravity.exe",
            prog_files / "Antigravity/Antigravity.exe",
        ]
        for p in candidates:
            if p.exists():
                return {"status": "pass", "path": str(p), "action": None}
        return {"status": "fail", "path": None, "action": "download_and_install"}

    candidates = [
        Path("/usr/bin/antigravity"),
        Path("/opt/Antigravity/antigravity"),
        home_dir / ".local/bin/antigravity",
    ]
    found_bin = shutil.which("antigravity")
    if found_bin:
        return {"status": "pass", "path": found_bin, "action": None}
    for p in candidates:
        if p.exists():
            return {"status": "pass", "path": str(p), "action": None}
    return {"status": "fail", "path": None, "action": "download_and_install"}


def redact_url_credentials(value: str) -> str:
    """Strip embedded username/password from proxy or endpoint URLs before displaying."""
    try:
        parsed = urllib.parse.urlsplit(value)
        if parsed.username is not None or parsed.password is not None:
            host = parsed.hostname or ""
            if ":" in host and not host.startswith("["):
                host = f"[{host}]"
            port = f":{parsed.port}" if parsed.port else ""
            netloc = f"***@{host}{port}"
            return urllib.parse.urlunsplit(
                (parsed.scheme, netloc, parsed.path, parsed.query, parsed.fragment)
            )
    except ValueError:
        pass
    return value


def check_env_overrides(environ: dict[str, str] | None = None) -> dict[str, Any]:
    env = os.environ if environ is None else environ
    endpoint_overrides: dict[str, str] = {}
    for key in ENDPOINT_ENV_KEYS:
        val = (env.get(key) or "").strip()
        if val:
            endpoint_overrides[key] = redact_url_credentials(val)

    proxy_vars: dict[str, str] = {}
    for key in PROXY_ENV_KEYS:
        val = (env.get(key) or "").strip()
        if val:
            proxy_vars[key] = redact_url_credentials(val)

    return {
        "status": "warn" if endpoint_overrides else "pass",
        "endpoint_overrides": endpoint_overrides,
        "proxy_vars": proxy_vars,
    }


def check_local_caches(system: str | None = None, home: Path | None = None) -> dict[str, Any]:
    """Read-only check for Antigravity/Gemini local cache directories (never reads or deletes contents)."""
    sys_name = system or platform.system()
    home_dir = home or Path.home()

    if sys_name == "Darwin":
        candidates = [
            home_dir / ".gemini",
            home_dir / "Library/Application Support/Antigravity",
            home_dir / ".config/Antigravity",
        ]
    elif sys_name == "Windows":
        appdata = Path(os.environ.get("APPDATA", str(home_dir / "AppData/Roaming")))
        candidates = [
            home_dir / ".gemini",
            appdata / "Antigravity",
        ]
    else:
        candidates = [
            home_dir / ".gemini",
            home_dir / ".config/Antigravity",
        ]

    existing = [str(p) for p in candidates if p.exists()]
    return {
        "existing_paths": existing,
        "checked_paths": [str(p) for p in candidates],
    }


def check_browser_engine(system: str | None = None) -> dict[str, Any]:
    sys_name = system or platform.system()
    ego_path = shutil.which("ego-browser")
    if ego_path:
        return {
            "engine": "ego-browser",
            "ego_browser_path": ego_path,
            "supports_payments_page": True,
            "foreground_app": "/Applications/ego lite.app" if sys_name == "Darwin" else None,
        }
    return {
        "engine": "builtin-browser-or-system",
        "ego_browser_path": None,
        "supports_payments_page": False,
        "foreground_app": None,
    }


def mask_ip(ip_str: str | None) -> str | None:
    if not ip_str:
        return ip_str
    try:
        addr = ipaddress.ip_address(ip_str.strip())
    except ValueError:
        return ip_str
    if addr.version == 4:
        parts = ip_str.split(".")
        return f"{parts[0]}.{parts[1]}.*.*"
    hextets = addr.exploded.split(":")
    return f"{hextets[0]}:{hextets[1]}::*"


def redact_path(path_str: str | None, home_str: str | None = None) -> str | None:
    if not path_str:
        return path_str
    home = home_str or str(Path.home())
    if home and path_str.startswith(home):
        return "~" + path_str[len(home) :]
    return path_str


def redact_report(report: dict[str, Any], home_str: str | None = None) -> dict[str, Any]:
    redacted = copy.deepcopy(report)
    home = home_str or str(Path.home())
    for key in ("egress_ip", "egress_ipv6"):
        if key in redacted and redacted[key].get("ip"):
            redacted[key]["ip"] = mask_ip(redacted[key]["ip"])
    if redacted.get("antigravity_app", {}).get("path"):
        redacted["antigravity_app"]["path"] = redact_path(redacted["antigravity_app"]["path"], home)
    if redacted.get("browser", {}).get("ego_browser_path"):
        redacted["browser"]["ego_browser_path"] = redact_path(
            redacted["browser"]["ego_browser_path"], home
        )
    if "local_caches" in redacted:
        redacted["local_caches"]["existing_paths"] = [
            redact_path(p, home) for p in redacted["local_caches"].get("existing_paths", [])
        ]
        redacted["local_caches"]["checked_paths"] = [
            redact_path(p, home) for p in redacted["local_caches"].get("checked_paths", [])
        ]
    return redacted


def collect_report(redact: bool = False) -> dict[str, Any]:
    os_info = check_os()
    ip_info = check_egress_ip()
    ipv6_info = check_ipv6_egress(ipv4_report=ip_info)
    tun_info = check_tun(os_info["system"])
    app_info = check_antigravity_app(os_info["system"])
    env_info = check_env_overrides()
    cache_info = check_local_caches(os_info["system"])
    browser_info = check_browser_engine(os_info["system"])

    blockers: list[str] = []
    warnings: list[str] = []

    if ip_info["status"] == "fail":
        blockers.append("egress_ip_unsupported")
    if ipv6_info["status"] == "fail":
        blockers.append("ipv6_egress_unsupported")
    elif ipv6_info["status"] == "warn":
        warnings.append("ipv6_country_mismatch")
    if tun_info["status"] == "fail":
        blockers.append("tun_disabled")
    if app_info["status"] == "fail":
        blockers.append("app_missing")
    elif app_info["status"] == "warn":
        warnings.append("app_misplaced")
    if env_info["status"] == "warn":
        warnings.append("endpoint_env_override")

    network_blockers = {"egress_ip_unsupported", "ipv6_egress_unsupported", "tun_disabled"}
    report = {
        "version": VERSION,
        "os": os_info,
        "egress_ip": ip_info,
        "egress_ipv6": ipv6_info,
        "tun": tun_info,
        "antigravity_app": app_info,
        "env_overrides": env_info,
        "local_caches": cache_info,
        "browser": browser_info,
        "local_blockers": blockers,
        "local_warnings": warnings,
        "next_recommended_phase": (
            "fix_network"
            if any(b in network_blockers for b in blockers)
            else "browser_account_and_subscription_check"
        ),
    }
    return redact_report(report) if redact else report


def _format_geo(geo: dict[str, Any]) -> str:
    parts: list[str] = []
    for p in (geo.get("city"), geo.get("region")):
        if p and p not in parts:
            parts.append(p)
    country = geo.get("country") or "Unknown"
    return f"{country} ({', '.join(parts)})" if parts else country


def format_markdown(report: dict[str, Any], lang: str = "zh") -> str:
    ip = report["egress_ip"]
    ipv6 = report.get("egress_ipv6", {"status": "unavailable"})
    tun = report["tun"]
    app = report["antigravity_app"]
    env = report.get("env_overrides", {"status": "pass", "endpoint_overrides": {}, "proxy_vars": {}})
    caches = report.get("local_caches", {"existing_paths": []})
    browser = report["browser"]
    os_info = report["os"]

    if lang == "en":
        if ip["status"] == "pass":
            ip_line = f"✅ {_format_geo(ip)}"
        elif ip["status"] == "unknown_sandbox_or_offline":
            ip_line = "⚠️ Cannot resolve ipinfo.io from shell (sandboxed/offline); verify region in browser"
        else:
            ip_line = f"❌ Unsupported or unreachable region ({ip.get('country') or ip.get('error')})"

        if ipv6["status"] == "pass":
            ipv6_line = f"✅ {_format_geo(ipv6)} (matches IPv4)"
        elif ipv6["status"] == "warn":
            ipv6_line = (
                f"⚠️ {_format_geo(ipv6)} (differs from IPv4 {ip.get('country')}; "
                "align exit region or prefer IPv4 if hitting 400 region errors)"
            )
        elif ipv6["status"] == "fail":
            ipv6_line = (
                f"❌ Leaks to unsupported region {_format_geo(ipv6)} "
                "(likely triggers FAILED_PRECONDITION / User location is not supported; disable IPv6 or route IPv6 via proxy)"
            )
        elif ipv6["status"] == "unknown_sandbox_or_offline":
            ipv6_line = "ℹ️ Skipped (shell is sandboxed/offline)"
        else:
            ipv6_line = "✅ IPv6 not active / unreachable (IPv4-only, no IPv6 region leak)"

        if tun["status"] == "pass":
            tun_line = f"✅ Active ({len(tun['routes'])} virtual route/adapter match)"
        else:
            proxy_hint = (
                " — shell proxy env vars detected, but Antigravity background services may ignore them without TUN"
                if env.get("proxy_vars")
                else ""
            )
            tun_line = f"❌ No TUN virtual adapter route detected{proxy_hint}"

        if app["status"] == "pass":
            app_line = f"✅ Installed ({app['path']})"
        elif app["status"] == "warn":
            app_line = f"⚠️ Found in non-standard folder ({app['path']}); move to /Applications"
        else:
            app_line = "❌ Antigravity desktop app not found (https://antigravity.google)"

        if env["status"] == "warn":
            keys = ", ".join(sorted(env["endpoint_overrides"]))
            env_line = f"⚠️ Custom endpoint override set ({keys}); unset if hitting 400/403 API errors"
        elif env.get("proxy_vars"):
            keys = ", ".join(sorted(env["proxy_vars"]))
            env_line = f"ℹ️ No endpoint override; shell proxy vars set ({keys})"
        else:
            env_line = "✅ Clean (no custom endpoint overrides)"

        existing_caches = caches.get("existing_paths") or []
        cache_line = (
            f"ℹ️ Found {len(existing_caches)} local cache path(s): {', '.join(existing_caches)}"
            if existing_caches
            else "ℹ️ No local session cache directories found"
        )

        if browser["engine"] == "ego-browser":
            browser_line = f"✅ ego-browser detected ({browser['ego_browser_path']})"
        else:
            browser_line = "ℹ️ Built-in browser sub-agent or system browser fallback"

        return "\n".join(
            [
                f"### Local Preflight Report (antigravity-setup v{report.get('version', VERSION)})",
                f"- **OS**: {os_info['system']} {os_info['machine']}",
                f"- **IPv4 Egress**: {ip_line}",
                f"- **IPv6 Egress**: {ipv6_line}",
                f"- **TUN Routing**: {tun_line}",
                f"- **Desktop App**: {app_line}",
                f"- **Env Overrides**: {env_line}",
                f"- **Session Caches**: {cache_line}",
                f"- **Browser Engine**: {browser_line}",
            ]
        )

    # Default: Chinese (zh)
    if ip["status"] == "pass":
        ip_line = f"✅ {_format_geo(ip)}"
    elif ip["status"] == "unknown_sandbox_or_offline":
        ip_line = "⚠️ 终端无法联网解析 ipinfo.io（可能处于无网沙盒），请在浏览器阶段核实出口地区"
    else:
        ip_line = f"❌ 当前出口地区不合规或不可达 ({ip.get('country') or ip.get('error')})"

    if ipv6["status"] == "pass":
        ipv6_line = f"✅ {_format_geo(ipv6)}（与 IPv4 一致）"
    elif ipv6["status"] == "warn":
        ipv6_line = (
            f"⚠️ {_format_geo(ipv6)}（与 IPv4 出口 {ip.get('country')} 不一致；"
            "若遇 400 地区报错，建议统一出口或优先走 IPv4）"
        )
    elif ipv6["status"] == "fail":
        ipv6_line = (
            f"❌ 出口泄露至不支持地区 {_format_geo(ipv6)}"
            "（极易触发 FAILED_PRECONDITION / User location is not supported，请关闭 IPv6 或将其纳入代理）"
        )
    elif ipv6["status"] == "unknown_sandbox_or_offline":
        ipv6_line = "ℹ️ 终端处于无网沙盒，跳过 IPv6 探测"
    else:
        ipv6_line = "✅ 未启用或不可达（纯 IPv4 出口，无 IPv6 地区泄露风险）"

    if tun["status"] == "pass":
        tun_line = f"✅ 已开启 ({len(tun['routes'])} 条虚拟网卡路由)"
    else:
        proxy_hint = (
            "（检测到 Shell 代理环境变量，但 Antigravity 后台进程可能忽略它，建议开启 TUN）"
            if env.get("proxy_vars")
            else ""
        )
        tun_line = f"❌ 未检测到 TUN 虚拟网卡接管路由{proxy_hint}"

    if app["status"] == "pass":
        app_line = f"✅ 已安装 ({app['path']})"
    elif app["status"] == "warn":
        app_line = f"⚠️ 检测到客户端位于非标准目录 ({app['path']})，建议拖入 /Applications"
    else:
        app_line = "❌ 未检测到 Antigravity 客户端（官方下载：https://antigravity.google）"

    if env["status"] == "warn":
        keys = ", ".join(sorted(env["endpoint_overrides"]))
        env_line = f"⚠️ 检测到自定义接口覆盖环境变量 ({keys})，如遇 400/403 报错请先清理"
    elif env.get("proxy_vars"):
        keys = ", ".join(sorted(env["proxy_vars"]))
        env_line = f"ℹ️ 无接口覆盖；已设置 Shell 代理变量 ({keys})"
    else:
        env_line = "✅ 干净（无自定义接口覆盖）"

    existing_caches = caches.get("existing_paths") or []
    cache_line = (
        f"ℹ️ 存在 {len(existing_caches)} 个本地会话目录：{', '.join(existing_caches)}（登录死循环时可按需清理）"
        if existing_caches
        else "ℹ️ 暂无本地会话缓存目录"
    )

    if browser["engine"] == "ego-browser":
        browser_line = f"✅ 检测到 ego-browser ({browser['ego_browser_path']})，可全自动核查含 payments.google.com 在内的全部页面"
    else:
        browser_line = "ℹ️ 未安装 ego-browser，将使用宿主内置 browser 子 Agent（支付页由系统默认浏览器兜底）"

    return "\n".join(
        [
            f"### 本地预检结果（antigravity-setup v{report.get('version', VERSION)}）",
            f"- **系统平台**：{os_info['system']} {os_info['machine']}",
            f"- **IPv4 出口**：{ip_line}",
            f"- **IPv6 出口**：{ipv6_line}",
            f"- **TUN 虚拟网卡**：{tun_line}",
            f"- **客户端安装**：{app_line}",
            f"- **环境变量检查**：{env_line}",
            f"- **本地会话目录**：{cache_line}",
            f"- **浏览器引擎**：{browser_line}",
        ]
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only preflight check for Antigravity setup.")
    parser.add_argument("--json", action="store_true", help="Output structured JSON instead of Markdown.")
    parser.add_argument(
        "--lang",
        choices=("zh", "en"),
        default="zh",
        help="Language for Markdown output (default: zh).",
    )
    parser.add_argument(
        "--redact",
        action="store_true",
        help="Mask public IP addresses and home directory paths for safe sharing in issues/forums.",
    )
    args = parser.parse_args()

    report = collect_report(redact=args.redact)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_markdown(report, lang=args.lang))
    return 0


if __name__ == "__main__":
    sys.exit(main())
