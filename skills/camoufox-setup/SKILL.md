---
name: camoufox-setup
description: Installs and verifies the Camoufox stealth-browser toolchain — the camoufox[geoip] pip package, its Firefox browser binary via `camoufox fetch`, and the playwright-cli agent skills. Use when Camoufox is missing or setup fails, e.g. 'set up camoufox', 'install the stealth browser', 'camoufox fetch failed'. Not for launching, resuming, serving, or detection-testing a browser.
---

# camoufox-setup

Get the [Camoufox](https://github.com/daijro/camoucat) toolchain installed and verified on
this machine, idempotently: probe what is present, then install only what is missing.
Camoufox is an anti-detect **Firefox** build driven through Playwright; you install a pip
package and then download its patched browser binary separately.

**It was renamed Camoucat in December 2026.** Install `camoucat`. The old `camoufox`
package is empty now and only pulls in `camoucat`.

**Authorized use only.** This toolchain is for automating sites you own or are
authorized to test, and for privacy-respecting browsing. Respect each site's Terms
of Service and `robots.txt`; do not use it for abuse, mass scraping, or evading
access controls you have no right to bypass. See
[references/toolchain.md](references/toolchain.md).

## When to use / when NOT to use

Use when the environment is missing or broken: the package not importable, the browser
download failing, a fresh machine, or "get the stealth env ready". **Not** for
running a browsing task or resuming a session — that is the `camoufox` skill.

## Workflow

Run everything through the bundled script — it is the deterministic gate.

1. **Probe first (no changes).** See what already exists before touching anything:
   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/setup_check.py"
   ```
   Read the `STATUS <component>: OK|MISSING|WARN|FAIL` lines and the final `RESULT:`.
   `python`, `camoucat_pkg` and `camoucat_browser` are **required**; `playwright_cli` and
   `xvfb` are **optional** and never fail the run.

2. **Install what is missing.** Only if step 1 reported something missing:
   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/setup_check.py" --install
   ```
   This installs the pinned `camoucat[geoip]`, then runs `python3 -m camoucat fetch`, and
   (if `npm` is present) installs the pinned playwright-cli globally with
   `playwright-cli install --skills`, which writes its skills into the current project. Add
   `--required-only` to skip playwright-cli and Xvfb.

3. **Verify.** Re-run step 1; require `RESULT: ok`. Report the package version and the
   browser build. **Do not launch a browser here.**

If a required step fails, read the `FAIL` detail and fix the root cause (Python version,
virtual environment, network/proxy for `fetch`, disk space, permissions) — never fake
success. Full troubleshooting and platform notes are in
[references/toolchain.md](references/toolchain.md).

## What "done" looks like

- `setup_check.py` prints `STATUS camoucat_pkg: OK <ver>`,
  `STATUS camoucat_browser: OK <build>`, and `RESULT: ok` (exit 0).
- You reported both, and made no other changes.

## Gotchas

- **Python 3.11 to 3.14.** On macOS with Homebrew and on most Linux systems pip refuses to
  install into the system Python. Make a virtual environment and run every script of both
  skills with its `python`.
- **The package version is the pin.** Each `camoucat` release is tested with one browser
  build, and `fetch` installs exactly that one. `camoucat set official/stable` does the
  opposite: it leaves the pairing and follows the newest build. If the check reports
  `camoucat_pairing: WARN`, run `python3 -m camoucat set --release`, then `fetch`.
- **Install the `[geoip]` extra.** `geoip=True` fails without it, and a session behind a proxy
  then keeps a timezone and locale that do not match the proxy.
- **Not `cloverlabs-camoufox`.** Its version number is higher, but it is an archived fork
  with no release since May 2026.
- **`fetch` asks the GitHub API** which file to download. On a shared CI runner that hits a
  rate limit; set `GITHUB_TOKEN` there.
- **playwright-cli is optional and must stay at 0.1.17.** Newer ones bundle a Playwright that
  Camoufox does not support. If a newer one is installed, leave it and use
  `npx --yes @playwright/cli@0.1.17` for Camoufox. How the two fit together is in
  references/toolchain.md.
- **Upstream telemetry is on by default** when a browser is driven. Tell the user, and see
  references/toolchain.md for what it sends and how to turn it off everywhere.
- **`headless="virtual"` needs Xvfb (Linux only)** and is deprecated upstream; `headless=True`
  works without a display.
- **Cleanup / disk:** the browser is large. `python3 -m camoucat remove` deletes everything
  that was downloaded; ask before running it.

## References

- [references/toolchain.md](references/toolchain.md) — install matrix, the rename, pinning
  and updates, telemetry, the playwright-cli boundary, Xvfb, GeoIP, cleanup, and the
  authorized-use policy in full.
