# Detection & fingerprint test tools

Links checked in December 2026. The local canary is the gate; the sites below are
optional evidence for human review.

**Contents:** [Local canary signals](#local-canary-signals) ·
[Self-serve endpoints](#self-serve-endpoints) ·
[Commercial walls](#commercial-walls-not-self-serve) ·
[Behavioral note](#behavioral-note) · [Authorized use](#authorized-use)

## Local canary signals

`canary.py` asserts these against the browser itself (no third party needed).
Tuned for Firefox/Camoufox.

**Required (a failure is a real tell):**

- `navigator.webdriver === false` — and inside iframes too.
- No automation globals: `cdc_*` (ChromeDriver), `__selenium`, `__webdriver`,
  `_phantom`, `callPhantom`, `domAutomation`.
- User-agent contains no `Headless`.
- Canvas hash **identical across two draws** — a per-call noise injector differs
  (and over-uniform/blank is the opposite "too clean" tell).
- Wheel input is `isTrusted` — driver input is trusted; an event dispatched from page
  script is not.

**Advisory (softer signals):**

- WebGL `UNMASKED_RENDERER` is a real GPU, not `SwiftShader`/`llvmpipe`/software.
- `navigator.languages` non-empty; consistent with `Accept-Language`.
- `hardwareConcurrency > 0` and plausible.
- UA OS token coherent with `navigator.platform`/`oscpu` (Chrome-UA-on-Linux is a
  seam — but with Camoufox keep the identity Firefox end to end).

## Reading failures → fixes

| Canary failure | Likely cause | Fix |
| --- | --- | --- |
| `navigator.webdriver` true / automation globals | not launched through Camoufox | launch via the `camoufox` skill (Camoufox patches `webdriver` to false) |
| canvas hash unstable | the browser claims another OS or GPU than this machine's, so Camoufox returns random canvas data; or an extra JS anti-fingerprint patch | set `os` to this machine's OS and name no GPU; remove stacked patches |
| software WebGL | no working GPU driver, as on most servers, or a virtual display | expected there; on a desktop check the graphics driver |
| UA has "Headless" | not this browser, or an old build | re-run the camoufox-setup check |
| UA/platform incoherent | `os` is not this machine's, or a value was set by hand | set `os` to the real host; remove the manual value |
| wheel input not trusted | the event came from page script | drive scroll with `page.mouse.wheel(...)` |

Local canaries are necessary, not sufficient: passing them means no obvious static
tell, but live commercial walls (Cloudflare, DataDome, Akamai, Kasada, HUMAN) also
score network fingerprints (JA3/JA4, HTTP/2) and behaviour over a whole session,
which one page load can't exercise. Re-run the check after any Camoufox/Firefox
update.

## Self-serve endpoints

Optional pages you can navigate to. "Machine-readable" ones expose a parseable
result; the rest are visual only (screenshot for human review).

| Tool | URL | Reads as |
| --- | --- | --- |
| Sannysoft / Intoli | `https://bot.sannysoft.com` | visual green/red table |
| CreepJS | `https://abrahamjuliot.github.io/creepjs` | visual trust % + lie list — **official GitHub Pages ONLY; its author warns that other domains are honeypots** |
| BrowserScan bot detection | `https://www.browserscan.net/bot-detection` | visual verdict (Webdriver/UA/CDP/Navigator) |
| Brotector | `https://ttlns.github.io/brotector/` | **machine-readable** ("copy as JSON" of detections); archived in 2024 |
| Rebrowser bot-detector | `https://bot-detector.rebrowser.net/` | **machine-readable** (`#detections-json`; needs trigger calls) |
| bot.incolumitas | `https://bot.incolumitas.com/` | **machine-readable** `behavioralClassificationScore` 0→1 (needs interaction/time) |
| Fingerprint playground | `https://demo.fingerprint.com/playground` | bot signal JSON in the DOM |
| BotD (local lib) | `github.com/fingerprintjs/botd` | **machine-readable** JSON, runs fully client-side |
| deviceandbrowserinfo | `https://deviceandbrowserinfo.com/are_you_a_bot` | fingerprint bot verdict + API |
| BrowserLeaks | `https://browserleaks.com` (`/canvas`,`/webgl`,`/tls`,`/webrtc`) | raw values (incl. your JA3/JA4) — eyeball, not a verdict |

For an automated external check, prefer the machine-readable ones (Brotector,
rebrowser, incolumitas, BotD). Always pin CreepJS to the official URL.

## Commercial walls (not self-serve)

No neutral pass/fail page — the only signal is whether you reach content vs a
challenge/block. Test against a site that *uses* the vendor, not the vendor's
homepage, and only where you are authorized:

- **Cloudflare** Bot Management + Turnstile (JA3/JA4, HTTP/2, CDP; Precursor adds
  session-long scoring) — challenge page / `cf_clearance`, `__cf_bm`, 403.
- **DataDome** (TLS-first per-request ML) — challenge / `datadome` cookie / 403.
- **Akamai** Bot Manager — `_abck`/`bm_sz` cookies, sensor challenge.
- **Kasada** — `x-kpsdk-*` headers, 429.
- **HUMAN / PerimeterX** — `px`/`_px` cookies, block/CAPTCHA.

## Behavioral note

Static passes don't cover behavior over a whole visit. `humanize=True` times mouse,
keyboard and scroll input itself; randomness added on top is a pattern of its own.

## Authorized use

These checks are for browsers you operate, against your own or authorized
properties. Honor Terms of Service and `robots.txt`; do not use the toolchain for
fraud, credential abuse, mass account creation, or denial-of-service. You are
responsible for how you use it.
