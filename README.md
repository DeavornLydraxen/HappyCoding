# Mihomo AI Static Egress — 安装指南

## 中文说明

### 适用场景与 Skill 能力

这套 Skill 适合同时使用 **Mac 和 iPhone/iOS 环境**，并希望稳定使用 Claude Code、Claude 或 ChatGPT 的用户，包括：

- 已经拥有并订阅 Claude 的账号，希望在 Mac 上直接使用 Claude Code、Claude 网页版或桌面版。
- 已有 Claude 账号但尚未订阅，希望先按本文推荐路径完成订阅，再使用 Claude Code。
- 希望 ChatGPT、Claude 及相关 API/CLI 流量固定经过机场和静态出口，同时让普通网络流量继续使用公司或本地网络。
- 需要在 iPhone 上完成 Claude 登录或订阅，并希望订阅期间的手机网络地区和出口保持一致。

用户提供机场订阅和静态代理信息后，ChatGPT/Codex 可以调用本 Skill，在目标 Mac 上自动安装并配置 mihomo、TUN、Fake-IP DNS、IPv4/IPv6 防漏、链式代理和开机启动。部署完成后的目标链路是：

```text
Mac 上已识别的 AI 流量
本机 -> mihomo TUN -> 机场节点 -> 静态 IP/代理 -> ChatGPT 或 Claude

普通及未匹配流量
本机 -> mihomo TUN -> DIRECT -> 公司或本地网络
```

已经订阅 Claude 的用户可以直接进入 Skill 安装流程。已有 Claude 账号但尚未订阅的用户，可以参考下文“Claude 账号订阅与 iPhone 网络说明”，通过匹配账号地区的 Apple ID、礼品卡和 iOS 官方应用完成订阅，并在 iPhone 上单独使用 Stash/YAML 保持目标出口。Mac 上的本 Skill 不会自动配置 iPhone，也不会代替用户注册账号、购买礼品卡或完成支付。

Skill 对已收录 AI 域名和已配置进程执行失败关闭，不会在代理故障时自动回退到 DIRECT；未来未知的域名或程序仍需要补充规则。

### 最简单的使用方式

下载 ZIP 后：

1. 在 macOS 的 ChatGPT 桌面端把 ZIP 安装成 Skill。
2. 新建一个具备本机文件和终端权限的 ChatGPT Work 或 Codex 会话。
3. 在对话中调用这个 Skill，并告诉 AI 私密输入文件的本机路径。
4. AI 自动完成检查、备份、mihomo 安装、链式代理、TUN、开机启动和验证。

普通 ChatGPT 网页或手机聊天如果没有本机终端权限，就不能直接安装本机 TUN、修改 DNS 或创建 root LaunchDaemon。请使用运行在目标 Mac 上并具备本机工具权限的 ChatGPT 桌面端 Work/Codex 会话。

### 使用前提

- 目标电脑是 macOS。
- ChatGPT 账号和工作区已启用 Skills，并允许上传 Skill。
- 使用 ChatGPT 桌面端，并进入能够访问目标 Mac 文件和终端的 Work/Codex 会话。
- 用户拥有 macOS 管理员权限。
- 电脑已连接可用的公司网络或本地网络。

如果 ChatGPT 侧边栏中没有 Skills 或“Upload from your computer”，通常表示当前账号、工作区版本或管理员策略尚未开放该功能。

### 只需要准备哪些信息

| 字段 | 状态 | 内容 |
| --- | --- | --- |
| `subscription_url` | **必填项** | 完整的 Clash/mihomo 格式机场订阅链接 |
| `static_proxy.type` | **必填项** | `socks5` 或 `http` |
| `static_proxy.server` | **必填项** | 静态代理域名或 IP |
| `static_proxy.port` | **必填项** | 静态代理端口，范围 1–65535 |
| `static_proxy.username` | **条件必填项** | 静态代理要求账号认证时必填；无认证时可删除 |
| `static_proxy.password` | **条件必填项** | 静态代理要求账号认证时必填；无认证时可删除 |
| `static_proxy.expected_exit_ip` | **强烈建议项** | 用于确认最终出口等于购买的静态 IP |
| 代理组名称、节点过滤、额外 AI 域名和进程 | 可选项 | Skill 已提供默认值，可按需修改 |

因此，通常需要准备：机场订阅链接，以及静态代理的协议、域名或 IP、端口和账号密码。账号密码仅在代理商要求认证时必填。为了严格确认最终出口，建议同时填写预期静态出口 IP。

### 静态 IP 购买示例

