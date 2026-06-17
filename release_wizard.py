"""Interactive release wizard for Gravity Nexus.

Guides you through:
  1. Pre-flight checks (branch, clean tree)
  2. Version bump + pre-release type
  3. Release notes from CHANGELOG.md
  4. File updates (version, changelog, ISS)
  5. Build (Nuitka + Inno Setup via release.py)
  6. Push commits + create GitHub draft release

Usage::

    python release_wizard.py

Requires::

    pip install questionary
    GITHUB_TOKEN env var (or .env file) for GitHub release step
"""
from __future__ import annotations

import os
import re
import socket
import subprocess
import sys
from pathlib import Path

# Windows may prefer unreachable IPv6 addresses; force IPv4.
_orig_getaddrinfo = socket.getaddrinfo


def _ipv4_only_getaddrinfo(host, port, family=socket.AF_UNSPEC, type=0, proto=0, flags=0):
    del family
    return _orig_getaddrinfo(host, port, socket.AF_INET, type, proto, flags)

socket.getaddrinfo = _ipv4_only_getaddrinfo


try:
    import questionary
    from questionary import Style
except ImportError:
    sys.exit(
        "Missing dependency: run  pip install questionary  then try again."
    )

try:
    import requests
except ImportError:
    sys.exit(
        "Missing dependency: run  pip install requests  then try again."
    )

ROOT = Path(__file__).resolve().parent
VERSION_FILE = ROOT / "app" / "_version.py"
CHANGELOG_FILE = ROOT / "CHANGELOG.md"
GITHUB_REPO = "GravityGuild/gravity_nexus"

STYLE = Style(
    [
        ("qmark", "fg:#00d7ff bold"),
        ("question", "bold"),
        ("answer", "fg:#00d7ff bold"),
        ("pointer", "fg:#00d7ff bold"),
        ("highlighted", "fg:#00d7ff bold"),
        ("selected", "fg:#00d7ff"),
        ("separator", "fg:#6c6c6c"),
        ("instruction", "fg:#6c6c6c"),
    ]
)

_WIDTH = 50


# ---------------------------------------------------------------------------
# Printing helpers
# ---------------------------------------------------------------------------

def _header(title: str) -> None:
    print(f"\n{'─' * _WIDTH}")
    print(f"  {title}")
    print(f"{'─' * _WIDTH}")


def _ok(msg: str) -> None:
    questionary.print(f"  [ok] {msg}", style="fg:ansigreen")


def _warn(msg: str) -> None:
    questionary.print(f"  [!]  {msg}", style="fg:ansiyellow")


def _info(msg: str) -> None:
    questionary.print(f"  {msg}", style="fg:ansicyan")


def _err(msg: str) -> None:
    questionary.print(f"  [ERR] {msg}", style="fg:ansired")


# ---------------------------------------------------------------------------
# Version utilities
# ---------------------------------------------------------------------------

def _read_version() -> str:
    text = VERSION_FILE.read_text(encoding="utf-8")
    m = re.search(r'^__version__\s*=\s*["\']([^"\']+)["\']', text, re.MULTILINE)
    if not m:
        sys.exit("Could not parse __version__ from app/_version.py")
    return m.group(1)


def _write_version(version: str) -> None:
    text = VERSION_FILE.read_text(encoding="utf-8")
    new_text = re.sub(
        r'(^__version__\s*=\s*["\'])[^"\']*(["\'])',
        rf'\g<1>{version}\g<2>',
        text,
        flags=re.MULTILINE,
    )
    VERSION_FILE.write_text(new_text, encoding="utf-8")


