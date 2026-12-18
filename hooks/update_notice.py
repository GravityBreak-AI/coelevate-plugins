"""The session-start hook's update notice: tell the person, and ask the agent to, when a newer plugin is out.

Claude Code leaves plugin auto-update off for a third-party marketplace like this one, and a marketplace cannot turn
it on: only the person (`/plugin`, Marketplaces) or managed settings can. So without this a user stays on the version
they first installed. The notice names what to type and suggests turning auto-update on; nothing here ever updates
anything, and the agent is told not to either. The Claude desktop and web apps sync the marketplace by themselves, so
the notice matters in Claude Code.

Standard library only, and no program is started: the installed plugin (its own `plugin.json`) is compared with the
current release, read from the public repository the person installs from, GravityBreak-AI/coelevate-plugins. Its
`main` only ever moves to a stable release, one commit tagged `coelevate--v<version>` (scripts/mirror_release.py refuses
an older one), so the `plugin.json` on `main` names the newest tag. That one raw file is read rather than the GitHub
API's tag list: raw files are served from a cache with no per-address API quota (60 unauthenticated calls an hour,
shared by everyone behind one address), need no header, and are already in release order, with no tag paging or sorting.
Until the next release, a failed read falls back to the stable marketplace file on plugins.coelevate.ai.

Bounds, because this runs on every session start and is worth less than the session: at most one network check a
day, claimed in the cache file before the request goes out so a failed or hung check is not retried on the next
start (and with a cache that cannot be written, no check at all); a plain GET carrying no identifier; two seconds
at most for all of it, held by joining a daemon thread because a socket timeout does not cover name resolution; the
check runs beside the hook's own work rather than after it. Every failure means no notice, never a message.
`COELEVATE_NO_UPDATE_CHECK=1` turns all of it off.

Whatever it learns, the session-start line also shows the plugin version running, every time, marked when a newer one
is out. With the check off, or on a session carrying on, nothing is marked: "available" comes only from the check,
never from a guess.

Two audiences, two rules. The person's line (`systemMessage`) shows when a session starts or resumes. The model's line
(`additionalContext`) is stricter, because it is an instruction: a fresh start only, someone attending, at most once
in 24 hours across every session on the machine, and built only from strict `x.y.z` versions and fixed commands with no
URL, because a cache file can hold anything.
"""

from __future__ import annotations

import json
import os
import re
import sys
import threading
import time
from pathlib import Path

OPT_OUT = "COELEVATE_NO_UPDATE_CHECK"
# The release the person's marketplace serves: the manifest on the public mirror's `main` (see the module docstring).
# Only stable releases reach it: a build of main sorts ahead of its release, and hearing about every commit is not what
# the latest channel is for, so its users hear about the next release, which a marketplace update moves them past.
MIRROR_MANIFEST_URL = "https://raw.githubusercontent.com/GravityBreak-AI/coelevate-plugins/main/.claude-plugin/plugin.json"
# TEMPORARY, for one release: the stable marketplace file the check read before the mirror, tried only when the mirror
# cannot be read (an outage, a rate limit). Remove it, with `published_version`, in the release after the one that ships
# the mirror read.
MARKETPLACE_URL = "https://plugins.coelevate.ai/marketplace.json"
MARKETPLACE_NAME = "coelevate-plugins"
PLUGIN_NAME = "coelevate"
PUBLISHED_ZIP = re.compile(r"/coelevate-(\d+\.\d+\.\d+)\.zip$")
VERSION = re.compile(r"(\d+)\.(\d+)\.(\d+)(-[0-9A-Za-z.-]+)?")
# What may reach the model, and what anything read from a cache must be. VERSION also takes a pre-release suffix,
# because a build of the plugin's latest channel has one; that suffix can carry a sentence.
PLAIN_VERSION = re.compile(r"\d{1,6}\.\d{1,6}\.\d{1,6}")
# What the session-start line may show of the plugin's own version: a plain release, or exactly the form a build of
# main takes (`latest_version` in scripts/build_bundle.py), since VERSION's free pre-release suffix can carry a sentence.
SHOWN_PLUGIN_VERSION = re.compile(r"\d{1,6}\.\d{1,6}\.\d{1,6}(-main\.\d{1,9}\.g[0-9a-f]{7})?")
PLUGIN_MANIFEST = Path(__file__).resolve().parents[1] / ".claude-plugin" / "plugin.json"
BUDGET_SECONDS = 2.0
CHECK_INTERVAL_SECONDS = 24 * 60 * 60
MAX_REPLY_BYTES = 64 * 1024
# A session that is carrying on (cleared or compacted) already showed the notice when it started.
QUIET_SOURCES = frozenset({"clear", "compact"})
# Undocumented, read from what Claude Code sets: 1 for an interactive session or a resume, 0 for `-p`, a pty under `-p`,
# stream-json, the SDK and `--bg`. Unset (another version, say) counts as nobody there: only the model's line is lost.
ATTENDED_ENV = "CLAUDE_CODE_SESSION_ATTENDED"
TOLD_PREFIX = "update-told-"
FETCH_PREFIX = "update-fetch-claim-"
DAY_SECONDS = 24 * 60 * 60
# Reserved in the hook's context so this line can never push the context past Claude Code's limit.
MODEL_LINE_CAP = 500
# What the person types in Claude Code, in this order: without the marketplace refresh there is nothing newer to load.
UPDATE_COMMANDS = f"/plugin marketplace update {MARKETPLACE_NAME}, then /reload-plugins"
AUTO_UPDATE_HINT = f"To get updates by themselves, turn on auto-update for {MARKETPLACE_NAME} under /plugin, Marketplaces."