静态 IP 链接：[打开 Kookeey用户中心](https://www.kookeey.net/clientarea/#/user/login)

购买路径：

1. 登录用户中心。
2. 在左侧选择 **静态数据中心代理**。
3. 进入 **购买静态数据中心代理**。
4. **需求国家**选择美国；需要指定地区时可选择对应州或城市。
5. **IP 授权类型**选择独享。
6. **交付协议**优先选择 Socks5；如果购买 Http(s)，私密输入中的 `static_proxy.type` 必须填写 `http`。
7. **使用环境**通常选择通用，线路账密模式、带宽和专线加速入口按实际需要选择。
8. UDP 选项应与私密输入中的 `static_proxy.udp` 保持一致：购买时关闭 UDP 就填写 `false`，启用 UDP 就填写 `true`。
9. 完成购买后，在 **已购线路明细** 中取得服务器域名或 IP、端口、用户名、密码和实际静态出口 IP，分别填写到输入模板对应字段。

购买页面示例：

![Kookeey 静态数据中心代理购买页面](mihomo-ai-static-egress/assets/pic.png)

[图片未显示时，点击直接查看购买页面截图](mihomo-ai-static-egress/assets/pic.png)

购买完成后，**已购线路明细** 与输入模板的对应关系如下：

| 已购线路明细字段 | 输入模板字段 |
| --- | --- |
| `Protocol` | `static_proxy.type`，`socks5` 对应 `socks5`，Http(s) 对应 `http` |
| `Inbound Domain` 或 `Inbound IP` | `static_proxy.server` |
| `Proxy Port` | `static_proxy.port` |
| `User/Pass` | `static_proxy.username` 和 `static_proxy.password` |
| `Outbound IP` | `static_proxy.expected_exit_ip` |


已购线路明细示例：

![Kookeey 已购静态代理线路字段说明](mihomo-ai-static-egress/assets/pic2.png)

[第二张图片未显示时，点击直接查看已购线路明细截图](mihomo-ai-static-egress/assets/pic2.png)

Kookeey 是第三方服务商示例，并非使用本 Skill 的强制要求。其他能够提供 `socks5` 或 `http` 静态代理，并给出服务器、端口及认证信息的服务商也可以使用。

### Claude 账号订阅与 iPhone 网络说明

一种相对稳定的 Claude 订阅参考方式是：准备美区 Apple ID，使用与账号地区匹配的 Apple 礼品卡充值，然后通过 iPhone 上的 Claude 官方应用完成 iOS 订阅。实际可用地区、价格、充值和订阅规则以 Apple 与 Anthropic 当时公布的政策为准。

需要特别区分 Mac 和 iPhone：

- **Mac 上的 Claude 网页版、桌面版和 Claude Code**：由本 Skill 安装的 mihomo TUN 和静态出口链路负责。
- **iPhone 上的 App Store 和 Claude 应用**：Mac 上的 mihomo 不能自动接管手机流量，需要在 iPhone 上单独安装 Stash，并导入经过检查、能够把 Apple/Claude 相关流量送往目标静态出口的 YAML 配置。

在 iPhone 开始登录、充值或订阅前，应先启动 Stash、确认对应配置已经生效，并通过可信的 IP 查询页面确认手机当前公网出口与预期静态 IP 一致。订阅过程中尽量不要频繁切换网络、地区或出口。Stash YAML 需要与实际机场节点和静态代理信息匹配，不能直接假设 macOS mihomo 配置可以原样用于 iOS。

固定网络出口只能提升网络地区的一致性，不能单独保证账号或支付一定成功。请使用本人合法持有的 Apple ID、礼品卡和 Claude 账号，并遵守 Apple、Anthropic 及所在地的适用规则。

如果仍不清楚账号订阅、Stash 或 YAML 配置方式，可以扫描下方二维码添加微信好友咨询：NumoonDum

<p align="center">
  <img src="mihomo-ai-static-egress/assets/pic3.png" alt="微信联系方式二维码" width="320">
</p>

[二维码未显示时，点击直接查看微信联系方式图片](mihomo-ai-static-egress/assets/pic3.png)


### 第一步：在 ChatGPT 中安装 Skill

在 ChatGPT 桌面端依次打开：

**Plugins → Skills → Add → Upload from your computer**

选择下载好的 `mihomo-ai-static-egress.zip`。等待安全扫描完成并显示已安装，然后新建一个会话。

如果扫描结果是 **Needs Review**，请先查看并确认 Skill 中的本机脚本和权限说明；如果显示 **Blocked**，该工作区不能运行此 Skill，需要联系管理员处理，不能通过普通聊天绕过。

不要只把 ZIP 作为普通聊天附件发送；必须先通过 Skills 页面安装，ChatGPT 才会把它当作可调用的 Skill。

### 第二步：通过对话准备私密输入

如果还没有输入文件，在 ChatGPT 会话中发送：

```text
请使用 @mihomo-ai-static-egress。
我还没有私密输入文件。请在本机根据 Skill 的 example-input.json 创建一个权限为 600 的私密输入文件，
告诉我本机文件路径，并只提示我填写必填项和条件必填项。
不要在聊天回复中显示、复述或记录订阅链接、静态代理地址、账号、密码和预期出口 IP。
如果环境支持，请在本地编辑器中打开该文件；等我确认填写完成后，再继续自动安装和验证。
```

ChatGPT 会在本机创建模板。模板内的 `_field_requirements` 已用中英文标明必填状态，渲染器会忽略该说明对象。用户只需在本地填写真实值，不需要自己编写 mihomo 配置。

如果已经准备好私密输入文件，可以跳过这一轮，直接告诉 AI 文件的绝对路径。推荐让真实输入只保存在本机，不要把订阅链接和密码直接粘贴到聊天中。

### 第三步：一句话让 ChatGPT 自动安装

填写完成后，在同一个具备本机权限的会话中发送：

```text
请使用 @mihomo-ai-static-egress。
我的私密输入文件在：/你的/绝对路径/private-mihomo-input.json

请直接在这台 Mac 上完成整套安装和验证：
检查现有代理和端口冲突，安全备份现有配置，安装或复用 Homebrew 与 mihomo，
生成并验证配置，启用 TUN、Fake-IP DNS、IPv4/IPv6 防漏、进程识别和流量嗅探，
安装开机自动启动的 root LaunchDaemon，并验证 AI 流量经过“本机 -> 机场 -> 静态代理 -> AI 服务”，
其他流量使用 DIRECT 和公司/本地网络。

禁止在回复中显示任何订阅、代理地址、账号、密码或预期出口 IP。
如果发现未知代理、端口冲突或无法安全接管的现有服务，请停止修改并告诉我冲突，不要强行覆盖。
安装完成后只报告检查项目的通过、失败或警告，以及我需要处理的问题。
```

在 ChatGPT 中使用 `@mihomo-ai-static-egress` 选择 Skill；在 Codex 会话中可以使用 `$mihomo-ai-static-egress`。

当 macOS 要求管理员密码时，只在 macOS 系统弹窗或本机终端提示中输入。不要把管理员密码发送到聊天里。系统或 ChatGPT 仍可能要求用户确认高权限操作，这是正常的安全边界。

### ChatGPT 会自动完成什么

- 检查 macOS、Homebrew、mihomo、默认网卡、DNS、端口和已有代理服务。
- 在修改前备份现有 mihomo 配置和 LaunchDaemon。
- 从机场订阅加载节点，并自动选择符合过滤条件的可用中继节点。
- 让静态代理通过机场中继拨号，形成链式代理。
- 让已识别的 AI 域名、API、桌面应用和 CLI 使用静态出口。
- 让普通和未匹配流量通过 `DIRECT` 使用公司或本地网络。
- 启用 TUN、Fake-IP DNS、IPv4/IPv6 捕获、进程规则和流量嗅探。
- 安装 root LaunchDaemon，实现开机自动启动。
- 运行 mihomo 配置检查和端到端出口验证。
- 遇到机场或静态代理故障时让已识别 AI 流量失败关闭，不回退到 DIRECT。

### 安装完成后如何继续对话

以后不需要手工运行维护命令，可以继续调用同一个 Skill：

```text
请使用 @mihomo-ai-static-egress，检查我当前的 TUN、DNS、IPv4/IPv6 路由、开机启动和 AI 静态出口是否正常。不要显示隐私值。
```

机场订阅过期时：

```text
请使用 @mihomo-ai-static-egress。我的新私密输入文件在：/你的/绝对路径/private-mihomo-input-new.json。
请只更新机场订阅相关配置，保留静态代理和策略原则，然后重新安装并完成全部验证。不要显示隐私值。
```

新增 AI 网站或应用时：

```text
请使用 @mihomo-ai-static-egress，把这个新的 AI 网站或应用加入静态出口规则，保持非 AI 流量 DIRECT，并重新验证防漏规则。
```

### 安全与能力边界

- 真实订阅、静态代理地址、账号和密码不得放进 Skill ZIP，也不要提交到 Git。
- 推荐只把私密输入文件的本机绝对路径告诉 AI，不在聊天中粘贴文件内容。
- AI 策略组和机场中继组不包含 `DIRECT`，已识别 AI 链路故障时会失败关闭。
- 普通流量和未匹配流量使用只包含 `DIRECT` 的策略组。
- Skill 可以保证已收录域名和已配置进程遵循该链路，但无法无条件识别未来未知的 AI 域名或未知程序。发现新服务后，应通过对话把域名或进程规则加入配置。
- 如果没有填写 `expected_exit_ip`，仍可安装，但只能证明 ChatGPT 与 Claude 使用了同一个代理出口，无法严格证明它等于购买的指定静态 IP。

官方 Skills 使用说明：[Skills in ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) 和 [Build skills](https://learn.chatgpt.com/docs/build-skills)。

---

## English Guide

### Intended use and capability

This Skill is intended for users working across **Mac and iPhone/iOS environments** who want to use Claude Code, Claude, or ChatGPT. It supports users who already have an active Claude subscription and users who have a Claude account but still need to subscribe.

After the user supplies an airport subscription and static-proxy details, ChatGPT or Codex can use the Skill to install and configure mihomo, TUN, Fake-IP DNS, IPv4/IPv6 leak protection, chained egress, and startup services on the target Mac. Recognized AI traffic follows `Mac -> mihomo TUN -> airport relay -> static proxy/IP -> ChatGPT or Claude`; ordinary and unmatched traffic remains DIRECT through the company or local network.

Users with an active Claude subscription can proceed directly to Skill installation. Users who still need a subscription can follow the later “Claude subscription and iPhone networking” section. The iPhone path requires a separate Stash/YAML configuration; this macOS Skill does not configure the phone, register accounts, purchase gift cards, or complete payments.

Known AI domains and configured processes fail closed. New, unknown domains or applications require additional rules.

### The shortest workflow

Downloading the ZIP is not enough to let an arbitrary browser chat modify the Mac. The intended workflow is:

1. Install the ZIP as a Skill in the ChatGPT desktop app on the target Mac.
2. Start a ChatGPT Work or Codex conversation with local filesystem and terminal access.
3. Invoke the Skill and provide the absolute path to the private input file.
4. Let the AI inspect, back up, install, configure, and verify everything.

A browser-only or mobile ChatGPT conversation without local terminal access cannot install a TUN interface, change macOS DNS, or create root LaunchDaemons. Direct conversational installation requires a local-capable ChatGPT desktop Work/Codex session.

### Requirements

- macOS on the target computer.
- ChatGPT Skills and skill uploading enabled for the account and workspace.
- The ChatGPT desktop app with a Work/Codex session that can access the target Mac.
- macOS administrator access.
- A working company or local network.

### Required private information

| Field | Status | Value |
| --- | --- | --- |
| `subscription_url` | **Required** | Complete Clash/mihomo-compatible airport subscription URL |
| `static_proxy.type` | **Required** | `socks5` or `http` |
| `static_proxy.server` | **Required** | Static proxy hostname or IP address |
| `static_proxy.port` | **Required** | Port from 1 through 65535 |
| `static_proxy.username` | **Conditionally required** | Required only when the proxy uses authentication |
| `static_proxy.password` | **Conditionally required** | Required only when the proxy uses authentication |
| `static_proxy.expected_exit_ip` | **Strongly recommended** | Strictly verifies the purchased static exit |
| Names, filters, extra domains, and process rules | Optional | Safe defaults are included |

### Static IP purchase example

Promotional link: [Open the Kookeey user portal](https://www.kookeey.net/clientarea/#/user/login)

After signing in, choose **Static Data Center Proxy** in the left sidebar, open **Purchase Static Data Center Proxy**, select the United States and an exclusive IP, and preferably choose Socks5. If Http(s) is purchased, set `static_proxy.type` to `http`. Match the purchased UDP option with `static_proxy.udp`. After purchase, open the purchased-line details and copy the server hostname or IP, port, username, password, and actual static exit IP into the corresponding input fields.

[View the included purchase-page screenshot](mihomo-ai-static-egress/assets/pic.png)

The purchased-line fields map to the private input as follows: `Protocol` maps to `static_proxy.type`; `Inbound Domain` or `Inbound IP` maps to `static_proxy.server`; `Proxy Port` maps to `static_proxy.port`; `User/Pass` maps to `static_proxy.username` and `static_proxy.password`; and `Outbound IP` maps to `static_proxy.expected_exit_ip`. `Proxy ID` is only the provider's internal identifier and must not be used as the proxy server.

[View the redacted purchased-line details screenshot](mihomo-ai-static-egress/assets/pic2.png)

Kookeey is an optional third-party example. Any provider that supplies a compatible `socks5` or `http` static proxy and the required connection details may be used.

### Claude subscription and iPhone networking

One reference approach is to use a US-region Apple ID, redeem an Apple gift card that matches the account region, and subscribe through the official Claude iOS application. Current availability, pricing, redemption, and subscription rules remain subject to Apple and Anthropic policies.

The Mac and iPhone paths are separate. This Skill configures mihomo TUN for Claude web, desktop, and Claude Code traffic on the Mac. It cannot automatically control iPhone traffic. On an iPhone, install Stash separately and import a reviewed YAML configuration that routes the relevant Apple and Claude traffic through the intended static exit. Before signing in, redeeming a gift card, or subscribing, confirm through a trusted IP-check page that the phone is using the expected public static IP.

A consistent network exit does not guarantee account or payment success. Use legitimately owned accounts and payment instruments and follow applicable Apple, Anthropic, and local rules.

For help with the subscription, Stash, or YAML configuration, use the included WeChat contact image: [view the WeChat QR code](mihomo-ai-static-egress/assets/pic3.png).

### Install the Skill in ChatGPT

In the ChatGPT desktop app, open:

**Plugins → Skills → Add → Upload from your computer**

Select `mihomo-ai-static-egress.zip`, wait for the security scan and installation to complete, and then start a new local-capable conversation. Do not merely attach the ZIP to an ordinary chat.

If the scan reports **Needs Review**, inspect and approve the local scripts and permission requirements first. If it reports **Blocked**, the workspace cannot run the Skill; contact the administrator instead of trying to bypass the restriction through ordinary chat.

### Ask ChatGPT to prepare the private input

If no private input file exists yet, send:

```text
Use @mihomo-ai-static-egress.
Create a mode-600 private input file on this Mac from the Skill's example-input.json.
Tell me its local path and ask me to fill only required and conditionally required fields.
Do not display or repeat subscription URLs, proxy addresses, usernames, passwords, or the expected exit IP in chat.
If supported, open the file in a local editor. Wait for me to confirm that it is complete before installing anything.
```

Fill the real values locally. The `_field_requirements` object in the template labels every field and is ignored by the renderer. If a private file already exists, skip this conversation and provide only its absolute local path.

### Ask ChatGPT to install everything

After the file is ready, send:

```text
Use @mihomo-ai-static-egress.
My private input file is at: /absolute/path/private-mihomo-input.json

Install and verify the complete configuration on this Mac. Inspect conflicts, back up safely, install or reuse Homebrew and mihomo,
enable TUN, Fake-IP DNS, IPv4/IPv6 leak protection, process matching and sniffing, install root LaunchDaemons for startup,
route recognized AI traffic through host -> airport relay -> static proxy -> AI service, and keep all other traffic DIRECT.

Never display secrets. Stop and report the issue instead of overwriting an unknown proxy or weakening fail-closed rules.
Report only pass, fail, warning, and required user actions when complete.
```

Use `@mihomo-ai-static-egress` in ChatGPT. In Codex, use `$mihomo-ai-static-egress`.

If macOS requests administrator authentication, enter the password only in the macOS system prompt or local terminal prompt, never in chat. The system may still request confirmation for privileged operations.

### What the AI handles

- Host, network, port, DNS, and existing-proxy inspection.
- Safe backups before replacement.
- mihomo installation and configuration validation.
- Airport relay selection and static-proxy chaining.
- TUN, Fake-IP DNS, IPv4/IPv6 capture, process matching, and sniffing.
- Fail-closed AI groups with no DIRECT fallback.
- DIRECT-only routing for ordinary and unmatched traffic.
- Root LaunchDaemons for startup.
- End-to-end AI and direct-exit verification.

### Follow-up through conversation

Use the same Skill to audit the current setup, replace an expired subscription from a new private input path, or add a newly identified AI domain or process. No manual management commands are required.

### Security and guarantee boundary

- Never put real subscription or proxy credentials in the Skill ZIP or a Git repository.
- Prefer giving the AI only the absolute path to a local private file instead of pasting secrets into chat.
- Known AI domains and configured processes fail closed through the airport and static proxy chain.
- Ordinary and unmatched traffic uses DIRECT.
- Unknown future domains or process identities cannot be classified automatically until added.
- Without `expected_exit_ip`, installation can proceed, but strict ownership of the purchased static exit cannot be verified.

Official references: [Skills in ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) and [Build skills](https://learn.chatgpt.com/docs/build-skills).
