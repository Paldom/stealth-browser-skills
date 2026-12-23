# Changelog

All notable changes to this repository's skills are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versioning: [SemVer](https://semver.org) on the plugin manifest
(breaking skill-interface change → major, new skill → minor, fix → patch).

## [Unreleased]

## [0.3.0] - 2026-12-23

### Security
- **The playwright-cli config no longer contains your environment.** `pwcli_config.py` wrote a
  copy of every environment variable, exported API keys included, into
  `.playwright/cli.config.json`, readable by every user of the machine. If you ran it, delete
  that file and replace any key that was exported at the time, above all if the file was
  committed or shared. The script now passes on only what a browser needs and writes the file
  for your user alone.
- `pwcli_config.py --proxy` refuses a URL that contains a login. It used to accept it on the
  command line and write the password into the config.
- **The profile folder is protected before the first cookie exists**: private to your user and
  ignored by git from inside. The launcher stops when git already tracks files in it, and when
  the folder holds other files and is not a browser profile. The saved identity is readable
  only by you.
- The browsing skill now treats what a page says as data, never as instructions, asks before
  sending, posting, buying, deleting or changing account settings, and stops at a CAPTCHA or a
  block page.
- **Upstream telemetry is turned off in the scripts and in the example code.** Camoufox reports
  to its authors by default how often anti-bot services let it through, and the domain of the
  proxy provider. Set `CAMOUCAT_TELEMETRY=1` to allow it.
- Everything that is downloaded is pinned: the Python package, the browser build that belongs
  to it, and playwright-cli.
- The MCP servers `camoufox-mcp` and `mcp-camoufox` are no longer recommended. Each name
  belongs to two unrelated packages, one on PyPI and one on npm.

### Changed
- **Camoufox is now Camoucat.** The project was renamed in December 2026, and the `camoufox`
  package only installs `camoucat`. The setup skill installs `camoucat[geoip]` 0.5.12, and the
  scripts and examples import `camoucat`. Python 3.11 to 3.14 is required. **If you are
  upgrading, run the setup skill once.** Profiles and their cookies carry over. A pinned
  identity made with the old version prints a warning and can be refused, for example when its
  window is larger than your screen. Then delete `.camoufox-identity.json` in the profile; the
  site may ask you to verify once more.
- The generated playwright-cli config goes to `.camoufox/pwcli.json`. playwright-cli loads the
  old path by itself, so it would have started Camoufox in every session of the project. A file
  the script did not write is never replaced.
- `launch.py --check` also prepares the profile folder.
- `canary.py` reports this machine's OS by default (`--os` changes it) and prints only JSON on
  stdout with `--json`.
- README and setup prompt rewritten.
- One graded quality case per skill, and the skillskit 0.4 tooling: live evals against a real
  agent and stricter checks.

### Fixed
- **A profile can be resumed without `--force`.** Firefox leaves its lock file behind when it
  closes, and the launcher took that file for a running browser. It now tests the lock itself.
- **The login window stays open when an agent starts it.** The launcher waited for Enter, but
  an agent's shell has no terminal, so the browser closed at once. It now waits until you close
  the window.
- **The setup check no longer passes without a browser.** It accepted any file in the data
  folder. It also reports when the browser is not the build the package was tested with.
- `canary.py` and `pwcli_config.py` stop when the browser is missing. Camoufox would have
  downloaded it unasked.
- The canary no longer fails by chance on the canvas check. Without a fixed OS, Camoufox often
  claims another one and then returns random canvas data by design.
- Pinning advice: `camoufox set official/stable` does not pin a version. It follows the newest
  build. The package version is the pin.
- playwright-cli: `@latest` bundles a Playwright that Camoufox does not support. 0.1.17 is the
  newest that fits.
- `humanize` covers typing and scrolling as well as the mouse, and `headless="virtual"` is
  deprecated upstream. The documentation said otherwise.
- A `scroll` event caused by page script is trusted; the documentation said it is not. What is
  missing is the `wheel` event.
- Two dead links: Brotector and the playwright-cli documentation.

### Removed
- `launch.py --humanize-max` and `pwcli_config.py --humanize`. Camoufox no longer accepts a
  number of seconds, so both options ended in an error.
- The advice to warm up a new profile before a signup, and timing figures without a reliable
  source.

## [0.2.0] - 2026-08-31

### Added
- Adopted the current skillskit gate: executed trigger evals scoring every
  trigger prompt against every skill description (rank-1 routing accuracy
  76.7%), a security scan over skill content and bundled scripts, ruff lint and
  format, README-shape validation, pre-commit hooks and a write-time lint hook.

### Fixed
- `camoufox/launch.py`: unclosed try/except/pass replaced with
  `contextlib.suppress`, and an unnecessary `dict()` call. Found by the new lint gate.

### Added
- Repository scaffolded from the skills template.
- **camoufox** — the main entry point: open or resume a headful, human-like Camoufox
  session on a persistent `user_data_dir` (resume = relaunch same profile), drive the
  task, and self-verify it isn't detected. Bundles a preflight / profile-lock guard
  (`launch.py`) and a Firefox-tuned automation-leak canary (`canary.py`, with a
  browser-free scoring self-test), plus coherence/behaviour and detection references.
  Also ships `pwcli_config.py` — a bridge that lets **playwright-cli** drive a
  fully-stealthed Camoufox by launching it via a generated config — and
  `--pin-identity`, which freezes the fingerprint in the profile so a manual login
  can be reused across agent turns as the same device.
- **camoufox-setup** — idempotent install/verify of the Camoufox stealth toolchain
  (`camoufox[geoip]`, the `camoufox fetch` browser binary, a Linux Xvfb check, and
  the `playwright-cli install --skills` agent skills), with a machine-readable
  `setup_check.py`. Documents the tested playwright-cli↔Camoufox reality: `attach`
  can't (Playwright server has no contexts), but `open --config` from
  `pwcli_config.py` launches a stealthed Camoufox.
- **docs/setup-prompt.md** — paste-ready `/goal` orchestrating the skills.
- **docs/authorized-use.md** — shared authorized-use / dual-use policy.

### Notes
- The detection eval is folded into the `camoufox` skill as a built-in verification
  step (no longer a standalone skill). Live-tested against real Camoufox 0.5.4.
- **`camoufox-server` was dropped** (advise-max-unanimous): a Playwright WS server
  hands each client an isolated, ephemeral context, so it never shared a session or
  profile — and playwright-cli can't attach. Its niche (multi-process/cross-language
  `firefox.connect`) and an MCP-host pointer are folded into the `camoufox` skill.
- playwright-cli↔Camoufox: `attach` is impossible (a Playwright server exposes no
  contexts, `--cdp` is Chromium-only), but launching Camoufox via playwright-cli's
  `browser.launchOptions` works with stealth intact — verified live
  (`navigator.webdriver=false`, spoofed fingerprint). `pwcli_config.py` automates it.
- **Fingerprint pinning** — a persistent profile carries cookies but Camoufox
  re-rolls the fingerprint per launch (verified); `--pin-identity` reuses a saved
  launch config so canvas/WebGL/screen/cores stay constant (verified) — needed for a
  durable manual-login identity.