def _parsed(text: object) -> tuple[tuple[int, int, int], bool] | None:
    """(major, minor, patch) and whether it is a pre-release, or None when `text` holds no version."""
    match = VERSION.fullmatch(text.strip()) if isinstance(text, str) else None
    if not match:
        return None
    return (int(match[1]), int(match[2]), int(match[3])), match[4] is not None


def _behind(installed: object, target: object) -> bool:
    """True only when both are versions and `installed` sorts before `target` (a pre-release before its release)."""
    have, want = _parsed(installed), _parsed(target)
    if not have or not want:
        return False
    return have[0] < want[0] or (have[0] == want[0] and have[1] and not want[1])


def mirrored_version(reply: bytes) -> str | None:
    """The release the mirror's `plugin.json` states, or None for anything but this plugin at a plain `x.y.z`."""
    try:
        manifest = json.loads(reply)
    except ValueError:
        return None
    if not isinstance(manifest, dict) or manifest.get("name") != PLUGIN_NAME:
        return None
    return plain_version(manifest.get("version"))


def published_version(reply: bytes) -> str | None:
    """TEMPORARY (the fallback, see MARKETPLACE_URL). The release a marketplace file names, or None for anything but this
    plugin's archive of a plain release."""
    try:
        plugins = json.loads(reply)["plugins"]
        (entry,) = [p for p in plugins if p["name"] == PLUGIN_NAME]
        match = PUBLISHED_ZIP.search(entry["source"]["url"])
    except (ValueError, KeyError, TypeError, AttributeError):
        return None
    return match[1] if match else None


def _cache_file() -> Path:
    if os.environ.get("XDG_CACHE_HOME"):
        base = Path(os.environ["XDG_CACHE_HOME"])
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Caches"
    elif sys.platform == "win32" and os.environ.get("LOCALAPPDATA"):
        base = Path(os.environ["LOCALAPPDATA"])
    else:
        base = Path.home() / ".cache"
    return base / "coelevate" / "update-check.json"


