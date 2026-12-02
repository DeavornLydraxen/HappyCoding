#!/usr/bin/env python3
"""Render a private mihomo macOS bundle without printing secrets."""

from __future__ import annotations

import argparse
import ipaddress
import json
import os
import plistlib
import re
import shlex
import stat
import sys
from pathlib import Path
from urllib.parse import urlparse


BUILTIN_NAMES = {"DIRECT", "REJECT", "REJECT-DROP", "PASS", "COMPATIBLE"}
DEFAULT_NAMES = {
    "provider": "airport-provider",
    "relay_group": "Airport Relay",
    "static_proxy": "Static Egress",
    "ai_group": "AI Static",
    "direct_group": "Company Direct",
}
PLACEHOLDER_MARKERS = ("REPLACE_ME", "example.invalid")


class InputError(ValueError):
    pass


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render a private mihomo bundle")
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--config-dir", required=True, type=Path)
    parser.add_argument("--interface", required=True)
    parser.add_argument("--allow-placeholders", action="store_true")
    parser.add_argument("--allow-insecure-input", action="store_true")
    return parser.parse_args()


def require_private_file(path: Path, allow_insecure: bool) -> None:
    if not path.is_file():
        raise InputError("input file does not exist")
    mode = stat.S_IMODE(path.stat().st_mode)
    if mode & 0o077 and not allow_insecure:
        raise InputError("input file must have mode 600 or stricter")


