---
name: mihomo-ai-static-egress
description: Install, configure, renew, or audit mihomo on macOS so recognized AI traffic is fail-closed through an airport relay and authenticated static egress, while all other traffic uses DIRECT. Use for TUN routing, Fake-IP DNS, launchd startup, subscription replacement, and end-to-end leak checks.
---

# Mihomo AI Static Egress

Build a macOS configuration with these invariants.

- Known AI domains and configured AI application processes use one static proxy.
- The static proxy dials through an airport relay group.
- Neither the AI group nor relay group contains DIRECT.
- Ordinary and unmatched traffic uses a group containing only DIRECT.
- TUN, Fake-IP DNS, process matching, TLS/HTTP/QUIC sniffing, and IPv6 capture are enabled.
- A failed AI chain fails closed instead of falling back to the company or local network.

This skill cannot classify an unknown future service as AI without a matching domain or process rule. Preserve that boundary whenever reporting guarantees.

## Secret handling

Treat the subscription URL, static proxy server, username, password, and tokens as secrets.

- Work from a local input JSON file with mode 600.
- Never print the input file, rendered config, provider URL, credentials, or token-bearing URLs.
- Redact command output before showing it.
- Keep real input and generated live configuration outside this skill folder.
- Use only the fake values in [assets/example-input.json](assets/example-input.json) in examples and tests.
- Do not copy an existing mihomo configuration into this skill.

Read [references/input-schema.md](references/input-schema.md) when collecting or validating user input. Read [references/operations.md](references/operations.md) before installation, renewal, recovery, or auditing.

## Conversation-first interaction

Prefer completing the workflow through the user's ChatGPT or Codex conversation instead of asking them to run shell commands manually.

- If the user has no input file, copy [assets/example-input.json](assets/example-input.json) to a private local path with mode 600. Tell the user only the path and which fields are required; never echo the file contents or secrets in chat. When supported, open it in a local editor and wait for the user to confirm completion.
- If the user supplies a local input path, validate its permissions and use it without printing it.
- If the user supplies an attachment, copy it to a private local temporary path, set mode 600, and validate it before use. Warn that a local-only file path is preferable for secrets.
- A browser-only or mobile chat without access to the target Mac cannot install TUN, DNS, or root LaunchDaemons. State that boundary and direct the user to a local-capable ChatGPT desktop Work/Codex session.
- Ask the user to enter administrator credentials only into the macOS system or local terminal prompt, never into chat.

## Workflow

1. Confirm the host is macOS. This package does not install system networking services on other operating systems.
2. Copy [assets/example-input.json](assets/example-input.json) to a private working path and set mode 600.
3. Populate the subscription and static proxy fields. Group names are user-defined and may retain the defaults.
4. Add extra domains or process rules only when the user identifies another AI service or application.
5. Inspect existing mihomo processes, LaunchDaemons, DNS, default interface, and config paths without revealing their contents.
6. If Homebrew is absent, install it from the official Homebrew installer only when the user has authorized installation. Then run [scripts/install_macos.sh](scripts/install_macos.sh) with the private input file.
7. The installer backs up existing files, renders a new config, validates it with mihomo, installs root LaunchDaemons, sets Fake-IP DNS, and starts the services.
8. Run [scripts/verify_macos.sh](scripts/verify_macos.sh) with the same input file.
9. Report only service state, route state, direct exit IP, AI exit IP, and pass/fail results. Never report secrets.

The user's request to install or reconfigure authorizes the corresponding local changes. A request to draft, package, inspect, or explain does not authorize applying the installer.

## Renewal

For an expired airport subscription, copy the private input file to a new private file and replace only `subscription_url`. Preserve static credentials and names unless the user changes them. Re-run the installer and verifier. The relay group uses URL testing across subscription nodes that match `relay.filter`, so a fixed node name is optional.

If verification fails, keep AI traffic fail-closed. Do not add DIRECT to the AI or relay groups as a workaround.

## Validation requirements

Before completion, verify all of the following.

- The config passes `mihomo -t`.
- Both LaunchDaemons are running.
- IPv4 and global IPv6 routes point to the mihomo TUN interface.
- The system DNS points to `198.18.0.1` and AI DNS answers use Fake-IP.
- ChatGPT and Anthropic checks return the expected static exit IP when supplied.
- The ordinary exit differs from the expected static exit.
- Google and the configured direct test URL remain reachable through DIRECT.
- The AI group contains only the static proxy.
- The static proxy has `dialer-proxy` set to the relay group.
- The relay group has no DIRECT fallback.
- The ordinary and fallback group contains only DIRECT.

If the static exit cannot be confirmed, state that the configuration is installed but unverified. Never claim a percentage guarantee for services or applications that are absent from the domain and process rules.
