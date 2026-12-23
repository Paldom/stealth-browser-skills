#!/usr/bin/env python3
"""Check (and optionally install) the Camoufox browser toolchain.

Camoufox was renamed Camoucat in December 2026: the maintained PyPI package is `camoucat`,
and `camoufox` is now an empty package that installs it. This script installs `camoucat`.

Idempotent: probes what is present, and with --install adds only what is missing.
Prints machine-readable STATUS lines and a final RESULT so an agent can self-correct.

Components
  REQUIRED  Python 3.11-3.14, the pinned camoucat[geoip] package, and the browser build that
            package release is paired with (camoucat fetch)
  OPTIONAL  playwright-cli + its agent skills  (a separate command-line browser driver; not
            needed for Camoufox, see references/toolchain.md)
  OPTIONAL  Xvfb on Linux  (only needed if you launch with headless="virtual")

Exit codes: 0 = all REQUIRED present, 1 = a required component missing, 2 = usage error.
Optional components missing never fail the run; they are reported as WARN.

Usage:
  python3 setup_check.py                 # check only, no changes
  python3 setup_check.py --install       # install missing required + optional
  python3 setup_check.py --install --required-only   # skip playwright-cli/Xvfb
  python3 setup_check.py --self-test     # parsing logic only, nothing is run or installed
"""

from __future__ import annotations

import argparse
import platform
import re
import shutil
import subprocess
import sys
from importlib import metadata

PY = sys.executable

# Pinned on purpose. Each camoucat release pins its launcher and names the one browser build it
# was tested with, so this version fixes the whole toolchain. Read the upstream releases before
# raising it, then run the camoufox skill's canary.
PACKAGE = "camoucat[geoip]==0.5.12"
PYTHON_MIN, PYTHON_MAX = (3, 11), (3, 14)

# The newest playwright-cli that bundles Playwright 1.62. camoucat needs Playwright below 1.63.
PLAYWRIGHT_CLI = (0, 1, 17)
PLAYWRIGHT_CLI_SPEC = "@playwright/cli@" + ".".join(map(str, PLAYWRIGHT_CLI))


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    except (OSError, subprocess.SubprocessError) as exc:  # pragma: no cover - env dependent
        return subprocess.CompletedProcess(cmd, 127, "", str(exc))


def pkg_version(name: str) -> str | None:
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def last_line(text: str, default: str) -> str:
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    return lines[-1] if lines else default


def python_problem(version: tuple[int, int]) -> str | None:
    if PYTHON_MIN <= version <= PYTHON_MAX:
        return None
    return (
        f"camoucat needs Python 3.{PYTHON_MIN[1]} to 3.{PYTHON_MAX[1]}; this is "
        f"{version[0]}.{version[1]}. Run this script with another python3"
    )


def pip_failure(stderr: str) -> str:
    """The line of pip's error output that tells the user what to do."""
    if "externally-managed-environment" in stderr:
        return (
            "this Python belongs to Homebrew or the operating system, which refuses pip. Make a "
            "virtual environment (python3 -m venv .venv) and run every script of these skills "
            "with its python"
        )
    return last_line(stderr, "pip install failed")


def parse_active(returncode: int, stdout: str) -> tuple[bool, bool, str]:
    """(present, paired, label) from `camoucat active`.

    Not `camoucat path`: that prints the data directory, which also exists and holds files when
    no browser was ever downloaded.
    """
    label = " ".join((stdout or "").split())
    present = returncode == 0 and bool(label) and "(not fetched)" not in label
    return present, "(paired with this release)" in label, label


def browser_status() -> tuple[bool, bool, str]:
    r = run([PY, "-m", "camoucat", "active"])
    present, paired, label = parse_active(r.returncode, r.stdout)
    return present, paired, label or last_line(r.stderr, "no answer from: camoucat active")


def cli_version(text: str) -> tuple[int, ...] | None:
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", text or "")
    return tuple(map(int, m.groups())) if m else None


def emit(component: str, state: str, detail: str = "") -> None:
    print(f"STATUS {component}: {state}{(' ' + detail) if detail else ''}", flush=True)


def self_test() -> int:
    assert python_problem((3, 11)) is None and python_problem((3, 14)) is None
    assert python_problem((3, 10)) and python_problem((3, 15))

    # The three answers `camoucat active` 0.5.12 gives.
    paired = "official/159.0-beta.48 (1a2b3c4d) (paired with this release)\n"
    assert parse_active(0, paired)[:2] == (True, True)
    missing = "official/159.0-beta.48 (paired with this release) (not fetched)\n"
    assert parse_active(0, missing)[:2] == (False, True)
    assert parse_active(0, "official/stable (not fetched)\n")[:2] == (False, False)
    assert parse_active(0, "official/159.0-beta.52 (1a2b3c4d)\n")[:2] == (True, False)
    assert parse_active(1, "")[0] is False

    assert "venv" in pip_failure("error: externally-managed-environment\n\nhint: See PEP 668")
    assert pip_failure("\n") == "pip install failed"
    assert cli_version("0.1.17\n") == PLAYWRIGHT_CLI and cli_version("") is None
    assert (cli_version("Version 0.1.27") or ()) > PLAYWRIGHT_CLI
    assert re.search(r"==\d", PACKAGE), "the package must stay pinned"
    print("self-test: ok")
    return 0


