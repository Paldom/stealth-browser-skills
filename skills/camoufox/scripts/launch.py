#!/usr/bin/env python3
"""Start or resume a headful Camoufox session on a persistent profile.

Camoufox was renamed Camoucat in December 2026, so the Python package imported here is
`camoucat`; the camoufox-setup skill installs it.

The persistent profile (user_data_dir) is what makes a session RESUMABLE: point
every run at the SAME directory and cookies/logins/localStorage survive restarts.
"Resume" is not a separate mode — it is just launching again with the same profile.

A persistent profile carries COOKIES, but by default Camoufox draws a new device
identity (screen, fonts, voices, GPU) every launch, so a site you logged in to by hand
may see a new device and ask you to verify again. `--pin-identity` stores the identity
in the profile and reuses it, so the device stays the same across launches.

Before the browser starts, the profile folder is made private to your user and gets its
own .gitignore, so a session cannot be committed by accident.

Modes:
  --check          preflight (prereqs, profile free, not in git), then prepare the profile
                   folder; exit 0/1, no launch. Run it before your own code opens a profile
  --smoke          launch headless, load about:blank, confirm a page, close (CI check)
  --pin-identity   stable identity (stored in <profile>/.camoufox-identity.json);
                   pairs with --profile for a durable "same device + same cookies"
                   identity. Generate it behind the same proxy/region you'll reuse it
                   with (geo is frozen into the identity).
  --self-test      lock, git and file guards only, no browser
  (default)        launch and hold the browser open: until Enter/Ctrl-C in a terminal, or
                   until the last window is closed when an agent started it

Firefox profiles are SINGLE-WRITER: opening a profile already in use by another
process corrupts it. This script refuses a profile another process holds unless --force.

Camoufox reports anti-bot outcomes and the proxy provider's domain to its authors by
default. This script turns that off; set CAMOUCAT_TELEMETRY=1 to allow it.

Exit codes: 0 ok, 1 preflight/launch failure, 2 usage.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from importlib import metadata

# The file Firefox itself locks: .parentlock on Linux and macOS, parent.lock on Windows.
LOCK_FILES = (".parentlock", "parent.lock")
IDENTITY_FILE = ".camoufox-identity.json"  # pinned identity, stored inside the profile
# Any of these means "a browser profile lives here", so the folder is ours to manage.
PROFILE_MARKERS = (*LOCK_FILES, "prefs.js", IDENTITY_FILE)


def profile_locked(profile: str) -> bool:
    """Whether a running browser holds the profile.

    The lock file existing means nothing: Firefox leaves it behind when it closes
    (nsProfileLock.cpp, "Don't remove it"). What counts is the lock on it.
    """
    for name in LOCK_FILES:
        path = os.path.join(profile, name)
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "r+b") as fh:
                if os.name == "nt":
                    continue  # Firefox opens it without sharing, so opening it was the test
                import fcntl

                fcntl.lockf(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)  # released on close
        except OSError:
            return True
    return False


def profile_problem(profile: str) -> str | None:
    """Why this folder must not be used as a profile, or None."""
    if os.path.lexists(profile) and not os.path.isdir(profile):
        return f"{profile!r} is not a folder"
    if os.path.isdir(profile):
        try:
            entries = set(os.listdir(profile)) - {".gitignore", ".DS_Store"}
        except OSError as exc:
            return f"cannot read {profile!r} ({exc.strerror})"
        if entries and not entries.intersection(PROFILE_MARKERS):
            return (
                f"{profile!r} already holds other files and is not a browser profile; "
                "name a new or empty folder"
            )
        tracked = git_tracked(profile)
        if tracked:
            return (
                f"{tracked} file(s) of {profile!r} are tracked by git. They can hold live "
                "logins: take them out with `git rm -r --cached`, and sign out of those "
                "sites if the commit was ever pushed"
            )
    return None


def git_tracked(profile: str) -> int:
    try:
        r = subprocess.run(
            ["git", "-C", profile, "ls-files", "-z", "."],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return 0  # no git, so nothing to leak into
    return len([f for f in r.stdout.split("\0") if f]) if r.returncode == 0 else 0


def protect_profile(profile: str) -> None:
    """Create the folder, private to this user and ignored by git, before any cookie exists.

    The folder ignores itself, so the project's own .gitignore stays untouched.
    """
    os.makedirs(profile, mode=0o700, exist_ok=True)
    os.chmod(profile, 0o700)
    ignore = os.path.join(profile, ".gitignore")
    if not os.path.lexists(ignore):
        with open(ignore, "w", encoding="utf-8") as fh:
            fh.write("# Browser profile: live logins. Never commit.\n*\n")


def write_private(path: str, text: str) -> None:
    """Write a file only this user can read, replacing the old one in one step."""
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path))  # mkstemp creates it with mode 0600
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


def _extract_config(env: dict) -> dict:
    """Reassemble the identity (CAMOU_CONFIG, possibly chunked _1/_2/…)."""
    keys = sorted(
        (k for k in env if re.match(r"^CAMOU_CONFIG(_\d+)?$", k)),
        key=lambda k: int(k.rsplit("_", 1)[-1]) if k.rsplit("_", 1)[-1].isdigit() else -1,
    )
    return json.loads("".join(env[k] for k in keys)) if keys else {}


def _camoucat_version() -> str:
    try:
        return metadata.version("camoucat")
    except metadata.PackageNotFoundError:
        return "?"


def load_or_create_identity(profile: str, kw: dict) -> tuple[dict, str | None]:
    """Return (pinned_config, os) for a stable identity, stored in the profile.

    First call draws an identity via launch_options(**kw), extracts its `config` (the
    CAMOU_CONFIG payload) and saves it with the package version; later calls reuse it so
    the device stays identical. On a version change the saved config can be
    version-skewed — we warn rather than silently mix an old identity with a newer
    browser.
    """
    ident = os.path.join(profile, IDENTITY_FILE)
    if os.path.isfile(ident):
        with open(ident, encoding="utf-8") as f:
            data = json.load(f)
        # Written as camoufox_version before the package was renamed.
        saved_ver = data.get("camoucat_version") or data.get("camoufox_version")
        cur = _camoucat_version()
        if saved_ver and cur != "?" and saved_ver != cur:
            print(
                f"PREFLIGHT: identity pinned on version {saved_ver} but {cur} is installed — "
                f"it may not match the browser any more; draw a new one (delete {ident}) if "
                "the site objects.",
                file=sys.stderr,
            )
        return data.get("config") or {}, data.get("os")
    from camoucat import launch_options

    config = _extract_config(launch_options(**kw).get("env", {}))
    write_private(
        ident,
        json.dumps(
            {"config": config, "os": kw.get("os"), "camoucat_version": _camoucat_version()},
            default=str,
        ),
    )
    return config, kw.get("os")


def browser_fetched() -> bool:
    """Whether a launch would find a browser. Without one the package downloads it unasked.

    `camoucat path` cannot tell: it prints a data folder that exists without a browser.
    """
    if os.path.isfile(os.environ.get("CAMOUCAT_EXECUTABLE_PATH", "")):
        return True  # a build of your own, named the way upstream documents
    try:
        r = subprocess.run(
            [sys.executable, "-m", "camoucat", "active"], capture_output=True, text=True, timeout=60
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0 and bool(r.stdout.strip()) and "(not fetched)" not in r.stdout


def preflight(profile: str, force: bool) -> list[str]:
    problems: list[str] = []
    problem = profile_problem(profile)
    if problem:
        problems.append(problem)
    elif not force and profile_locked(profile):
        problems.append(
            f"profile {profile!r} is in use by a running browser; close that window first "
            "(two writers corrupt a profile)"
        )
    try:
        import camoucat  # noqa: F401
    except Exception as exc:
        problems.append(f"camoucat not importable ({exc}) — run camoufox-setup")
        return problems  # the browser cannot be checked without the package
    if not browser_fetched():
        problems.append("browser not downloaded — run camoufox-setup")
    return problems


def wait_until_done(context) -> None:
    """Block until the user presses Enter, or closes the last window if there is no terminal.

    An agent's shell has no terminal: stdin is at EOF, so waiting for Enter alone would
    close the browser before anyone could log in.
    """
    if sys.stdin is not None and sys.stdin.isatty():
        print("Browser open. Press Enter (or Ctrl-C) to close.", file=sys.stderr)
        with contextlib.suppress(EOFError, KeyboardInterrupt):
            input()
        return
    print("Browser open. Close its window when done.", file=sys.stderr, flush=True)
    with contextlib.suppress(Exception, KeyboardInterrupt):
        while context.pages:
            context.pages[0].wait_for_event("close", timeout=0)


def _drive(context, args, smoke: bool, profile: str) -> int:
    """Shared post-launch flow."""
    page = context.pages[0] if context.pages else context.new_page()
    target = "about:blank" if smoke else args.url
    if target:
        page.goto(target)
    print(f"STATUS profile: {profile}")
    print(f"STATUS pages: {len(context.pages)}")
    print("RESULT: ok", flush=True)  # an agent reads this while the window stays open
    if not smoke:
        wait_until_done(context)
    return 0


def self_test() -> int:
    class Page:
        def __init__(self, pages):
            self.pages = pages

        def wait_for_event(self, name, timeout):
            assert (name, timeout) == ("close", 0)
            self.pages.remove(self)

    class Context:
        def __init__(self):
            self.pages = []
            self.pages += [Page(self.pages), Page(self.pages)]

    with tempfile.TemporaryDirectory(prefix="camoufox prófile ") as tmp:
        profile = os.path.join(tmp, "acc ount")
        assert profile_problem(profile) is None  # not there yet
        protect_profile(profile)
        protect_profile(profile)
        assert profile_problem(profile) is None  # only our own .gitignore inside
        if os.name != "nt":
            assert os.stat(profile).st_mode & 0o777 == 0o700

        # A lock file left behind by a clean close is not a lock ...
        lock = os.path.join(profile, LOCK_FILES[os.name == "nt"])
        open(lock, "w").close()
        assert not profile_locked(profile)
        # ... but one another process holds is.
        if os.name != "nt":
            holder = subprocess.Popen(
                [
                    sys.executable,
                    "-c",
                    "import fcntl,sys; f=open(sys.argv[1],'r+b'); fcntl.lockf(f, fcntl.LOCK_EX);"
                    "print('held', flush=True); sys.stdin.read()",
                    lock,
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                text=True,
            )
            assert holder.stdout.readline().strip() == "held"
            assert profile_locked(profile)
            holder.communicate("")
            assert not profile_locked(profile)

        # A folder with someone's files in it is never adopted as a profile.
        other = os.path.join(tmp, "project")
        os.makedirs(other)
        open(os.path.join(other, "main.py"), "w").close()
        assert "not a browser profile" in (profile_problem(other) or "")
        assert "not a folder" in (profile_problem(os.path.join(other, "main.py")) or "")

        if shutil.which("git"):
            subprocess.run(["git", "init", "-q", tmp], check=True, capture_output=True)
            status = subprocess.run(
                ["git", "-C", tmp, "status", "--porcelain", "-uall"],
                capture_output=True,
                text=True,
                check=True,
            ).stdout
            assert "main.py" in status and "acc ount" not in status, status
            subprocess.run(["git", "-C", tmp, "add", "-f", lock], check=True, capture_output=True)
            assert "tracked by git" in (profile_problem(profile) or "")

        target = os.path.join(profile, IDENTITY_FILE)
        write_private(target, "{}")
        write_private(target, '{"config": {"a": 1}, "os": "macos", "camoufox_version": "0.5.4"}')
        if os.name != "nt":
            assert os.stat(target).st_mode & 0o777 == 0o600
        assert load_or_create_identity(profile, {}) == ({"a": 1}, "macos")

    assert _extract_config({"CAMOU_CONFIG_2": "1}", "CAMOU_CONFIG_1": '{"a":', "X": "y"}) == {
        "a": 1
    }
    ctx = Context()
    stdin = sys.stdin
    with open(os.devnull) as sys.stdin:  # what an agent's shell looks like
        wait_until_done(ctx)
    sys.stdin = stdin
    assert ctx.pages == []  # it waited for every window
    print("self-test: ok")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument(
        "--profile",
        default=None,
        help="persistent user_data_dir (default: ./.camoufox-profile; a throwaway temp dir under --smoke)",
    )
    ap.add_argument("--url", help="navigate here after launch")
    ap.add_argument(
        "--headless",
        choices=["false", "true", "virtual"],
        default="false",
        help="false=headful (default), true=headless, virtual=Xvfb on Linux (deprecated upstream)",
    )
    ap.add_argument(
        "--os",
        dest="os_name",
        choices=["windows", "macos", "linux"],
        help="OS the browser reports; use this machine's own",
    )
    ap.add_argument(
        "--geoip",
        action="store_true",
        help="align timezone/locale to the egress IP (needs the [geoip] extra)",
    )
    ap.add_argument(
        "--pin-identity",
        action="store_true",
        help="keep the same identity in the profile for a durable login",
    )
    ap.add_argument("--no-humanize", action="store_true", help="send raw Playwright input")
    ap.add_argument("--force", action="store_true", help="open even if the profile looks locked")
    ap.add_argument(
        "--check", action="store_true", help="preflight and prepare the folder, no launch"
    )
    ap.add_argument("--smoke", action="store_true", help="headless open of about:blank, then close")
    ap.add_argument("--self-test", action="store_true", help="test the guards, no browser")
    args = ap.parse_args()
    if args.self_test:
        return self_test()

    # Off unless the user asked for it: nobody who runs this script has agreed to it.
    os.environ.setdefault("CAMOUCAT_TELEMETRY", "0")

    # --smoke uses a throwaway temp profile (unless one is named) so it never touches
    # a real session, and it does NOT bypass the single-writer lock check.
    smoke_tmp = None
    if args.smoke and not args.profile:
        smoke_tmp = tempfile.mkdtemp(prefix="camoufox-smoke-")
        profile = smoke_tmp
    else:
        profile = os.path.abspath(args.profile or "./.camoufox-profile")
    try:
        return launch(args, profile)
    finally:
        if smoke_tmp:
            shutil.rmtree(smoke_tmp, ignore_errors=True)


def launch(args, profile: str) -> int:
    problems = preflight(profile, args.force)
    for p in problems:
        print(f"PREFLIGHT: {p}", file=sys.stderr)
    if problems:
        print("RESULT: fail")
        return 1
    try:
        # Also under --check: code that opens this profile itself relies on it.
        protect_profile(profile)
    except OSError as exc:
        print(f"PREFLIGHT: cannot prepare {profile!r} ({exc.strerror})", file=sys.stderr)
        print("RESULT: fail")
        return 1
    if args.check:
        print(f"STATUS profile: {profile} (private, ignored by git)")
        print(f"STATUS identity: {'pinned' if args.pin_identity else 'fresh per launch'}")
        print("RESULT: ok")
        return 0

    headless = {"false": False, "true": True, "virtual": "virtual"}[args.headless]
    if args.smoke:
        headless = True

    kwargs = {
        "persistent_context": True,
        "user_data_dir": profile,
        "headless": headless,
        "humanize": not args.no_humanize,
    }
    try:
        if args.pin_identity:
            # Reuse a saved `config` through the wrapper: same identity, humanize still works
            # (geo is frozen in the config — generate behind your reuse proxy).
            lo_kw: dict = {"headless": headless if isinstance(headless, bool) else False}
            if args.os_name:
                lo_kw["os"] = args.os_name
            if args.geoip:
                lo_kw["geoip"] = True
            config, os_used = load_or_create_identity(profile, lo_kw)
            print(f"STATUS identity: pinned ({os.path.join(profile, IDENTITY_FILE)})")
            if config:
                kwargs["config"] = config
                kwargs["i_know_what_im_doing"] = True  # intentional: reusing a saved identity
                if os_used:
                    kwargs["os"] = os_used
            else:
                print(
                    "PREFLIGHT: could not extract an identity to pin — using a fresh one",
                    file=sys.stderr,
                )
        else:
            if args.os_name:
                kwargs["os"] = args.os_name
            if args.geoip:
                kwargs["geoip"] = True

        from camoucat.sync_api import Camoucat

        with Camoucat(**kwargs) as context:
            return _drive(context, args, args.smoke, profile)
    except Exception as exc:
        print(f"LAUNCH-ERROR: {exc}", file=sys.stderr)
        print("RESULT: fail")
        return 1


if __name__ == "__main__":
    sys.exit(main())
