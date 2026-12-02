#!/bin/zsh
set -u

if [[ $# -ne 1 ]]; then
  echo "usage: verify_macos.sh /absolute/path/to/private-input.json" >&2
  exit 2
fi

input_path="$1"
failures=0

pass() {
  echo "[PASS] $1"
}

fail() {
  echo "[FAIL] $1" >&2
  failures=$((failures + 1))
}

if [[ ! -f "$input_path" ]]; then
  echo "private input file was not found" >&2
  exit 1
fi

input_mode="$(stat -f '%Lp' "$input_path")"
if (( (8#$input_mode & 8#077) != 0 )); then
  echo "private input must have mode 600 or stricter" >&2
  exit 1
fi

brew_bin="$(command -v brew || true)"
if [[ -z "$brew_bin" ]]; then
  echo "Homebrew is not installed" >&2
  exit 1
fi

brew_prefix="$("$brew_bin" --prefix)"
mihomo_binary="$brew_prefix/bin/mihomo"
config_dir="$brew_prefix/etc/mihomo"
config_path="$config_dir/config.yaml"
network_service="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("network_service","Wi-Fi"))' "$input_path")"
expected_exit="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("static_proxy",{}).get("expected_exit_ip",""))' "$input_path")"
direct_test_url="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("direct_test_url","https://www.google.com/generate_204"))' "$input_path")"

if launchctl print system/local.mihomo.ai-static-egress >/dev/null 2>&1; then
  pass "mihomo LaunchDaemon is running"
else
  fail "mihomo LaunchDaemon is not running"
fi

if launchctl print system/local.mihomo.ai-static-egress-ipv6 >/dev/null 2>&1; then
  pass "IPv6 route LaunchDaemon is running"
else
  fail "IPv6 route LaunchDaemon is not running"
fi

if sudo "$mihomo_binary" -t -d "$config_dir" >/dev/null 2>&1; then
  pass "mihomo configuration syntax is valid"
else
  fail "mihomo configuration syntax is invalid"
fi

if sudo python3 - "$config_path" "$input_path" <<'PY'
import json
import sys

config = json.load(open(sys.argv[1]))
private = json.load(open(sys.argv[2]))
names = {
    "provider": "airport-provider",
    "relay_group": "Airport Relay",
    "static_proxy": "Static Egress",
    "ai_group": "AI Static",
    "direct_group": "Company Direct",
}
names.update(private.get("names") or {})
groups = {group["name"]: group for group in config["proxy-groups"]}
proxies = {proxy["name"]: proxy for proxy in config["proxies"]}
assert config["tun"]["enable"] is True
assert config["tun"]["strict-route"] is True
assert config["dns"]["enable"] is True
assert config["dns"]["enhanced-mode"] == "fake-ip"
assert groups[names["ai_group"]]["proxies"] == [names["static_proxy"]]
assert "DIRECT" not in groups[names["relay_group"]].get("proxies", [])
assert groups[names["direct_group"]]["proxies"] == ["DIRECT"]
assert proxies[names["static_proxy"]]["dialer-proxy"] == names["relay_group"]
PY
then
  pass "fail-closed policy invariants hold"
else
  fail "fail-closed policy invariants do not hold"
fi

tun_device="$(route -n get 104.18.32.47 2>/dev/null | awk '/interface:/{print $2; exit}')"
if [[ "$tun_device" == utun* ]] &&
  ifconfig "$tun_device" 2>/dev/null | grep -q 'inet 198\.18\.0\.1 '; then
  pass "IPv4 traffic is routed through TUN"
else
  fail "IPv4 traffic is not routed through TUN"
fi

tun6_device="$(route -n get -inet6 2607:6bc0::10 2>/dev/null | awk '/interface:/{print $2; exit}')"
if [[ -n "$tun6_device" && "$tun6_device" == "$tun_device" ]]; then
  pass "IPv6 traffic is routed through the same TUN"
else
  fail "IPv6 traffic is not routed through the mihomo TUN"
fi

configured_dns="$(networksetup -getdnsservers "$network_service" 2>/dev/null)"
if [[ "$configured_dns" == "198.18.0.1" ]]; then
  pass "system DNS points to mihomo Fake-IP"
else
  fail "system DNS does not point to mihomo Fake-IP"
fi

fake_ip="$(dig +short +time=3 +tries=1 @198.18.0.1 claude.ai A 2>/dev/null | head -1)"
if [[ "$fake_ip" == 198.18.* ]]; then
  pass "AI DNS lookup returns Fake-IP"
else
  fail "AI DNS lookup does not return Fake-IP"
fi

trace_ip() {
  local family="$1"
  local host="$2"
  env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u http_proxy -u https_proxy -u all_proxy curl "-$family" --noproxy '*' -fsS --max-time 25 "https://$host/cdn-cgi/trace" 2>/dev/null |
    awk -F= '$1 == "ip" {print $2; exit}'
}

ai4_chatgpt="$(trace_ip 4 chatgpt.com)"
ai4_anthropic="$(trace_ip 4 api.anthropic.com)"
ai6_chatgpt="$(trace_ip 6 chatgpt.com)"
ai6_anthropic="$(trace_ip 6 api.anthropic.com)"

if [[ -n "$ai4_chatgpt" && "$ai4_chatgpt" == "$ai4_anthropic" ]]; then
  pass "ChatGPT and Anthropic share the IPv4 AI exit"
else
  fail "ChatGPT and Anthropic do not share a confirmed IPv4 AI exit"
fi

if [[ -n "$ai6_chatgpt" && "$ai6_chatgpt" == "$ai6_anthropic" && "$ai6_chatgpt" == "$ai4_chatgpt" ]]; then
  pass "IPv6 AI checks use the same static exit"
else
  fail "IPv6 AI checks do not use the confirmed static exit"
fi

if [[ -n "$expected_exit" ]]; then
  if [[ "$ai4_chatgpt" == "$expected_exit" ]]; then
    pass "AI exit matches the expected static IP"
  else
    fail "AI exit does not match the expected static IP"
  fi
else
  echo "[WARN] expected_exit_ip is absent, so static ownership cannot be confirmed"
fi

direct_exit="$(env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u http_proxy -u https_proxy -u all_proxy curl --noproxy '*' -fsS --max-time 25 https://ifconfig.me/ip 2>/dev/null || true)"
if [[ -n "$direct_exit" && "$direct_exit" != "$ai4_chatgpt" ]]; then
  pass "ordinary traffic uses a different direct exit"
else
  fail "ordinary traffic is not confirmed on a distinct direct exit"
fi

direct_code="$(env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY curl --noproxy '*' -sS -o /dev/null -w '%{http_code}' --max-time 25 "$direct_test_url" 2>/dev/null || true)"
if [[ "$direct_code" == 2* || "$direct_code" == 3* ]]; then
  pass "configured direct test URL is reachable"
else
  fail "configured direct test URL is not reachable"
fi

if (( failures > 0 )); then
  echo "verification failed with $failures issue(s)" >&2
  exit 1
fi

echo "verification completed without exposing private values"
