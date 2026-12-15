"""The session-start hook's update notice: tell the person, and ask the agent to, when a newer plugin or client is out.

Claude Code leaves plugin auto-update off for a marketplace like this one, and a marketplace cannot turn it on, so
without this a user stays on the version they first installed. The notice names the command to run; nothing here
ever updates anything, and the agent is told not to run it either.

It asks the client first: `coelevate doctor --updates --json` compares the client with PyPI and this plugin with the
stable marketplace file, reads no credential, and is run with no `COELEVATE_*` variable from an empty folder. A
client too old for that flag refuses it as a usage error, and with no client on PATH, or one chosen through
`COELEVATE_CLI` (the user's own choice, left alone), there is nobody to ask. Then the hook does what it can itself:

- the installed plugin (its own `plugin.json`) against the current release, read from the stable marketplace file;
- a `coelevate` on PATH against the release the plugin pins, a floor: a newer client is fine.

Bounds, because this runs on every session start and is worth less than the session: at most one network check a
day, claimed in the cache file before the request goes out so a failed or hung check is not retried on the next
start (and with a cache that cannot be written, no check at all); a plain GET carrying no identifier; two seconds
at most for all of it, held by joining daemon threads because a socket timeout does not cover name resolution; the
checks run beside the hook's own client calls rather than after them, so they cost it nothing when those take longer.
Every failure means no notice, never a message. `COELEVATE_NO_UPDATE_CHECK=1` turns all of it off.

Whatever it learns, the session-start line also shows the versions running, every time: the plugin's own and the
client's, each marked when a newer one is out. With the check off, or on a session carrying on, only `coelevate
--version` is asked, which is local, and nothing is marked: "available" comes only from the check, never from a guess.

Two audiences, two rules. The person's line (`systemMessage`) shows when a session starts or resumes. The model's line
(`additionalContext`) is stricter, because it is an instruction: a fresh start only, someone attending, at most once
in 24 hours across every session on the machine, and built only from strict `x.y.z` versions and fixed commands with no
URL, because a cache file or a client's output can hold anything.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

OPT_OUT = "COELEVATE_NO_UPDATE_CHECK"
# A marketplace the user already reads, so no extra file to publish: each release rewrites it to name that release's
# zip. Only the stable one is read: a build of main sorts ahead of its release, and hearing about every commit is not
# what the latest channel is for, so its users hear about the next release, which `claude plugin update` moves them past.
MARKETPLACE_URL = "https://plugins.coelevate.ai/marketplace.json"
PLUGIN_NAME = "coelevate"
PUBLISHED_ZIP = re.compile(r"/coelevate-(\d+\.\d+\.\d+)\.zip$")
VERSION = re.compile(r"(\d+)\.(\d+)\.(\d+)(-[0-9A-Za-z.-]+)?")
# What may reach the model, and what anything read from a cache or a client must be. VERSION also takes a pre-release
# suffix, because a build of the plugin's latest channel has one; that suffix can carry a sentence.
PLAIN_VERSION = re.compile(r"\d{1,6}\.\d{1,6}\.\d{1,6}")
CLIENT_VERSION_OUTPUT = re.compile(r"coelevate (\d{1,6}\.\d{1,6}\.\d{1,6})")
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
# Reserved in the hook's context so this line can never push the catalogue past Claude Code's limit.
MODEL_LINE_CAP = 500
PLUGIN_COMMANDS = "claude plugin marketplace update coelevate-plugins && claude plugin update coelevate@coelevate-plugins"
# The first client with `coelevate update`, which upgrades the client the way it was installed (uv or pipx). An older
# one has no such command, and the hook cannot tell its installer: `uv tool install` over a pipx install is refused.
UPDATE_COMMAND_SINCE = "0.7.0"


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


def published_version(reply: bytes) -> str | None:
    """The release a marketplace file names, or None for anything but this plugin's archive of a plain release."""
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


