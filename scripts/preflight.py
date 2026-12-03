#!/usr/bin/env python3
"""Cross-platform read-only preflight diagnostics for Google Antigravity setup.

Uses Python 3 standard library only. Never modifies user files or system settings.
Outputs structured JSON (--json) or a concise human-readable checklist.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

UNSUPPORTED_REGIONS = {"CN", "HK", "MO", "RU", "BY", "KP", "IR", "SY", "CU"}
PREFERRED_REGIONS = {"US", "JP", "SG", "GB", "CA", "DE", "AU", "KR", "TW"}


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


def check_egress_ip(timeout: int = 6) -> dict[str, Any]:
    req = urllib.request.Request(
        "https://ipinfo.io/json",
        headers={"User-Agent": "antigravity-setup-preflight/0.2"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
    except urllib.error.URLError as exc:
        reason = str(exc.reason)
        sandbox_like = any(
            token in reason.lower()
            for token in (
                "nodename nor servname",
                "temporary failure in name resolution",
                "name or service not known",
                "getaddrinfo failed",
                "operation not permitted",
            )
        )
        return {
            "status": "unknown_sandbox_or_offline" if sandbox_like else "fail",
            "country": None,
            "ip": None,
            "region": None,
            "city": None,
            "org": None,
            "error": reason,
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "status": "fail",
            "country": None,
            "ip": None,
            "region": None,
            "city": None,
            "org": None,
            "error": str(exc),
        }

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
        "ip": data.get("ip"),
        "region": data.get("region"),
        "city": data.get("city"),
        "org": data.get("org"),
        "preferred": country in PREFERRED_REGIONS if country else False,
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

    # Linux experimental paths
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


def collect_report() -> dict[str, Any]:
    os_info = check_os()
    ip_info = check_egress_ip()
    tun_info = check_tun(os_info["system"])
    app_info = check_antigravity_app(os_info["system"])
    browser_info = check_browser_engine(os_info["system"])

    blockers: list[str] = []
    if ip_info["status"] == "fail":
        blockers.append("egress_ip_unsupported")
    if tun_info["status"] == "fail":
        blockers.append("tun_disabled")
    if app_info["status"] == "fail":
        blockers.append("app_missing")

    return {
        "os": os_info,
        "egress_ip": ip_info,
        "tun": tun_info,
        "antigravity_app": app_info,
        "browser": browser_info,
        "local_blockers": blockers,
        "next_recommended_phase": (
            "fix_network"
            if ("egress_ip_unsupported" in blockers or "tun_disabled" in blockers)
            else "browser_account_and_subscription_check"
        ),
    }


def format_markdown(report: dict[str, Any]) -> str:
    ip = report["egress_ip"]
    if ip["status"] == "pass":
        ip_line = f"✅ {ip['country']} ({ip.get('city') or ''}, {ip.get('region') or ''})".replace("(, ", "(").replace(", )", ")")
    elif ip["status"] == "unknown_sandbox_or_offline":
        ip_line = f"⚠️ 终端无法联网解析 ipinfo.io（可能处于无网沙盒），请在浏览器阶段核实出口地区"
    else:
        ip_line = f"❌ 当前出口地区不合规或不可达 ({ip.get('country') or ip.get('error')})"

    tun = report["tun"]
    tun_line = f"✅ 已开启 ({len(tun['routes'])} 条虚拟网卡路由)" if tun["status"] == "pass" else "❌ 未检测到 TUN 虚拟网卡接管路由"

    app = report["antigravity_app"]
    if app["status"] == "pass":
        app_line = f"✅ 已安装 ({app['path']})"
    elif app["status"] == "warn":
        app_line = f"⚠️ 检测到客户端位于非标准目录 ({app['path']})，建议拖入 /Applications"
    else:
        app_line = "❌ 未检测到 Antigravity 客户端"

    browser = report["browser"]
    if browser["engine"] == "ego-browser":
        browser_line = f"✅ 检测到 ego-browser ({browser['ego_browser_path']})，可全自动核查含 payments.google.com 在内的全部页面"
    else:
        browser_line = "ℹ️ 未安装 ego-browser，将使用宿主内置 browser 子 Agent（支付页由系统默认浏览器或面板手动接管）"

    os_info = report["os"]
    return "\n".join(
        [
            "### 本地预检结果（preflight.py）",
            f"- **系统平台**：{os_info['system']} {os_info['machine']}",
            f"- **网络出口 IP**：{ip_line}",
            f"- **TUN 虚拟网卡**：{tun_line}",
            f"- **客户端安装**：{app_line}",
            f"- **浏览器引擎**：{browser_line}",
        ]
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only preflight check for Antigravity setup.")
    parser.add_argument("--json", action="store_true", help="Output structured JSON instead of Markdown.")
    args = parser.parse_args()

    report = collect_report()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_markdown(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
