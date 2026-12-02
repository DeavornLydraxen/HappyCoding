# Private input schema

The only required user-supplied network values are the airport subscription and static proxy details. Names and filters are optional customizations.

## Required fields

- `subscription_url` contains the complete airport subscription URL.
- `static_proxy.type` is `socks5` or `http`.
- `static_proxy.server` is the static proxy hostname or IP address.
- `static_proxy.port` is an integer from 1 through 65535.

`static_proxy.username` and `static_proxy.password` may be omitted only when the provider does not require authentication.

The subscription endpoint must return a Clash or mihomo-compatible proxy provider payload when requested with the `mihomo` user agent. A base64-only legacy subscription must be converted by the provider before use.

## Strongly recommended field

- `static_proxy.expected_exit_ip` is the public egress IP expected from the static proxy. Verification is weaker when this is omitted.

Treat the expected exit IP as private input even though the generated live config does not store it.

## Optional customization

- `names.provider`
- `names.relay_group`
- `names.static_proxy`
- `names.ai_group`
- `names.direct_group`
- `relay.filter` as a regular expression applied to subscription node names
- `relay.test_url`
- `relay.interval`
- `network_service`, normally `Wi-Fi`
- `direct_test_url`
- `extra_ai_domains`
- `extra_ai_process_names`
- `extra_ai_process_path_regex`

Names must be unique and cannot use built-in policy names such as `DIRECT`, `REJECT`, or `PASS`.

## Static HTTP proxy options

For an HTTP proxy, the following fields are optional.

- `static_proxy.tls`
- `static_proxy.skip_cert_verify`

For a SOCKS5 proxy, `static_proxy.udp` defaults to true.

## File permissions

Keep the real input outside the skill directory.

```bash
cp assets/example-input.json ~/private-mihomo-input.json
chmod 600 ~/private-mihomo-input.json
```

Do not commit, attach, or paste the populated file into chat.