def check_package(install: bool) -> str | None:
    """The installed camoucat version, or None after reporting why there is none."""
    ver = pkg_version("camoucat")
    if ver:
        emit("camoucat_pkg", "OK", ver)
        return ver
    old = pkg_version("camoufox")
    if not install:
        detail = f"run with --install, or: {PY} -m pip install '{PACKAGE}'"
        if old:
            detail = (
                f"found camoufox {old}, the package name before the project became Camoucat; "
                f"{detail}"
            )
        emit("camoucat_pkg", "MISSING", detail)
        return None
    emit("camoucat_pkg", "INSTALLING", PACKAGE)
    r = run([PY, "-m", "pip", "install", PACKAGE])
    ver = pkg_version("camoucat")
    if ver:
        emit("camoucat_pkg", "OK", ver)
    else:
        emit("camoucat_pkg", "FAIL", pip_failure(r.stderr))
    return ver


def check_browser(install: bool) -> bool:
    present, paired, label = browser_status()
    if not present and install:
        emit("camoucat_browser", "FETCHING", label)
        r = run([PY, "-m", "camoucat", "fetch"])
        present, paired, label = browser_status()
        if not present:
            emit("camoucat_browser", "FAIL", last_line(r.stderr or r.stdout, "fetch failed"))
            return False
    if not present:
        emit(
            "camoucat_browser",
            "MISSING",
            f"{label}; run with --install, or: {PY} -m camoucat fetch",
        )
        return False
    emit("camoucat_browser", "OK", label)
    if not paired:
        emit(
            "camoucat_pairing",
            "WARN",
            "a channel or build was chosen with `set`, so this is not the browser the package was "
            f"tested with; go back with: {PY} -m camoucat set --release, then fetch",
        )
    return True


def check_playwright_cli(install: bool) -> None:
    pinned = ".".join(map(str, PLAYWRIGHT_CLI))
    if not shutil.which("playwright-cli"):
        if not install:
            emit("playwright_cli", "MISSING", "optional; --install needs npm")
            return
        if not shutil.which("npm"):
            emit(
                "playwright_cli",
                "WARN",
                f"npm/Node not found; install Node.js, then: npm i -g {PLAYWRIGHT_CLI_SPEC} && "
                "playwright-cli install --skills",
            )
            return
        emit("playwright_cli", "INSTALLING", PLAYWRIGHT_CLI_SPEC)
        r = run(["npm", "install", "-g", PLAYWRIGHT_CLI_SPEC])
        if not shutil.which("playwright-cli"):
            emit("playwright_cli", "WARN", last_line(r.stderr, "global npm install failed"))
            return
    version = cli_version(run(["playwright-cli", "--version"]).stdout)
    if version and version > PLAYWRIGHT_CLI:
        # Never downgraded here: it may be in use for ordinary browsers.
        emit(
            "playwright_cli",
            "WARN",
            f"{'.'.join(map(str, version))} bundles a Playwright that camoucat does not support "
            f"(1.63 or newer); to drive Camoufox use {pinned}: npx --yes {PLAYWRIGHT_CLI_SPEC}",
        )
    else:
        emit("playwright_cli", "OK", ".".join(map(str, version or ())))
    if install:
        ok = run(["playwright-cli", "install", "--skills"]).returncode == 0
        emit(
            "playwright_cli_skills",
            "OK" if ok else "WARN",
            "" if ok else "run: playwright-cli install --skills",
        )


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--install", action="store_true", help="install missing components")
    ap.add_argument("--required-only", action="store_true", help="ignore playwright-cli and Xvfb")
    ap.add_argument("--self-test", action="store_true", help="test the parsing logic only")
    args = ap.parse_args()
    if args.self_test:
        return self_test()

    problem = python_problem(sys.version_info[:2])
    if problem:
        emit("python", "FAIL", problem)
        required_ok = False
    else:
        emit("python", "OK", platform.python_version())
        required_ok = check_package(args.install) is not None
        if required_ok:
            required_ok = check_browser(args.install)
        else:
            emit("camoucat_browser", "SKIP", "camoucat package not installed yet")

    if not args.required_only:
        check_playwright_cli(args.install)
        if platform.system() == "Linux":
            if shutil.which("Xvfb"):
                emit("xvfb", "OK")
            else:
                emit(
                    "xvfb",
                    "WARN",
                    "needed only for headless='virtual'; install via your package manager "
                    "(e.g. apt-get install -y xvfb)",
                )

    print(f"RESULT: {'ok' if required_ok else 'fail'}")
    return 0 if required_ok else 1


if __name__ == "__main__":
    sys.exit(main())
