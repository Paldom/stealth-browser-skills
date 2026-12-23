# Camoufox toolchain reference

Checked in December 2026 against the source of `camoucat` 0.5.12 and `camoucore` 0.8.3, the
[upstream README](https://github.com/daijro/camoucat), the
[Python driver reference](https://github.com/CamouBrowser/camoucore/blob/main/python/camoucat/docs/README.md)
and PyPI. Upstream releases several times a week: re-check before you change a pin.

**Contents:** [Which package](#which-package) · [Install matrix](#install-matrix) ·
[Pinning & updates](#pinning--updates) · [Telemetry](#telemetry) ·
[The playwright-cli boundary](#the-playwright-cli-boundary) ·
[Virtual display (Xvfb)](#virtual-display-xvfb) · [GeoIP](#geoip) · [Cleanup](#cleanup) ·
[Project status](#project-status) · [Authorized use](#authorized-use)

## Which package

| PyPI name | What it is | Use it |
| --- | --- | --- |
| [`camoucat`](https://pypi.org/project/camoucat/) | The maintained package, from `daijro/camoucat` | Yes |
| [`camoufox`](https://pypi.org/project/camoufox/) | The old name, marked inactive. From 0.5.11 it holds no code of its own: it installs `camoucat` and keeps `import camoufox` and the `camoufox` command working, with a warning | Only for old code you cannot change yet |
| [`cloverlabs-camoufox`](https://pypi.org/project/cloverlabs-camoufox/) | A fork, archived; last release 0.6.0 in May 2026. It installs its own `camoufox` module, which collides with the old name | No |

What carries over from an older `camoufox` install: the `CAMOUFOX_*` variables are still
read, and the old download folder keeps being used. Replace the package with
`pip uninstall camoufox`, then install `camoucat`.

## Install matrix

| Step | Command | Notes |
| --- | --- | --- |
| Python package | `pip install "camoucat[geoip]==0.5.12"` | Python 3.11 to 3.14. Brings Playwright below 1.63. |
| Browser binary | `python3 -m camoucat fetch` | Downloads the paired build (large, checked against its sha256), the GeoIP database and the data model identities are drawn from. |
| Is it there? | `python3 -m camoucat active` | Prints the build; `(not fetched)` means it is missing. |
| Verify | `python3 -m camoucat version` | Package, Playwright and browser versions, storage paths and sizes. |
| Data folder | `python3 -m camoucat path` | Prints a folder. It can exist without a browser in it. |

Without `fetch`, the first launch downloads the browser by itself. The scripts of these
skills check first and stop instead.

The CLI commands are: `active`, `defaults`, `fetch`, `gpu-setup`, `gpu-xorg-config`,
`list`, `path`, `remove`, `server`, `set`, `sync`, `test`, `version`.

License note: the pip packages declare **MIT**; the browser build is **MPL-2.0**; `myuri`,
the dependency behind `humanize`, is **LGPL-3.0-or-later**.

## Pinning & updates

One number pins everything: each `camoucat` release fixes its launcher (`camoucore`) and
names the one browser build it was tested with. `fetch` installs that build, also when it
is a prerelease, and every launch uses it.

`camoucat set official/stable` leaves the pairing: it follows the newest stable build, and
each launch warns that the build differs. Go back with:

```bash
python3 -m camoucat set --release
python3 -m camoucat fetch
```

After any update, re-run the `camoufox` skill's canary before relying on the browser. A
profile with a pinned identity warns when the version changed.

## Telemetry

On by default. Every ten minutes and when the browser closes, it sends to the project's
server: per anti-bot service (Cloudflare, DataDome and others) how many encounters ended in
success, a challenge or a block; the launcher and browser version; whether the claimed OS is
another one; and the domain of the proxy provider. Upstream says it never sends URLs, page
content, cookies, IP addresses or proxy logins.

The scripts of these skills turn it off. To turn it off everywhere, set `DO_NOT_TRACK=1` or
`CAMOUCAT_TELEMETRY=0`, or pass `telemetry=False`.

## The playwright-cli boundary

`playwright-cli` (`@playwright/cli`, Microsoft — docs at
[playwright.dev/agent-cli](https://playwright.dev/agent-cli/introduction)) is a token-efficient
browser CLI with installable agent skills:

```bash
npm install -g @playwright/cli@0.1.17      # verify: playwright-cli --version
playwright-cli install --skills            # writes its agent skills into this project
playwright-cli install-browser --with-deps # its own Chromium (NOT Camoufox)
```

**Versions.** Camoufox supports Playwright below 1.63. playwright-cli 0.1.17 bundles 1.62;
0.1.18 and later bundle 1.63 or newer. The request to support newer versions is
[open upstream](https://github.com/daijro/camoucat/issues/1285).

**It can drive Camoufox by launching it, not by attaching.**

*Attaching does not work.* `attach --cdp` is Chromium-only. `attach --endpoint` reaches a
Camoufox server but fails:

```
$ playwright-cli attach --endpoint=ws://localhost:PORT/PATH -s=camoufox
Error: unable to connect to a browser that does not have any contexts
```

A Playwright browser-server hands each connecting client its own isolated, context-less
browser, and playwright-cli's `attach` refuses one with no contexts, even with a context
open on another client.

*Launching works.* playwright-cli's config takes Playwright `launchOptions`, and
`launch_options()` returns exactly those (executable path, args, env, Firefox prefs). The
`camoufox` skill's `scripts/pwcli_config.py` writes the config:

```bash
python3 <camoufox skill>/scripts/pwcli_config.py --out .camoufox/pwcli.json --os macos
npx --yes @playwright/cli@0.1.17 -s=camoufox open https://example.com --browser firefox --config .camoufox/pwcli.json
npx --yes @playwright/cli@0.1.17 -s=camoufox snapshot
```

Use that script rather than writing the output of `launch_options()` yourself: its `env` is a
copy of your whole environment, API keys included, and the script passes on only what a
browser needs.

The launch was last run end to end in July 2026, with playwright-cli 0.1.5 and Camoufox
0.5.4. For the versions pinned here, the package sources and the generated config were
checked, not a running browser.

Trade-off vs the Python wrapper: this path has no `humanize` and no pinned, persistent
profile; `--geoip`/`--proxy`/`--os` carry over. For logins use the Python API (the
`camoufox` skill).

## Virtual display (Xvfb)

`headless="virtual"` runs a headed browser inside an Xvfb virtual display on Linux. Upstream
has deprecated it: `headless=True` needs no display and draws on the GPU where there is one,
while Xvfb always renders in software. If you still need it:

```bash
# Debian/Ubuntu
sudo apt-get update && sudo apt-get install -y xvfb
# Fedora: sudo dnf install -y xorg-x11-server-Xvfb   |   Arch: sudo pacman -S xorg-server-xvfb
```

macOS and Windows do not use Xvfb.

## GeoIP

`geoip=True` derives longitude, latitude, timezone, country, locale and the WebRTC IP from
the outbound IP so those values agree with your proxy. It needs the `[geoip]` extra; behind a
proxy it is then on by itself. If an address is not in the database, set `locale=`
explicitly rather than leaving it mismatched.

## Cleanup

```bash
python3 -m camoucat remove            # everything that was downloaded (asks first)
python3 -m camoucat remove --select   # pick one browser build
python3 -m camoucat remove -y         # no question asked
```

## Project status

Most browser builds are still labelled beta, and several can appear in one week. Plan for
occasional breakage, keep the pin, and use the `camoufox` skill's canary as your regression
check.

## Authorized use

These skills provide a real browser with human-like input — capability-neutral
technology. Use them only against properties you own or are authorized to test,
and for lawful, privacy-respecting browsing. Honor Terms of Service and
`robots.txt`, do not defeat access controls you have no right to bypass, and do
not use them for fraud, credential abuse, mass account creation, or
denial-of-service. You are responsible for how you use them.
