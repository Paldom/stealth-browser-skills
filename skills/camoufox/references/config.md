# Configuring Camoufox

How the settings fit together. Option names and defaults were checked against `camoucat`
0.5.12 and its [option reference](https://github.com/CamouBrowser/camoucore/blob/main/python/camoucat/docs/README.md#launch-options)
in December 2026.

**Contents:** [Coherence is the master signal](#coherence-is-the-master-signal) ·
[Camoufox knobs that matter](#camoufox-knobs-that-matter) ·
[Human-like interaction](#human-like-interaction) ·
[Profiles & identity hygiene](#profiles--identity-hygiene) ·
[Authorized use](#authorized-use)

## Coherence is the master signal

Modern anti-bot systems score the *joint consistency* of many signals across three
layers — network (TLS JA3→JA4, HTTP/2 SETTINGS, negotiated before any JS runs),
browser runtime (canvas/WebGL/fonts/navigator), and session state — rather than
hunting one "tell." A **mismatched combination** is a stronger signal than any
single spoofed value left at its default. Canonical seams to avoid:

- A US IP with a non-US `timezone`/`locale`.
- A Chrome user-agent over a non-Chrome TLS stack (not your concern with Camoufox,
  which ships a real Firefox stack — keep it Firefox end to end; don't spoof a
  Chrome UA onto it).
- A claimed OS or GPU that is not this machine's. Canvas pixels come from the real one, so
  Camoufox then returns random canvas data by design, and warns that it does.

The takeaway: build **one coherent persona** and hold it stable for the whole
session. Prefer seeded/deterministic settings (stable within a profile) over
per-call randomization — naive randomness is itself a signature.

## Camoufox knobs that matter

| Goal | Setting | Why |
| --- | --- | --- |
| Match geography to proxy | `geoip=True` (needs `[geoip]` extra) | Derives lat/long/timezone/country/locale and the WebRTC IP from the egress IP so they agree. On by itself behind a proxy when the extra is installed. |
| Explicit locale fallback | `locale="en-US"` | Use when the IP is not in the geoip database. |
| The real OS | `os=` this machine's: `"windows"`, `"macos"` or `"linux"` | Left out, the OS is drawn at random, and any other OS turns on random canvas data. |
| A window | `headless=False` (default) | Needed for a login by hand. On a Linux server without a display use `headless=True`; `"virtual"` (Xvfb) still works, but upstream has deprecated it. |
| Consistent fingerprint | let Camoufox generate it | The identity is drawn as a whole; a single value set by hand contradicts the rest. |
| Sticky egress | one proxy for the whole session | Mid-session IP change on a logged-in profile is itself an anomaly. |

Avoid `main_world_eval` unless required — code run in the main world is detectable
by the page (prefix `mw:` opts in deliberately). Do not over-strip (blank canvas,
empty plugins) — "too clean" reads as headless too.

## Human-like interaction

`humanize=True` covers the mouse, the keyboard and scrolling, as long as you use
Playwright's own input calls. The launcher plans the timing, so do not add delays or
random jitter of your own.

- **Scroll with real wheel input**: `page.mouse.wheel(0, dy)`. JS `scrollTo`/`scrollBy`
  move the page without any `wheel` event. (The `scroll` event itself is trusted either
  way: the browser fires it.)
- Type with `page.keyboard` or `locator.press_sequentially` rather than setting values
  from script.
- Work at the pace of the page: wait for what you need to appear, and keep request volume
  within what the site allows.

Some services score the whole visit rather than one request, for example Cloudflare's
[Precursor](https://developers.cloudflare.com/cloudflare-challenges/precursor/). No local
check can tell you how such a score comes out.

## Profiles & identity hygiene

- One `user_data_dir` per identity/account. Reusing one aged profile across
  accounts links them.
- The profile stores real cookies/sessions unencrypted — protect it like a
  credential. `launch.py --check` makes the folder private to your user and lets it ignore
  itself in git; never copy it to a shared `/tmp`.

## Authorized use

Real browser + human-like input is capability-neutral technology. Use it only on
properties you own or are authorized to test, and for lawful, privacy-respecting
browsing. Honor Terms of Service and `robots.txt`; do not defeat access controls
you have no right to bypass or use it for fraud, credential abuse, mass account
creation, or denial-of-service. You are responsible for how you use it.