def _compute_new_version(
    current: str,
    bump: str,
    pre_type: str | None,
    pre_num: int,
) -> str:
    base = re.match(r'^(\d+)\.(\d+)\.(\d+)', current)
    if not base:
        sys.exit(f"Cannot parse current version: {current!r}")
    major, minor, patch = int(base.group(1)), int(base.group(2)), int(base.group(3))

    if bump == "major":
        major += 1
        minor = 0
        patch = 0
    elif bump == "minor":
        minor += 1
        patch = 0
    elif bump == "patch":
        patch += 1

    base_ver = f"{major}.{minor}.{patch}"
    return f"{base_ver}-{pre_type}.{pre_num}" if pre_type else base_ver


# ---------------------------------------------------------------------------
# CHANGELOG utilities
# ---------------------------------------------------------------------------

def _extract_unreleased() -> str:
    """Return the body under ## Unreleased (stripped), or empty string."""
    text = CHANGELOG_FILE.read_text(encoding="utf-8")
    m = re.search(r'^## Unreleased\n(.*?)(?=^## |\Z)', text, re.MULTILINE | re.DOTALL)
    if not m:
        return ""
    return m.group(1).strip()


def _move_unreleased_to_version(version: str) -> None:
    """Rename ## Unreleased → ## v{version} and insert a fresh ## Unreleased."""
    text = CHANGELOG_FILE.read_text(encoding="utf-8")
    m = re.search(r'(## Unreleased\n)(.*?)(?=^## |\Z)', text, re.MULTILINE | re.DOTALL)
    if not m:
        return
    content = m.group(2)
    replacement = f"## Unreleased\n\n\n## v{version}\n{content}"
    new_text = text[: m.start()] + replacement + text[m.end() :]
    CHANGELOG_FILE.write_text(new_text, encoding="utf-8")


# ---------------------------------------------------------------------------
# ISS version sync (mirrors release.py)
# ---------------------------------------------------------------------------

def _sync_iss_version(version: str) -> None:
    iss_path = ROOT / "installer" / "gravity_nexus_setup.iss"
    if not iss_path.exists():
        _warn(f"ISS file not found: {iss_path} — skipping")
        return
    text = iss_path.read_text(encoding="utf-8")
    new_text, count = re.subn(
        r'(#define\s+AppVersion\s+")[^"]*(")', rf'\g<1>{version}\g<2>', text
    )
    if count == 0:
        _warn("#define AppVersion not found in .iss — skipping")
        return
    if new_text != text:
        iss_path.write_text(new_text, encoding="utf-8")
        _ok(f"installer/gravity_nexus_setup.iss → AppVersion {version!r}")
    else:
        _ok(f"ISS AppVersion already {version!r}")


# ---------------------------------------------------------------------------
# Git utilities
# ---------------------------------------------------------------------------

def _git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], capture_output=True, text=True, cwd=ROOT)


def _current_branch() -> str:
    return _git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()


def _is_tree_clean() -> bool:
    return _git("status", "--porcelain").stdout.strip() == ""


def _git_run(*args: str) -> None:
    result = _git(*args)
    if result.returncode != 0:
        sys.exit(f"git {' '.join(args)} failed:\n{result.stderr}")


# ---------------------------------------------------------------------------
# GitHub API
# ---------------------------------------------------------------------------

