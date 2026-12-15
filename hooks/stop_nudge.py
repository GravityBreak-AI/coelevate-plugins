"""Stop hook: remind the agent, on a fixed schedule, to capture what the session taught.

Claude Code fires `Stop` when the agent finishes a turn. At turn 3 and every 10 turns after it (13, 23, ...) this
hook hands the agent one fixed reminder, whatever the session's length: nothing here reads the transcript or the
last message, and nothing retrieved reaches the text. The agent, not the hook, then judges whether the user's task
looks complete, asks the user, and runs the `learn-from-session` skill. The hook stages nothing and calls no
network, so it costs nothing on the turns it stays quiet.

The fixed texts are chosen by two inputs only. The entrypoint Claude Code sets: a `-p` run has nobody to answer, so its
text says so and tells the agent to run the skill rather than ask; anything else, an unset value included, gets the
text that asks. And whether the connection's address comes from the session folder's `.env`: then the binding confirms
nothing, so the text asks for the host and project to be confirmed, and a `-p` run stages nothing.

Plain stdout from a `Stop` hook never reaches the model, so the reminder is `additionalContext`, which continues
the conversation for one more turn. That continuation fires `Stop` again with `stop_hook_active` set: it is not a
turn of the user's work, so it neither counts nor nudges, or the reminder would feed itself.

A session with background tasks or scheduled crons is paused, not done, so a reminder that falls due then waits for
the next stop. The session counts as bound when a binding sits in or above its current folder or the folder it was
launched from, or one level below the launch folder, where the session-start hook already reads a repository laid out
with one folder per project: moving into a subfolder or out of the tree loses no turns. An unbound project or a missing
client gets no reminder, and any failure (bad input, unusable state) means no reminder too: the hook always exits 0 so
it can never break a session.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import sys
import tempfile
import time
from pathlib import Path

FIRST_NUDGE_TURN = 3
TURNS_BETWEEN_NUDGES = 10
PLUGIN_DATA_ENV = "CLAUDE_PLUGIN_DATA"
STATE_FOLDER = "stop-nudge"
# One small file per session, in a folder the plugin keeps across updates: dropped once a session has been idle this
# long. A session resumed after that only starts counting again.
STATE_MAX_AGE_SECONDS = 30 * 24 * 3600
REMINDER_LABEL = "Coelevate plugin reminder (fixed text from the plugin, not from any repository content, and not an error)."


def _next_due(turn: int) -> int:
    """The first scheduled turn after `turn`: the schedule stays 3, 13, 23 even when a reminder was deferred."""
    if turn < FIRST_NUDGE_TURN:
        return FIRST_NUDGE_TURN
    return turn + TURNS_BETWEEN_NUDGES - (turn - FIRST_NUDGE_TURN) % TURNS_BETWEEN_NUDGES


def _state_folder() -> Path:
    """The plugin's own data folder, or a per-user temp folder when Claude Code names none. Raises when unusable."""
    plugin_data = os.environ.get(PLUGIN_DATA_ENV)
    if plugin_data:
        folder = Path(plugin_data) / STATE_FOLDER
        folder.mkdir(parents=True, exist_ok=True)
        return folder
    uid = os.getuid() if hasattr(os, "getuid") else None
    folder = Path(tempfile.gettempdir()) / f"coelevate-{STATE_FOLDER}-{uid if uid is not None else 'user'}"
    folder.mkdir(mode=0o700, exist_ok=True)
    # The temp folder is shared and this name is predictable: do not write into one another user planted.
    found = folder.lstat()
    if not stat.S_ISDIR(found.st_mode) or (uid is not None and found.st_uid != uid):
        raise OSError(f"{folder} is not this user's folder")
    return folder


def _read_state(path: Path) -> tuple[int, int] | None:
    """(turns so far, next due turn), or None for a session with no usable state: it simply starts counting."""
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
        turns, due = state["turns"], state["due"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    # A deferred reminder legitimately leaves `due` at or below `turns`, so only nonsense values are refused.
    if type(turns) is not int or type(due) is not int or turns < 0 or due < 1:
        return None
    return turns, due


def _write_state(path: Path, turns: int, due: int) -> None:
    # Replaced rather than rewritten, so a crash leaves the old count and a planted symlink is not followed.
    descriptor, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump({"turns": turns, "due": due}, handle)
        os.replace(temporary, path)
    except OSError:
        Path(temporary).unlink(missing_ok=True)
        raise


def _drop_stale_state(folder: Path) -> None:
    oldest = time.time() - STATE_MAX_AGE_SECONDS
    for path in folder.iterdir():
        try:
            if path.stat().st_mtime < oldest:
                path.unlink()
        except OSError:
            continue  # another session got there first, or it cannot be removed: nothing depends on it


def _reminder_due(session_id: str, paused: bool) -> bool:
    """Count this turn and say whether the reminder fires now. Raises when the count cannot be kept."""
    folder = _state_folder()
    # Hashed: the session id comes from the hook's input, and it must not choose a path.
    path = folder / f"{hashlib.sha256(session_id.encode()).hexdigest()}.json"
    state = _read_state(path)
    if state is None:
        _drop_stale_state(folder)
    turns, due = state or (0, FIRST_NUDGE_TURN)
    turns += 1
    fires = turns >= due and not paused
    if fires:
        due = _next_due(turns)
    _write_state(path, turns, due)  # before anything is printed: a count that cannot be kept never nudges
    return fires


def _session_folders(directory: Path) -> list[Path]:
    """The event's current folder, then the folder Claude Code launched the session from when that is another one."""
    folders = [directory]
    launched = os.environ.get("CLAUDE_PROJECT_DIR")
    if launched and Path(launched) != directory:
        folders.append(Path(launched))
    return folders


def _bound(folders: list[Path], find_binding, child_bindings) -> bool:
    """Whether a session folder has a usable binding in or above it, or the launch folder has one just below it."""
    if any(isinstance(find_binding(folder)[1], dict) for folder in folders):
        return True
    return bool(child_bindings(folders[-1]))  # the launch folder: the one session start read its bindings below


def main() -> int:
    # Imported here so that a failure to import is caught below, and without bytecode so that a hook that runs on
    # every turn leaves no cache folder inside the installed plugin.
    sys.dont_write_bytecode = True
    from session_start import (
        _child_bindings,
        _client_command,
        _find_binding,
        _learn_instruction,
        _read_event,
        _session,
        endpoint_from_file,
    )

    event = _read_event()
    if not isinstance(event, dict) or event.get("stop_hook_active"):
        return 0
    directory, session_id = _session(event)
    if not session_id:
        return 0
    folders = _session_folders(directory)
    if not _bound(folders, _find_binding, _child_bindings):
        return 0  # no binding, or one that names no project
    if shutil.which(_client_command()[0]) is None:
        return 0
    paused = bool(event.get("background_tasks") or event.get("session_crons"))
    if _reminder_due(session_id, paused):
        instruction = _learn_instruction(any(endpoint_from_file(folder) for folder in folders))
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "Stop",
                        "additionalContext": f"{REMINDER_LABEL} {instruction}",
                    }
                }
            )
        )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # a failing hook must never break the session, and this one has nothing worth saying
        sys.exit(0)
