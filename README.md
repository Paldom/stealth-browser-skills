<p align="center">
  <img src="assets/icon.svg" alt="stealth-browser-skills icon" width="128"/>
</p>

# Stealth Browser Skills

**Log in by hand once, then let your coding agent keep working in that same browser session, with an open-source Firefox and no licence key.**

[Quick start](#quick-start) · [Skills](#skills) · [How it works](#how-it-works) · [Limits](#limits) · [Setup prompt](docs/setup-prompt.md)

[![CI](https://github.com/Paldom/stealth-browser-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/Paldom/stealth-browser-skills/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![skills.sh](https://skills.sh/b/Paldom/stealth-browser-skills)](https://skills.sh/Paldom/stealth-browser-skills)

🔑 **you log in once** → 🗂️ **the profile keeps the session** → 🤖 **your agent works in it** → 🛑 **it asks before it sends, buys or deletes**

Two [Agent Skills](https://agentskills.io) for people whose agent has to work in a real browser: read a dashboard behind a login, fill in a form on a portal, or test the bot protection of their own site. They install and drive [Camoufox](https://github.com/daijro/camoucat), a patched Firefox with the Playwright API, on a profile that stays on your machine. Camoufox was renamed **Camoucat** in December 2026; the skills install the new package and keep the name people know.

## What you get

- 🔑 **Logins that carry over.** Every run opens the same profile, so a site that remembers you still does.
- 🧷 **The same device each time.** On request, the browser's identity is saved with the login, so a site does not meet a new computer on every run.
- 🔒 **Sessions kept out of git.** The profile folder is private to your user and ignored by git before the first cookie is written.
- 🩺 **A check before the work.** A local test tells you whether this browser shows obvious signs of automation, and what to change if it does.
- 📌 **An install that stays put.** The package version is pinned, and it brings the one browser build it was tested with.
- 🛑 **You keep the last word.** The agent treats what a page says as content, not as orders, and asks before it sends, posts, buys or deletes.

## Quick start

You need Python 3.11 to 3.14 and Node.js for `npx`. The browser is a large download.

```bash
npx skills add Paldom/stealth-browser-skills
```

Then ask in plain words, or call a skill by name:

```text
set up camoufox on this machine
open camoufox at https://portal.example.com/login so I can log in
resume my camoufox profile and read me the open invoices
am I detected as a bot?
```

At the second line a browser window opens for you. Log in, tick "remember me", and close the window.

| Other ways to install | Command |
| --- | --- |
| Specific agents | `npx skills add Paldom/stealth-browser-skills -a claude-code -a codex` |
| GitHub CLI 2.90 or newer | `gh skill install Paldom/stealth-browser-skills` |
| Claude Code plugin | `/plugin marketplace add Paldom/stealth-browser-skills`, then `/plugin install stealth-browser-skills@stealth-browser-skills` |

## Skills

| Skill | Use it when | What you get | Try |
| --- | --- | --- | --- |
| [`camoufox-setup`](skills/camoufox-setup/) | Camoufox is not installed yet, or stopped working. Once per machine | The package and the browser checked one by one, only what is missing installed, and a plain answer on what failed | `set up camoufox` |
| [`camoufox`](skills/camoufox/) | You want something done on a site, or your login reused | A visible browser on your own profile, for you to log in to and the agent to work in, with a local check of the browser | `open camoufox and go to example.com` |

## How it works

1. **[Required]** Set up once per machine. The skill looks first, then installs only what is missing.
2. **[Required]** Pick a profile folder, one per account. The skill prepares it and stops if a running browser is using it or if git already tracks it.
3. **[Optional]** Log in by hand in the window that opens. You type your password into the site, not into the chat.
4. **[Required]** Ask for work. The agent opens the same folder and carries on in your session.
5. **[Afterward]** After an update, have the agent run the browser check again.

To do all of it in one go, paste [docs/setup-prompt.md](docs/setup-prompt.md) into your agent. It has a check after every step and never commits.

## Limits

- **Use it only where you are allowed to**: your own accounts and sites, or ones you are authorized to test, within their terms. It is not for fraud, mass account creation or getting around a ban. The full policy is in [docs/authorized-use.md](docs/authorized-use.md).
- **It does not solve CAPTCHAs, and it stops at a block page.** The local check shows that the browser has no obvious signs of automation, not that a site will let you in.
- **A login lasts as long as the site lets it.** Without a "remember me" option it often ends when the browser closes.
- **The profile folder is your login.** Its cookies are not encrypted. Whoever has the folder has the session.
- **The browser reports to its authors by default**: how often anti-bot services let it through, and the domain of your proxy provider. The scripts here turn that off. [What is sent](skills/camoufox-setup/references/toolchain.md#telemetry).
- **Camoufox moves fast.** Most of its builds are labelled beta. The pin keeps you on one version until you change it.
- **What is tested:** this version was checked against the source of `camoucat` 0.5.12, and the scripts were run with a stand-in for the browser. A run in the real browser on that version is still open. See the [changelog](CHANGELOG.md).

Need a Chromium browser, or saved jobs that repeat without a model? [playwright-stealth](https://github.com/Paldom/playwright-stealth) does that, with a closed-source browser that needs a licence key.

## Repository structure

The skills are in [`skills/`](skills/), each with its instructions, scripts, references and test cases. [AGENTS.md](AGENTS.md) has the rules for working on them, `make check` runs the full gate, and [docs/](docs/) explains how skills are written and measured.

## Contributing and support

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md). Questions go to [SUPPORT.md](SUPPORT.md), bugs and ideas to the [issue templates](../../issues/new/choose), and security problems privately, as [SECURITY.md](SECURITY.md) describes.

## License

[MIT](LICENSE) © 2026 Paldom

<!-- attribution:start -->
---

[![Built with skillskit](https://img.shields.io/badge/built%20with-skillskit-F5A623)](https://github.com/Paldom/skillskit)

Scaffolded with [skillskit](https://github.com/Paldom/skillskit) — eval-first Agent
Skills tooling. This line is yours to delete; nothing checks for it.
<!-- attribution:end -->