def _github_headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def _create_draft_release(
    token: str, tag: str, name: str, body: str, prerelease: bool
) -> dict:
    resp = requests.post(
        f"https://api.github.com/repos/{GITHUB_REPO}/releases",
        json={
            "tag_name": tag,
            "name": name,
            "body": body,
            "draft": True,
            "prerelease": prerelease,
        },
        headers=_github_headers(token),
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def _upload_asset(token: str, upload_url: str, file_path: Path) -> None:
    url = upload_url.split("{")[0]
    with file_path.open("rb") as f:
        requests.post(
            url,
            params={"name": file_path.name},
            headers={
                **_github_headers(token),
                "Content-Type": "application/octet-stream",
            },
            data=f,
            timeout=300,
        ).raise_for_status()


# ---------------------------------------------------------------------------
# Wizard phases
# ---------------------------------------------------------------------------

def _phase_preflight() -> str:
    _header("Phase 1 · Pre-flight checks")

    branch = _current_branch()
    if branch not in ("main", "master"):
        _warn(f"You are on branch '{branch}', not main.")
        if not questionary.confirm("Continue on this branch?", style=STYLE).ask():
            sys.exit("Aborted.")
    else:
        _ok(f"Branch: {branch}")

    if not _is_tree_clean():
        _warn("Working tree has uncommitted changes:")
        for line in _git("status", "--short").stdout.splitlines():
            print(f"      {line}")
        if not questionary.confirm("Continue with a dirty tree?", style=STYLE).ask():
            sys.exit("Aborted.")
    else:
        _ok("Working tree is clean")

    return branch


def _phase_version() -> tuple[str, str, bool]:
    """Returns (new_version, tag, is_prerelease)."""
    _header("Phase 2 · Version")

    current = _read_version()
    _info(f"Current version: {current}")
    print()

    bump = questionary.select(
        "Version component to bump:",
        choices=["patch", "minor", "major", "no change"],
        style=STYLE,
    ).ask()
    if bump is None:
        sys.exit("Aborted.")

    pre_choice = questionary.select(
        "Pre-release type:",
        choices=["stable", "alpha", "beta", "rc"],
        style=STYLE,
    ).ask()
    if pre_choice is None:
        sys.exit("Aborted.")

    pre_type: str | None = None
    pre_num = 1
    if pre_choice != "stable":
        pre_type = pre_choice
        raw = questionary.text("Pre-release number:", default="1", style=STYLE).ask()
        pre_num = int(raw or "1")

    new_version = _compute_new_version(
        current,
        bump if bump != "no change" else "none",
        pre_type,
        pre_num,
    )
    tag = f"v{new_version}"
    is_prerelease = pre_type is not None

    print()
    questionary.print(f"  New version → {tag}", style="bold fg:ansigreen")
    print()

    if not questionary.confirm("Does this look right?", default=True, style=STYLE).ask():
        sys.exit("Aborted. Edit app/_version.py manually and re-run.")

    return new_version, tag, is_prerelease


def _phase_release_notes() -> str:
    _header("Phase 3 · Release notes")

    notes = _extract_unreleased()
    if not notes:
        _warn("No content found under '## Unreleased' in CHANGELOG.md.")
        if not questionary.confirm(
            "Continue without release notes?", default=False, style=STYLE
        ).ask():
            sys.exit("Aborted. Update CHANGELOG.md and re-run.")
        return ""

    _info("Release notes (from ## Unreleased):")
    print()
    for line in notes.splitlines():
        print(f"    {line}")
    print()

    if not questionary.confirm("Use these as release notes?", default=True, style=STYLE).ask():
        sys.exit("Aborted. Edit CHANGELOG.md and re-run.")

    return notes


def _phase_confirm(version: str, tag: str, is_prerelease: bool, branch: str) -> None:
    _header("Phase 4 · Release plan")

    _info(f"Version    : {version}")
    _info(f"Tag        : {tag}")
    _info(f"Pre-release: {'yes' if is_prerelease else 'no (stable)'}")
    _info(f"Branch     : {branch}")
    _info(f"Actions    : update files → commit → build → push → GitHub draft release")
    print()

    if not questionary.confirm(
        "Proceed with the full release?", default=False, style=STYLE
    ).ask():
        sys.exit("Aborted.")


def _phase_update_files(version: str) -> None:
    _header("Phase 5 · Update files")

    _write_version(version)
    _ok(f"app/_version.py → {version!r}")

    _move_unreleased_to_version(version)
    _ok("CHANGELOG.md — moved Unreleased section")

    _sync_iss_version(version)

    _git_run(
        "add",
        "app/_version.py",
        "CHANGELOG.md",
        "installer/gravity_nexus_setup.iss",
    )
    _git_run("commit", "-m", f"chore: bump version to v{version}")
    _ok(f"Committed version bump (v{version})")


def _phase_build() -> None:
    _header("Phase 6 · Build")

    build_env = ROOT / "build_env"
    skip_venv = False
    if build_env.exists():
        skip_venv = questionary.confirm(
            "build_env already exists — skip venv rebuild?",
            default=True,
            style=STYLE,
        ).ask()

    cmd = [sys.executable, str(ROOT / "release.py")]
    if skip_venv:
        cmd.append("--skip-venv")

    print()
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode != 0:
        sys.exit("\nBuild failed. Fix the error and re-run.")


def _phase_github(
    version: str,
    tag: str,
    notes: str,
    is_prerelease: bool,
    branch: str,
) -> None:
    _header("Phase 7 · Push & GitHub draft release")

    # Load token from .env or environment
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.startswith("GITHUB_TOKEN="):
                os.environ.setdefault("GITHUB_TOKEN", line.split("=", 1)[1].strip())

    token = os.environ.get("GITHUB_TOKEN") or questionary.password(
        "GitHub personal access token (needs repo scope):", style=STYLE
    ).ask()
    if not token:
        sys.exit("No GitHub token provided — skipping GitHub release.")

    # Push commits
    push_commits = questionary.confirm(
        f"Push commits on '{branch}' to origin?", default=True, style=STYLE
    ).ask()
    if push_commits:
        _git_run("push", "origin", branch)
        _ok(f"Pushed {branch} → origin")

    # Create draft release
    installer = (
        ROOT / "installer" / "Output" / f"GravityNexus_Setup_{version}.exe"
    )

    _info(f"Creating draft release {tag} on GitHub …")
    try:
        release = _create_draft_release(
            token=token,
            tag=tag,
            name=f"Gravity Nexus {tag}",
            body=notes or f"Gravity Nexus {tag}",
            prerelease=is_prerelease,
        )
    except requests.HTTPError as exc:
        resp = exc.response
        detail = f"{resp.status_code} — {resp.text[:300]}" if resp is not None else str(exc)
        _err(f"GitHub API error: {detail}")
        sys.exit(1)

    html_url = release.get("html_url", "")
    upload_url = release.get("upload_url", "")
    _ok(f"Draft release created: {html_url}")

    # Upload installer artifact
    if installer.exists() and upload_url:
        size_mb = installer.stat().st_size / (1024 * 1024)
        _info(f"Uploading installer ({size_mb:.1f} MB) …")
        try:
            _upload_asset(token, upload_url, installer)
            _ok(f"Uploaded {installer.name}")
        except requests.HTTPError as exc:
            upload_resp = exc.response
            code = upload_resp.status_code if upload_resp is not None else "?"
            _warn(f"Installer upload failed: {code}")
    elif not installer.exists():
        _warn(f"Installer not found at {installer} — skipping upload")

    print()
    questionary.print(f"  Draft URL → {html_url}", style="bold fg:ansigreen")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    print()
    questionary.print(f"  {'═' * _WIDTH}", style="bold fg:ansicyan")
    questionary.print(f"      Gravity Nexus Release Wizard", style="bold fg:ansicyan")
    questionary.print(f"  {'═' * _WIDTH}", style="bold fg:ansicyan")

    branch = _phase_preflight()
    version, tag, is_prerelease = _phase_version()
    notes = _phase_release_notes()
    _phase_confirm(version, tag, is_prerelease, branch)
    _phase_update_files(version)
    _phase_build()
    _phase_github(version, tag, notes, is_prerelease, branch)

    print()
    questionary.print(f"  {'═' * _WIDTH}", style="bold fg:ansigreen")
    questionary.print(f"      DONE — Gravity Nexus {tag}", style="bold fg:ansigreen")
    questionary.print(f"  {'═' * _WIDTH}", style="bold fg:ansigreen")
    print()
    _info("Open the draft URL, do a final review, then publish!")
    print()


if __name__ == "__main__":
    main()