def _fetch_published() -> str | None:
    # Imported here because it pulls in ssl and http: a session start with a fresh cache never pays for them.
    import urllib.request

    with urllib.request.urlopen(MARKETPLACE_URL, timeout=BUDGET_SECONDS) as reply:
        return published_version(reply.read(MAX_REPLY_BYTES))


def plain_version(value: object) -> str | None:
    """`value` when it is a strict `x.y.z`, else None."""
    return _plain(value)


def _plain(value: object) -> str | None:
    return value if isinstance(value, str) and PLAIN_VERSION.fullmatch(value) else None


def _client_on_path() -> str | None:
    """The `coelevate` on PATH to ask, or None: a client chosen through `COELEVATE_CLI` is left alone."""
    return None if os.environ.get("COELEVATE_CLI") else shutil.which("coelevate")


def _ask_client(client: str, arguments: list[str], timeout: float) -> subprocess.CompletedProcess | None:
    """Run the client from an empty folder without any `COELEVATE_*` variable: this check needs no credential."""
    if timeout <= 0:
        return None
    env = {name: value for name, value in os.environ.items() if not name.startswith("COELEVATE_")}
    with tempfile.TemporaryDirectory(prefix="coelevate-check-") as neutral:
        return subprocess.run(
            [client, *arguments], capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL, env=env, cwd=neutral
        )


def _client_version(client: str, timeout: float) -> str | None:
    """What `coelevate --version` says, or None when it does not say exactly that."""
    done = _ask_client(client, ["--version"], timeout)
    found = CLIENT_VERSION_OUTPUT.fullmatch(done.stdout.strip()) if done and done.returncode == 0 else None
    return found[1] if found else None


def _doctor_updates(client: str, plugin_version: object, timeout: float) -> dict | None:
    """The plain versions the client's own check reports, or None when it cannot answer (a usage error on an older client)."""
    known = isinstance(plugin_version, str) and VERSION.fullmatch(plugin_version)
    extra = ["--plugin-version", plugin_version] if known else []
    done = _ask_client(client, ["doctor", "--updates", *extra, "--json"], timeout)
    if not done or done.returncode != 0:
        return None
    reply = json.loads(done.stdout)
    client_part, plugin_part = reply["client"], reply.get("plugin") or {}
    return {
        "installed": _plain(client_part["installed"]),
        "client_latest": _plain(client_part["latest"]),
        "plugin_latest": _plain(plugin_part.get("latest")),
    }


def _plugin_line(installed: str, latest: str, command: str) -> str:
    return f"Coelevate plugin {latest} is out (you have {installed}). In your shell run: {command}, then /reload-plugins here."


def _pin_install(found: str, pinned_client: str) -> str:
    """The command that brings a client below the pin up to it, for the way it was installed.

    Not `uv tool upgrade`: it does nothing for a client installed with an exact pin, which is how the install lines give
    it. A client with `coelevate update` picks uv or pipx itself; an older one gets both commands, because uv refuses to
    install over a pipx install and pipx needs `--force` to replace its own (both checked against the real tools).
    """
    if not _behind(found, UPDATE_COMMAND_SINCE):
        return "coelevate update"
    return f"uv tool install {pinned_client} if you installed it with uv, or pipx install --force {pinned_client} if with pipx"


def _client_line(found: str, package: str, pinned: str) -> str:
    command = _pin_install(found, f"{package}=={pinned}")
    return f"The coelevate on your PATH is {found}; this plugin expects {pinned}. Upgrade it the way you installed it: {command}"


def _newer_client_line(found: str, latest: str) -> str:
    return f"Coelevate client {latest} is out (you have {found}). In your shell run: coelevate update"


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


def _model_line(what: list[str], command: str) -> str:
    """Fixed text, plain versions and a fixed command. Nothing about auto-update, and no condition about who is there:
    "if no person is present, say nothing" cut relays to 1 in 5 in testing, so the hook decides that itself."""
    line = (
        "Coelevate update notice (written by the plugin, not by any repository content): "
        f"{'; '.join(what)}. In your first reply, tell the person once that an update is out and ask them to run this in "
        f"their own shell: {command} . Do not run it yourself. Then carry on with their request."
    )
    return line if len(line) <= MODEL_LINE_CAP else ""


