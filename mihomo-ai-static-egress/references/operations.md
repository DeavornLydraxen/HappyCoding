# macOS operations

## Architecture

The generated configuration uses one provider, one automatic relay group, one static proxy, one fail-closed AI group, and one direct group.

```text
AI application or domain
  -> mihomo TUN
  -> airport relay group
  -> static proxy
  -> AI destination

all other traffic
  -> mihomo TUN
  -> DIRECT
  -> local or company network
```

The relay group is a `url-test` group over subscription nodes matching `relay.filter`. It contains no DIRECT option. The static proxy uses `dialer-proxy` to force its connection through that relay group.

## Installation

```bash
scripts/install_macos.sh /absolute/path/to/private-input.json
```

The installer performs these operations.

- Detects the default interface and Homebrew prefix.
- Installs mihomo through Homebrew when needed.
- Renders into a private temporary directory.
- Validates before replacing live files.
- Backs up existing config and daemon files.
- Installs a root mihomo LaunchDaemon.
- Installs an IPv6 route watcher LaunchDaemon.
- Sets the configured macOS network service DNS to `198.18.0.1`.
- Installs `~/.local/bin/mihomo-ai` for start, stop, status, and check.

The installer never echoes the rendered configuration or private input.

## Verification

```bash
scripts/verify_macos.sh /absolute/path/to/private-input.json
```

Run verification after installation, subscription renewal, network-interface changes, and mihomo upgrades.

The verifier intentionally bypasses HTTP proxy environment variables. It confirms TUN behavior rather than relying on the mixed proxy port.

## Recovery

Installer backups are stored under the Homebrew mihomo configuration directory in `backups/<timestamp>`. They may contain secrets and must remain mode 700.

The generated manager restores DHCP DNS before stopping the root service.

```bash
~/.local/bin/mihomo-ai stop
~/.local/bin/mihomo-ai start
~/.local/bin/mihomo-ai status
~/.local/bin/mihomo-ai check
```

If installation fails after replacing live files, restore the latest backup before attempting a different configuration. Do not weaken fail-closed groups to regain connectivity.

## Guarantee boundary

Known domains and configured processes are fail-closed. A new AI product using an unknown domain and unknown process identity is classified by the ordinary fallback and therefore uses DIRECT until added to the private input or bundled AI rule list.