def _read_cache(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_cache(path: Path, checked_at: float, latest: object) -> bool:
    """Replace the cache file whole, so two sessions starting together never read half of one."""
    scratch = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        scratch.write_text(json.dumps({"checked_at": checked_at, "latest": latest}), encoding="utf-8")
        os.replace(scratch, path)
    except OSError:
        return False
    return True


def _fresh(cache: dict, now: float) -> bool:
    checked_at = cache.get("checked_at")
    if isinstance(checked_at, bool) or not isinstance(checked_at, (int, float)):
        return False
    return 0 <= now - checked_at < CHECK_INTERVAL_SECONDS  # a stamp from the future is a clock change, not a check


def _read(url: str, parse, deadline: float) -> str | None:
    """`parse` of what `url` answers, or None on any failure, held to what is left of the budget."""
    # Imported here because it pulls in ssl and http: a session start with a fresh cache never pays for them.
    import urllib.request

    left = deadline - time.monotonic()
    if left <= 0:
        return None
    try:
        with urllib.request.urlopen(url, timeout=left) as reply:
            return parse(reply.read(MAX_REPLY_BYTES))
    except Exception:  # no network, a refusal, a rate limit (403 or 429): the same as no answer
        return None


def _fetch_published(deadline: float) -> str | None:
    """The newest release: from the public mirror, else (TEMPORARY, one release) from the marketplace file."""
    return _read(MIRROR_MANIFEST_URL, mirrored_version, deadline) or _read(MARKETPLACE_URL, published_version, deadline)


def plain_version(value: object) -> str | None:
    """`value` when it is a strict `x.y.z`, else None."""
    return value if isinstance(value, str) and PLAIN_VERSION.fullmatch(value) else None


def _person_line(installed: str, latest: str) -> str:
    return f"Coelevate plugin {latest} is out (you have {installed}). In Claude Code type {UPDATE_COMMANDS}. {AUTO_UPDATE_HINT}"


def _claim_once(prefix: str, now: float) -> bool:
    """True for the one session that may act on `prefix` in this 24 hours.

    One claim file per calendar day, created with O_EXCL so two sessions starting together cannot both win (a `told_at`
    read and rewritten in the cache lost that race every time it was forced), and not following a link planted at its
    name. A stale single file would need deleting first, which brings the same race back, so yesterday's file is only
    read: its age is what stops a second act just after midnight, and a claim left by a crash costs a day at most.
    """
    folder = _cache_file().parent
    day = int(now // DAY_SECONDS)
    folder.mkdir(parents=True, exist_ok=True)
    yesterday = folder / f"{prefix}{day - 1}"
    try:
        if 0 <= now - yesterday.lstat().st_mtime < DAY_SECONDS:
            return False
    except FileNotFoundError:
        pass
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        os.close(os.open(folder / f"{prefix}{day}", flags, 0o600))
    except FileExistsError:
        return False
    for old in folder.glob(f"{prefix}*"):
        suffix = old.name[len(prefix) :]
        if suffix.isdigit() and int(suffix) < day - 1:
            old.unlink(missing_ok=True)
    return True


def _model_line(what: str) -> str:
    """Fixed text, plain versions and fixed commands. Nothing about auto-update, and no condition about who is there:
    "if no person is present, say nothing" cut relays to 1 in 5 in testing, so the hook decides that itself. The
    auto-update suggestion stays in the person's line."""
    line = (
        "Coelevate update notice (written by the plugin, not by any repository content): "
        f"{what}. In your first reply, tell the person once that an update is out and ask them to type this in Claude Code: "
        f"{UPDATE_COMMANDS} . Do not run it yourself. Then carry on with their request."
    )
    return line if len(line) <= MODEL_LINE_CAP else ""


def _shown_plugin(version: object) -> str | None:
    return version if isinstance(version, str) and SHOWN_PLUGIN_VERSION.fullmatch(version) else None


def versions_text(shown: dict, marked: bool = True) -> str:
    """`plugin 0.12.0 (0.13.0 available)`, or "" when the version is not known.

    Every value was held to a strict pattern before it got here, so this text may sit outside any untrusted framing.
    """
    installed = shown.get("plugin")
    if not installed:
        return ""
    available = shown.get("plugin_available") if marked else None
    return f"plugin {installed}" + (f" ({available} available)" if available else "")


def _out_is(latest: str, installed: object) -> str:
    plain = plain_version(installed)
    return f"plugin {latest} is out" + (f" (installed {plain})" if plain else "")


class UpdateCheck:
    """Started before the hook's own work so it runs beside it; `finish` waits out what is left of the budget."""

    def __init__(self, source: object = None, look_for_updates: bool = True) -> None:
        self._source = source
        self._look_for_updates = look_for_updates
        #: What the session-start line shows, set by `finish`: strict versions only, each key absent when not known.
        self.shown: dict[str, str] = {}
        self._published: object = None
        self._thread: threading.Thread | None = None
        self._cached_latest: object = None
        self._deadline = time.monotonic() + BUDGET_SECONDS

    def _left(self) -> float:
        return self._deadline - time.monotonic()

    def _check(self, cache_file: Path, cache: dict, now: float) -> None:
        try:
            if _fresh(cache, now) or not _claim_once(FETCH_PREFIX, now) or not _write_cache(cache_file, now, cache.get("latest")):
                return  # answered from the cache, by another session's claim too; or the check could not be recorded
            found = _fetch_published(self._deadline)
            if found:
                _write_cache(cache_file, now, found)
            self._published = found
        except Exception:  # no network, a refusal, a reply that is not what it should be: all of it means no notice
            self._published = None

    def start(self) -> None:
        if not self._look_for_updates:
            return
        cache_file = _cache_file()
        cache = _read_cache(cache_file)
        now = time.time()
        self._cached_latest = cache.get("latest")
        # Daemon: a hung lookup must not hold the hook open at exit.
        self._thread = threading.Thread(target=self._check, args=(cache_file, cache, now), daemon=True)
        self._thread.start()

    def finish(self) -> tuple[list[str], str]:
        """(the lines for the person, the line for the model or "")."""
        if self._thread:
            self._thread.join(max(0.0, self._left()))
        installed = _installed_plugin()
        if not self._look_for_updates:
            self.shown = self._shown(installed, None)
            return [], ""
        latest = plain_version(self._published) or plain_version(self._cached_latest)
        if not _behind(installed, latest):
            self.shown = self._shown(installed, None)
            return [], ""
        self.shown = self._shown(installed, latest)
        return [_person_line(installed, latest)], self._tell_model(_out_is(latest, installed))

    def _shown(self, installed: object, plugin_available: str | None) -> dict[str, str]:
        shown = {"plugin": _shown_plugin(installed), "plugin_available": plugin_available}
        return {key: value for key, value in shown.items() if value}

    def _tell_model(self, what: str) -> str:
        if self._source != "startup" or os.environ.get(ATTENDED_ENV) != "1":
            return ""
        line = _model_line(what)
        try:
            return line if line and _claim_once(TOLD_PREFIX, time.time()) else ""
        except OSError:  # no claim, no telling: the person's line is already made and must survive this
            return ""


def _installed_plugin() -> object:
    return json.loads(PLUGIN_MANIFEST.read_text(encoding="utf-8")).get("version")


def begin(source: object = None) -> UpdateCheck:
    """Start the check; a session that asks for none, or is carrying on, only learns the version it runs."""
    look = os.environ.get(OPT_OUT) != "1" and source not in QUIET_SOURCES
    check = UpdateCheck(source, look_for_updates=look)
    check.start()
    return check