def clean_string(value: object, field: str, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        raise InputError(f"{field} must be a string")
    if "\n" in value or "\r" in value or "\x00" in value:
        raise InputError(f"{field} contains unsupported control characters")
    value = value.strip()
    if not value and not allow_empty:
        raise InputError(f"{field} is required")
    return value


def reject_placeholders(data: object, allow: bool) -> None:
    if allow:
        return
    serialized = json.dumps(data, ensure_ascii=False)
    if any(marker in serialized for marker in PLACEHOLDER_MARKERS):
        raise InputError("replace all placeholder values before rendering")


def validate_url(value: object, field: str) -> str:
    text = clean_string(value, field)
    parsed = urlparse(text)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise InputError(f"{field} must be an HTTP or HTTPS URL")
    return text


def validate_name(value: object, field: str) -> str:
    name = clean_string(value, field)
    if "," in name:
        raise InputError(f"{field} cannot contain commas")
    if name.upper() in BUILTIN_NAMES:
        raise InputError(f"{field} conflicts with a built-in policy name")
    return name


def validate_domain(value: object, field: str) -> str:
    domain = clean_string(value, field).lower().rstrip(".")
    if not re.fullmatch(r"[a-z0-9*._-]+", domain):
        raise InputError(f"{field} is not a valid domain pattern")
    return domain


def validate_regex(value: object, field: str) -> str:
    pattern = clean_string(value, field)
    try:
        re.compile(pattern)
    except re.error as exc:
        raise InputError(f"{field} is not a valid regular expression") from exc
    return pattern


def list_value(data: dict, field: str) -> list:
    value = data.get(field) or []
    if not isinstance(value, list):
        raise InputError(f"{field} must be an array")
    return value


def read_ai_rule_templates() -> list[str]:
    rules_path = Path(__file__).resolve().parent.parent / "assets" / "ai-rules.txt"
    rules = []
    for raw_line in rules_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if line and not line.startswith("#"):
            rules.append(line)
    return rules


def write_private(path: Path, content: str | bytes, executable: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, str):
        path.write_text(content, encoding="utf-8")
    else:
        path.write_bytes(content)
    path.chmod(0o700 if executable else 0o600)


def plist_bytes(payload: dict) -> bytes:
    return plistlib.dumps(payload, fmt=plistlib.FMT_XML, sort_keys=False)


def build_config(data: dict, config_dir: Path, interface: str) -> tuple[dict, dict]:
    subscription_url = validate_url(data.get("subscription_url"), "subscription_url")
    static = data.get("static_proxy")
    if not isinstance(static, dict):
        raise InputError("static_proxy must be an object")

    proxy_type = clean_string(static.get("type"), "static_proxy.type").lower()
    if proxy_type not in {"socks5", "http"}:
        raise InputError("static_proxy.type must be socks5 or http")
    server = clean_string(static.get("server"), "static_proxy.server")
    if "://" in server or "@" in server:
        raise InputError("static_proxy.server must not contain a URL or embedded credentials")
    port = static.get("port")
    if not isinstance(port, int) or isinstance(port, bool) or not 1 <= port <= 65535:
        raise InputError("static_proxy.port must be an integer from 1 through 65535")

    expected_exit_ip = static.get("expected_exit_ip")
    if expected_exit_ip not in (None, ""):
        expected_exit_ip = clean_string(expected_exit_ip, "static_proxy.expected_exit_ip")
        try:
            ipaddress.ip_address(expected_exit_ip)
        except ValueError as exc:
            raise InputError("static_proxy.expected_exit_ip must be an IP address") from exc
    else:
        expected_exit_ip = None

    names_data = data.get("names") or {}
    if not isinstance(names_data, dict):
        raise InputError("names must be an object")
    names = {
        key: validate_name(names_data.get(key, default), f"names.{key}")
        for key, default in DEFAULT_NAMES.items()
    }
    if len(set(names.values())) != len(names):
        raise InputError("all names must be unique")

    relay_data = data.get("relay") or {}
    if not isinstance(relay_data, dict):
        raise InputError("relay must be an object")
    relay_filter = validate_regex(relay_data.get("filter", ".*"), "relay.filter")
    relay_test_url = validate_url(
        relay_data.get("test_url", "https://www.gstatic.com/generate_204"),
        "relay.test_url",
    )
    relay_interval = relay_data.get("interval", 300)
    if not isinstance(relay_interval, int) or not 30 <= relay_interval <= 86400:
        raise InputError("relay.interval must be an integer from 30 through 86400")

    network_service = clean_string(data.get("network_service", "Wi-Fi"), "network_service")
    direct_test_url = validate_url(
        data.get("direct_test_url", "https://www.google.com/generate_204"),
        "direct_test_url",
    )

    static_proxy = {
        "name": names["static_proxy"],
        "type": proxy_type,
        "server": server,
        "port": port,
        "dialer-proxy": names["relay_group"],
    }
    username = static.get("username")
    password = static.get("password")
    if username not in (None, ""):
        static_proxy["username"] = clean_string(username, "static_proxy.username")
    if password not in (None, ""):
        static_proxy["password"] = clean_string(password, "static_proxy.password")
    if proxy_type == "socks5":
        static_proxy["udp"] = bool(static.get("udp", True))
    else:
        static_proxy["tls"] = bool(static.get("tls", False))
        static_proxy["skip-cert-verify"] = bool(static.get("skip_cert_verify", False))

    process_rules = [
        rf"PROCESS-PATH-REGEX,^/Applications/ChatGPT\.app/,{names['ai_group']}",
        rf"PROCESS-PATH-REGEX,^/Applications/Claude\.app/,{names['ai_group']}",
        rf"PROCESS-PATH-REGEX,^/Users/[^/]+/Applications/Claude Code URL Handler\.app/,{names['ai_group']}",
        rf"PROCESS-PATH-REGEX,^/Users/[^/]+/\.local/(bin|share)/.*claude,{names['ai_group']}",
        f"PROCESS-NAME,codex,{names['ai_group']}",
        f"PROCESS-NAME,claude,{names['ai_group']}",
        f"PROCESS-NAME,claude-code,{names['ai_group']}",
    ]
    for index, value in enumerate(list_value(data, "extra_ai_process_names")):
        process_name = clean_string(value, f"extra_ai_process_names[{index}]")
        if "," in process_name:
            raise InputError("extra process names cannot contain commas")
        process_rules.append(f"PROCESS-NAME,{process_name},{names['ai_group']}")
    for index, value in enumerate(list_value(data, "extra_ai_process_path_regex")):
        pattern = validate_regex(value, f"extra_ai_process_path_regex[{index}]")
        if "," in pattern:
            raise InputError("extra process path regex values cannot contain commas")
        process_rules.append(f"PROCESS-PATH-REGEX,{pattern},{names['ai_group']}")

    ai_rules = [
        f"{template},{names['ai_group']}" for template in read_ai_rule_templates()
    ]
    for index, value in enumerate(list_value(data, "extra_ai_domains")):
        domain = validate_domain(value, f"extra_ai_domains[{index}]")
        ai_rules.append(f"DOMAIN-SUFFIX,{domain},{names['ai_group']}")

    config = {
        "mixed-port": 7890,
        "allow-lan": False,
        "mode": "rule",
        "log-level": "info",
        "ipv6": True,
        "find-process-mode": "strict",
        "tun": {
            "enable": True,
            "stack": "mixed",
            "auto-route": True,
            "auto-detect-interface": True,
            "strict-route": True,
            "dns-hijack": ["any:53", "tcp://any:53"],
        },
        "dns": {
            "enable": True,
            "ipv6": True,
            "enhanced-mode": "fake-ip",
            "fake-ip-range": "198.18.0.1/16",
            "default-nameserver": ["223.5.5.5", "1.1.1.1"],
            "nameserver": [f"dhcp://{interface}"],
            "direct-nameserver": [f"dhcp://{interface}"],
            "proxy-server-nameserver": ["223.5.5.5", "1.1.1.1"],
            "fake-ip-filter": ["*.lan", "*.local"],
        },
        "sniffer": {
            "enable": True,
            "force-dns-mapping": True,
            "parse-pure-ip": True,
            "sniff": {
                "HTTP": {"ports": [80, "8080-8880"], "override-destination": True},
                "TLS": {"ports": [443, 8443]},
                "QUIC": {"ports": [443, 8443]},
            },
        },
        "proxy-providers": {
            names["provider"]: {
                "type": "http",
                "url": subscription_url,
                "header": {"User-Agent": ["mihomo"]},
                "interval": 86400,
                "path": "./providers/airport.yaml",
                "override": {"ip-version": "ipv4"},
                "health-check": {
                    "enable": True,
                    "url": relay_test_url,
                    "interval": relay_interval,
                    "lazy": False,
                },
            }
        },
        "proxies": [static_proxy],
        "proxy-groups": [
            {
                "name": names["ai_group"],
                "type": "select",
                "proxies": [names["static_proxy"]],
            },
            {
                "name": names["relay_group"],
                "type": "url-test",
                "use": [names["provider"]],
                "filter": relay_filter,
                "url": relay_test_url,
                "interval": relay_interval,
                "lazy": False,
                "tolerance": 50,
            },
            {
                "name": names["direct_group"],
                "type": "select",
                "proxies": ["DIRECT"],
            },
        ],
        "rules": process_rules
        + ai_rules
        + [
            "GEOSITE,private,DIRECT",
            "GEOSITE,cn,DIRECT",
            "GEOIP,LAN,DIRECT,no-resolve",
            "GEOIP,CN,DIRECT,no-resolve",
            f"MATCH,{names['direct_group']}",
        ],
    }

    metadata = {
        "config_dir": str(config_dir),
        "interface": interface,
        "network_service": network_service,
        "direct_test_url": direct_test_url,
        "expected_exit_ip_set": expected_exit_ip is not None,
        "names": names,
    }
    return config, metadata


def build_main_plist(config_dir: Path) -> dict:
    return {
        "Label": "local.mihomo.ai-static-egress",
        "ProgramArguments": [
            str(Path(os.environ.get("MIHOMO_BINARY", "mihomo"))),
            "-d",
            str(config_dir),
        ],
        "WorkingDirectory": str(config_dir),
        "RunAtLoad": True,
        "KeepAlive": True,
        "ThrottleInterval": 5,
        "StandardOutPath": "/var/log/mihomo-ai-static-egress.log",
        "StandardErrorPath": "/var/log/mihomo-ai-static-egress.log",
    }


def build_ipv6_plist() -> dict:
    return {
        "Label": "local.mihomo.ai-static-egress-ipv6",
        "ProgramArguments": ["/usr/local/libexec/mihomo-ai-static-egress-ipv6"],
        "RunAtLoad": True,
        "KeepAlive": True,
        "ThrottleInterval": 5,
        "StandardOutPath": "/var/log/mihomo-ai-static-egress-ipv6.log",
        "StandardErrorPath": "/var/log/mihomo-ai-static-egress-ipv6.log",
    }


def build_ipv6_watcher() -> str:
    return """#!/bin/zsh
set -u
while true; do
  tun_device=""
  for device in ${(s: :)$(/sbin/ifconfig -l)}; do
    if /sbin/ifconfig "$device" | /usr/bin/grep -q 'inet 198\\.18\\.0\\.1 '; then
      tun_device="$device"
      break
    fi
  done
  if [[ -n "$tun_device" ]]; then
    if ! /sbin/ifconfig "$tun_device" | /usr/bin/grep -q 'inet6 fdfe:dcba:9876::1 '; then
      /sbin/ifconfig "$tun_device" inet6 fdfe:dcba:9876::1 prefixlen 126
    fi
    if ! /sbin/route -n get -inet6 2607:6bc0::10 2>/dev/null | /usr/bin/grep -q "interface: $tun_device"; then
      /sbin/route -n add -inet6 -net 2000::/3 -interface "$tun_device" >/dev/null 2>&1 ||
        /sbin/route -n change -inet6 -net 2000::/3 -interface "$tun_device" >/dev/null 2>&1
    fi
  fi
  /bin/sleep 5
done
"""


def build_manager(metadata: dict) -> str:
    service = shlex.quote(metadata["network_service"])
    return f"""#!/bin/zsh
set -eu
main_label=local.mihomo.ai-static-egress
ipv6_label=local.mihomo.ai-static-egress-ipv6
main_plist=/Library/LaunchDaemons/local.mihomo.ai-static-egress.plist
ipv6_plist=/Library/LaunchDaemons/local.mihomo.ai-static-egress-ipv6.plist
network_service={service}

case "${{1:-status}}" in
  start)
    launchctl print "system/$main_label" >/dev/null 2>&1 || sudo launchctl bootstrap system "$main_plist"
    launchctl print "system/$ipv6_label" >/dev/null 2>&1 || sudo launchctl bootstrap system "$ipv6_plist"
    for i in {{1..50}}; do
      nc -z 127.0.0.1 7890 >/dev/null 2>&1 && break
      sleep 0.2
    done
    nc -z 127.0.0.1 7890 >/dev/null 2>&1 || {{ echo "mihomo did not become ready" >&2; exit 1; }}
    networksetup -setdnsservers "$network_service" 198.18.0.1
    ;;
  stop)
    networksetup -setdnsservers "$network_service" empty
    sudo launchctl bootout "system/$ipv6_label" >/dev/null 2>&1 || true
    sudo launchctl bootout "system/$main_label" >/dev/null 2>&1 || true
    ;;
  status)
    launchctl print "system/$main_label" >/dev/null 2>&1 && echo "mihomo service running" || echo "mihomo service stopped"
    launchctl print "system/$ipv6_label" >/dev/null 2>&1 && echo "IPv6 route service running" || echo "IPv6 route service stopped"
    ;;
  check)
    for host in chatgpt.com api.anthropic.com; do
      curl --noproxy '*' -fsS --max-time 20 "https://$host/cdn-cgi/trace" |
        /usr/bin/awk -v host="$host" -F= '$1 == "ip" {{ print host " AI exit reachable"; found=1 }} END {{ exit !found }}'
    done
    ;;
  *)
    echo "usage: mihomo-ai start|stop|status|check" >&2
    exit 2
    ;;
esac
"""


def main() -> int:
    args = parse_args()
    try:
        require_private_file(args.input, args.allow_insecure_input)
        data = json.loads(args.input.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise InputError("input root must be an object")
        reject_placeholders(data, args.allow_placeholders)
        interface = clean_string(args.interface, "interface")
        config_dir = args.config_dir.expanduser().resolve()
        config, metadata = build_config(data, config_dir, interface)
    except (InputError, json.JSONDecodeError) as exc:
        print(f"input validation failed: {exc}", file=sys.stderr)
        return 2

    os.umask(0o077)
    output = args.output.expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    mihomo_binary = os.environ.get("MIHOMO_BINARY", "mihomo")
    main_plist = build_main_plist(config_dir)
    main_plist["ProgramArguments"][0] = mihomo_binary

    write_private(output / "config.yaml", json.dumps(config, ensure_ascii=False, indent=2) + "\n")
    write_private(output / "metadata.json", json.dumps(metadata, ensure_ascii=False, indent=2) + "\n")
    write_private(output / "local.mihomo.ai-static-egress.plist", plist_bytes(main_plist))
    write_private(
        output / "local.mihomo.ai-static-egress-ipv6.plist",
        plist_bytes(build_ipv6_plist()),
    )
    write_private(output / "mihomo-ai-static-egress-ipv6", build_ipv6_watcher(), executable=True)
    write_private(output / "mihomo-ai", build_manager(metadata), executable=True)
    print("private bundle rendered")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