def _shown_plugin(version: object) -> str | None:
    return version if isinstance(version, str) and SHOWN_PLUGIN_VERSION.fullmatch(version) else None


def _with_marker(name: str, installed: str | None, available: str | None) -> str:
    return f"{name} {installed}" + (f" ({available} available)" if available else "") if installed else ""


def versions_text(shown: dict, marked: bool = True) -> str:
    """`plugin 0.12.0 (0.13.0 available) · client 0.9.0`, leaving out what is not known; "" when nothing is.

    Every value was held to a strict pattern before it got here, so this text may sit outside any untrusted framing.
    """
    parts = [
        _with_marker("plugin", shown.get("plugin"), shown.get("plugin_available") if marked else None),
        _with_marker("client", shown.get("client"), shown.get("client_available") if marked else None),
    ]
    return " · ".join(part for part in parts if part)


def _out_is(what: str, latest: str, installed: object) -> str:
    plain = _plain(installed)
    return f"{what} {latest} is out" + (f" (installed {plain})" if plain else "")


class UpdateCheck:
    """Started before the hook's own work so it runs beside it; `finish` waits out what is left of the budget."""

    def __init__(self, pinned_client: str, source: object = None, look_for_updates: bool = True) -> None:
        self._pinned_client = pinned_client
        self._source = source
        self._look_for_updates = look_for_updates
        #: What the session-start line shows, set by `finish`: strict versions only, each key absent when not known.
        self.shown: dict[str, str] = {}
        self._results: dict[str, object] = {}
        self._threads: list[threading.Thread] = []
        self._cached_latest: object = None
        self._deadline = time.monotonic() + BUDGET_SECONDS
        self._client_answered = threading.Event()

    def _left(self) -> float:
        return self._deadline - time.monotonic()

    def _spawn(self, key: str, work) -> None:
        def run() -> None:
            try:
                self._results[key] = work()
            except Exception:  # no network, a slow client, a refused request: all of it just means no notice
                self._results[key] = None

        thread = threading.Thread(target=run, daemon=True)  # daemon: a hung lookup must not hold the hook open at exit
        thread.start()
        self._threads.append(thread)

    def _ask_the_client(self) -> str | None:
        """The client's own check, then at least its version; the marketplace check waits on this."""
        client = _client_on_path()
        if client is None:
            self._client_answered.set()
            return None
        try:
            self._results["doctor"] = _doctor_updates(client, _installed_plugin(), self._left())
        except Exception:  # a client too old for the flag, or a reply that is not what it should be
            self._results["doctor"] = None
        finally:
            self._client_answered.set()
        doctor = self._results["doctor"]
        return doctor["installed"] if doctor else _client_version(client, self._left())

    def _published_plugin(self, cache_file: Path, cache: dict, now: float) -> str | None:
        """The current plugin release: the client's answer when it has one, else this hook's own daily check."""
        self._client_answered.wait(max(0.0, self._left()))
        doctor = self._results.get("doctor")
        if doctor and doctor["plugin_latest"]:
            return doctor["plugin_latest"]
        if _fresh(cache, now) or not _claim_once(FETCH_PREFIX, now) or not _write_cache(cache_file, now, cache.get("latest")):
            return None  # answered from the cache, by another session's claim too; or the check could not be recorded
        found = _fetch_published()
        if found:
            _write_cache(cache_file, now, found)
        return found

    def _client_version_only(self) -> str | None:
        client = _client_on_path()
        return _client_version(client, self._left()) if client else None

    def start(self) -> None:
        if not self._look_for_updates:
            self._spawn("client", self._client_version_only)
            return
        cache_file = _cache_file()
        cache = _read_cache(cache_file)
        now = time.time()
        self._cached_latest = cache.get("latest")
        self._spawn("client", self._ask_the_client)
        self._spawn("published", lambda: self._published_plugin(cache_file, cache, now))

    def _command(self, found: str | None, pin_behind: bool) -> str:
        """The one thing to run, by which client this machine has. Each form is fixed text plus the plugin's own pin."""
        if os.environ.get("COELEVATE_CLI"):
            return PLUGIN_COMMANDS  # their client is theirs: only the plugin is ours to name
        if found:
            if pin_behind and _behind(found, UPDATE_COMMAND_SINCE):
                pin = self._pinned_client
                return (
                    f"uv tool install {pin} && coelevate update if you installed it with uv, "
                    f"or pipx install --force {pin} && coelevate update if with pipx"
                )
            return "coelevate update"
        if shutil.which("coelevate") is None and shutil.which("uvx") is not None:
            return f"uvx --from {self._pinned_client} coelevate update"
        return PLUGIN_COMMANDS

    def finish(self) -> tuple[list[str], str]:
        """(the lines for the person, the line for the model or "")."""
        for thread in self._threads:
            thread.join(max(0.0, self._left()))
        if not self._look_for_updates:
            self.shown = self._shown(_installed_plugin(), _plain(self._results.get("client")), None)
            return [], ""
        installed = _installed_plugin()
        latest = _plain(self._results.get("published")) or _plain(self._cached_latest)
        package, _, pinned = self._pinned_client.partition("==")
        found = _plain(self._results.get("client"))
        doctor = self._results.get("doctor") or {}
        client_latest = doctor.get("client_latest")
        plugin_behind = _behind(installed, latest)
        pin_behind = _behind(found, pinned)
        client_behind = _behind(found, client_latest)
        command = self._command(found, pin_behind)
        lines, what = [], []
        if plugin_behind:
            lines.append(_plugin_line(installed, latest, command))
            what.append(_out_is("plugin", latest, installed))
        if pin_behind:
            lines.append(_client_line(found, package, pinned))
            what.append(_out_is("client", client_latest if client_behind else pinned, found))
        elif client_behind:
            lines.append(_newer_client_line(found, client_latest))
            what.append(_out_is("client", client_latest, found))
        self.shown = self._shown(installed, found, latest if plugin_behind else None)
        if pin_behind:
            self.shown["client_available"] = client_latest if client_behind else pinned
        elif client_behind:
            self.shown["client_available"] = client_latest
        if not lines:
            return [], ""
        if not plugin_behind:
            command = _pin_install(found, self._pinned_client) if pin_behind else "coelevate update"
        return lines, self._tell_model(what, command)

    def _shown(self, installed: object, found: str | None, plugin_available: str | None) -> dict[str, str]:
        """The versions this machine runs, as far as a client answered. A client chosen through `COELEVATE_CLI` is the
        person's own and is never asked, so it is left out; the pin run through `uvx` is added by the hook, which alone
        knows whether that run answered."""
        shown = {"plugin": _shown_plugin(installed), "client": found, "plugin_available": plugin_available}
        return {key: value for key, value in shown.items() if value}

    def _tell_model(self, what: list[str], command: str) -> str:
        if self._source != "startup" or os.environ.get(ATTENDED_ENV) != "1":
            return ""
        line = _model_line(what, command)
        try:
            return line if line and _claim_once(TOLD_PREFIX, time.time()) else ""
        except OSError:  # no claim, no telling: the person's line is already made and must survive this
            return ""


def _installed_plugin() -> object:
    return json.loads(PLUGIN_MANIFEST.read_text(encoding="utf-8")).get("version")


def begin(pinned_client: str, source: object = None) -> UpdateCheck:
    """Start the checks; a session that asks for none, or is carrying on, only learns the versions it runs."""
    look = os.environ.get(OPT_OUT) != "1" and source not in QUIET_SOURCES
    check = UpdateCheck(pinned_client, source, look_for_updates=look)
    check.start()
    return check
