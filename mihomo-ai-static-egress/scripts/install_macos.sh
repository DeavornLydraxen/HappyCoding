#!/bin/zsh
set -euo pipefail
umask 077

if [[ $# -ne 1 ]]; then
  echo "usage: install_macos.sh /absolute/path/to/private-input.json" >&2
  exit 2
fi

input_path="$1"
script_dir="${0:A:h}"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "this installer supports macOS only" >&2
  exit 1
fi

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
  echo "Homebrew is required. Install it from https://brew.sh and rerun this installer." >&2
  exit 1
fi

if ! "$brew_bin" list --versions mihomo >/dev/null 2>&1; then
  "$brew_bin" install mihomo
fi

brew_prefix="$("$brew_bin" --prefix)"
mihomo_binary="$brew_prefix/bin/mihomo"
config_dir="$brew_prefix/etc/mihomo"
default_interface="$(route -n get default | awk '/interface:/{print $2; exit}')"

if [[ -z "$default_interface" ]]; then
  echo "unable to detect the default network interface" >&2
  exit 1
fi

if nc -z 127.0.0.1 7890 >/dev/null 2>&1 &&
  ! launchctl print system/local.mihomo.ai-static-egress >/dev/null 2>&1; then
  echo "port 7890 is already used by another service. Stop or migrate it before installing." >&2
  exit 1
fi

staging_dir="$(mktemp -d)"
cleanup() {
  rm -rf "$staging_dir"
}
trap cleanup EXIT

MIHOMO_BINARY="$mihomo_binary" python3 "$script_dir/render_config.py" "$input_path" "$staging_dir/bundle" --config-dir "$config_dir" --interface "$default_interface"

"$mihomo_binary" -t -d "$staging_dir/bundle" >/dev/null
plutil -lint "$staging_dir/bundle/local.mihomo.ai-static-egress.plist" >/dev/null
plutil -lint "$staging_dir/bundle/local.mihomo.ai-static-egress-ipv6.plist" >/dev/null
zsh -n "$staging_dir/bundle/mihomo-ai-static-egress-ipv6"
zsh -n "$staging_dir/bundle/mihomo-ai"

network_service="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["network_service"])' "$staging_dir/bundle/metadata.json")"
timestamp="$(date +%Y%m%d-%H%M%S)"
backup_dir="$config_dir/backups/$timestamp"

sudo -v
sudo mkdir -p "$config_dir/providers" "$backup_dir" /usr/local/libexec
sudo chmod 700 "$config_dir" "$backup_dir"

for existing in "$config_dir/config.yaml" /Library/LaunchDaemons/local.mihomo.ai-static-egress.plist /Library/LaunchDaemons/local.mihomo.ai-static-egress-ipv6.plist /usr/local/libexec/mihomo-ai-static-egress-ipv6; do
  if [[ -e "$existing" ]]; then
    sudo cp -p "$existing" "$backup_dir/"
  fi
done

sudo cp "$staging_dir/bundle/config.yaml" "$config_dir/config.yaml"
sudo chown root:wheel "$config_dir/config.yaml"
sudo chmod 600 "$config_dir/config.yaml"

sudo cp "$staging_dir/bundle/mihomo-ai-static-egress-ipv6" /usr/local/libexec/mihomo-ai-static-egress-ipv6
sudo chown root:wheel /usr/local/libexec/mihomo-ai-static-egress-ipv6
sudo chmod 755 /usr/local/libexec/mihomo-ai-static-egress-ipv6

sudo cp "$staging_dir/bundle/local.mihomo.ai-static-egress.plist" /Library/LaunchDaemons/local.mihomo.ai-static-egress.plist
sudo cp "$staging_dir/bundle/local.mihomo.ai-static-egress-ipv6.plist" /Library/LaunchDaemons/local.mihomo.ai-static-egress-ipv6.plist
sudo chown root:wheel /Library/LaunchDaemons/local.mihomo.ai-static-egress.plist /Library/LaunchDaemons/local.mihomo.ai-static-egress-ipv6.plist
sudo chmod 644 /Library/LaunchDaemons/local.mihomo.ai-static-egress.plist /Library/LaunchDaemons/local.mihomo.ai-static-egress-ipv6.plist

mkdir -p "$HOME/.local/bin"
cp "$staging_dir/bundle/mihomo-ai" "$HOME/.local/bin/mihomo-ai"
chmod 700 "$HOME/.local/bin/mihomo-ai"

sudo launchctl bootout system/local.mihomo.ai-static-egress-ipv6 >/dev/null 2>&1 || true
sudo launchctl bootout system/local.mihomo.ai-static-egress >/dev/null 2>&1 || true
sudo launchctl bootstrap system /Library/LaunchDaemons/local.mihomo.ai-static-egress.plist
sudo launchctl bootstrap system /Library/LaunchDaemons/local.mihomo.ai-static-egress-ipv6.plist

ready=false
for _ in {1..75}; do
  if nc -z 127.0.0.1 7890 >/dev/null 2>&1; then
    ready=true
    break
  fi
  sleep 0.2
done

if [[ "$ready" != true ]]; then
  networksetup -setdnsservers "$network_service" empty
  echo "mihomo failed to become ready. Existing files are preserved in the private backup directory." >&2
  exit 1
fi

networksetup -setdnsservers "$network_service" 198.18.0.1
dscacheutil -flushcache

for _ in {1..50}; do
  route6_interface="$(route -n get -inet6 2607:6bc0::10 2>/dev/null | awk '/interface:/{print $2; exit}')"
  if [[ -n "$route6_interface" ]] &&
    ifconfig "$route6_interface" 2>/dev/null | grep -q 'inet 198\.18\.0\.1 '; then
    break
  fi
  sleep 0.2
done

"$script_dir/verify_macos.sh" "$input_path"
echo "installation and verification completed"
