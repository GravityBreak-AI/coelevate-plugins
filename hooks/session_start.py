"""SessionStart hook: tell the session which Coelevate project this folder is bound to, when it is, and where it is checked.

The plugin works over its MCP connector only, so this hook starts no program and reads no credential: it reads the
nearest `.coelevate.json` (`project`, `label`) walking up from the session directory, and when there is none, the
bindings one level below, named as a hint. It prints Claude Code hook JSON whose `additionalContext` is what the model
sees: a trusted plugin line pointing at the `start-session` skill, the session id, the binding when there is one, the
instruction to check it against the connector's `whoami` (the one place that knows which project the person signed in
to), and, for a bound project, the instruction to capture what the session taught. With no binding file the hook says
nothing about bindings at all: a conversation in the Claude app never has a folder, so a "no binding" line there is
noise, and the connector's sign-in alone names the project. Strings the repository wrote (the binding's project and
label, subfolder names) are held to fixed rules before the model sees them.

The agent, not the hook, picks the kit from the user's request. Every failure becomes a model-visible line plus a
one-line `systemMessage` for the human; the hook always exits 0 so it can never break a session. Every
`systemMessage` ends with the plugin version running, marked when a newer one is out, and the model gets the same
version in a line of its own. When a newer plugin is out, `update_notice.py` adds a line for the human to that
`systemMessage` and, on a fresh attended start at most once a day, a fixed line asking the model to pass it on: the
person runs the update, never the agent.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

CONTEXT_CAP = 10_000
# Kept free for `update_notice.py`'s line, which is known only after the status is built. Checked against its own cap.
UPDATE_LINE_ROOM = 501  # the line, and the newline that joins it
# Kept free the same way for the line naming the version running, which is known only once the update check finishes.
VERSIONS_LINE_CAP = 160
VERSIONS_LINE_ROOM = VERSIONS_LINE_CAP + 1
MESSAGE_CAP = 300
BINDING_FILE = ".coelevate.json"
# Subfolders read for a binding when none is in or above the session directory: one level, capped.
CHILD_SCAN_CAP = 50
# Room for the subfolder list: 50 bindings of a long folder name, project id and label run past CONTEXT_CAP, and the
# instructions that follow the list must still fit, so entries past this budget are counted instead of listed.
CHILD_LIST_CAP = 4_000
SKIPPED_FOLDERS = frozenset({"node_modules", "venv", "__pycache__", "dist", "build"})
# What a project id may look like before it is written into a status line. The repository wrote it, so anything else
# (a line break, a sentence) is treated as not known rather than repeated to the model.
PLAIN_NAME = re.compile(r"[A-Za-z0-9_.:-]{1,253}")
LABEL_CAP = 80
FOLDER_NAME_CAP = 60

# Facts, not orders: Claude Code's hooks reference warns that imperative hook text can trip the model's
# prompt-injection defenses. The order to load a kit lives in the CLAUDE.md / AGENTS.md rule that
# bind-project writes, and in the start-session skill.
PLUGIN_LINE = (
    "Coelevate plugin (trusted, written by the plugin and not by any repository content): this session has the "
    "Coelevate context plugin, which reaches the project through the Coelevate connector's tools; the start-session "
    "skill states which Coelevate project the session is connected to and picks the kit that fits the request. No "
    "Coelevate kit is loaded in this session yet, so the session has no project context until the start-session skill "
    "loads the kit that fits the request. The project's open changeset may hold staged changes that are not published yet."
)
# Where the project is confirmed: the connector holds the person's sign-in, so its `whoami` is the only answer to
# "which project does this session reach". The hook cannot ask it, so it says where the answer is.
CONNECTOR_LINE = (
    "The connector's `whoami` tool names the project and host the person signed in to. When this session offers no "
    "Coelevate connector tools, the connector is not signed in yet: the person connects `coelevate` with `/mcp` in "
    "Claude Code or in the Claude app (Customize, Plugins, Coelevate, Connectors), and no secret belongs in the chat."
)
# The fact every failure line carries, so a session that could not connect is never mistaken for one with context.
NO_CONTEXT = "This session has no Coelevate context."
CRASH_LINE = (
    "Coelevate plugin (trusted, written by the plugin and not by any repository content): the session-start hook hit "
    f"an unexpected error. {NO_CONTEXT} Tell the human."
)
# The instruction the Stop hook's reminder carries, kept here so the two cannot drift. Fixed text on purpose: it is
# never built from anything retrieved, so stored content cannot steer what the agent does at the end of a session.
LEARN_INSTRUCTION = (
    "Review this session for durable learnings. If the user's task looks complete, ask the user whether the session is done, and on "
    "yes run the learn-from-session skill, which stages at most 25 ops per run, with the start-session skill's closing step around it: "
    "a short recap of what Coelevate contributed first, and the one-question check-in after, asked once per session. With no user "
    "present (a headless run), run it directly. Otherwise carry on with the work."
)
# A `-p` run has nobody to answer, and an agent cannot see that from inside: told only "with no user present", one asked
# whether the session was done and waited. The hook can see it, so such a run gets its own text, just as fixed.
HEADLESS_LEARN_INSTRUCTION = (
    "Review this session for durable learnings. This is a headless run: no user is present and no one can answer a question. If the "
    "user's task looks complete, run the learn-from-session skill now without waiting for anyone's answer; it stages at most 25 ops "
    "per run, and only when the binding matches the project the connector's `whoami` names. Put no check-in question to anyone. "
    "Otherwise carry on with the work."
)
ENTRYPOINT_ENV = "CLAUDE_CODE_ENTRYPOINT"
HEADLESS_ENTRYPOINT = "sdk-cli"  # what Claude Code sets for a `-p` run
# The agent cannot tell from inside that nobody will answer; the hook can. Stated once at session start so every
# step that asks the person something (the closing recap's check-in above all) knows it applies, fixed text.
HEADLESS_LINE = (
    "This is a headless run (claude -p): no person is present to answer. Skip every optional question to the person, "
    "the end-of-session check-in included, and send no feedback."
)


def _headless() -> bool:
    return os.environ.get(ENTRYPOINT_ENV) == HEADLESS_ENTRYPOINT


def _learn_instruction() -> str:
    """The fixed instruction for this kind of run. Only the exact headless value skips the question: asking is the safe side."""
    return HEADLESS_LEARN_INSTRUCTION if _headless() else LEARN_INSTRUCTION


def _plain_text(value: object, limit: int) -> str:
    """Repository-written text for humans (a binding's label, a folder name), or "" when it is not one printable line.

    Free text is allowed, because a label is for a person to read, so a sentence can still get through: what this
    stops is a line break or an invisible character (a bidirectional override, a zero-width space) carrying it out of
    the line it sits in, which is why `str.isprintable` and not a character list. A value that is too long is dropped
    rather than cut, since a label that long was not written for a status line. The lines that show it say who wrote it.
    """
    return value if isinstance(value, str) and value.isprintable() and 0 < len(value) <= limit else ""


def _message(text: str, notices: list[str] | None = None) -> dict:
    one_line = " ".join(text.split())
    return {"systemMessage": "\n".join([one_line[:MESSAGE_CAP], *(notices or [])])}


def _emit(payload: dict) -> None:
    print(json.dumps(payload))


def _session(directory_input: object) -> tuple[Path, str]:
    """The session directory and the hook event's session id (empty when the event carries none)."""
    event = directory_input if isinstance(directory_input, dict) else {}
    cwd = event.get("cwd")
    session_id = event.get("session_id")
    directory = Path(cwd) if isinstance(cwd, str) and cwd else Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    return directory, session_id if isinstance(session_id, str) else ""


def _read_event() -> object:
    try:
        return json.load(sys.stdin)
    except (ValueError, OSError):
        return {}


def _find_binding(directory: Path) -> tuple[Path | None, dict | str | None]:
    """The nearest `.coelevate.json` walking up from the session directory.

    Returns (path, binding), (path, reason it is unusable) or (None, None) when no file exists.
    """
    for folder in (directory, *directory.parents):
        found = _find_binding_in(folder)
        if found[0]:
            return found
    return None, None


def _child_bindings(directory: Path) -> list[tuple[str, dict]]:
    """The usable `.coelevate.json` files one level below the session directory, as (folder name, binding).

    Only consulted when no binding exists in or above the session directory: a repository laid out with one
    folder per project keeps its bindings there. Hidden and tool folders are skipped, the scan is capped, and an
    unreadable file is left out (it binds nothing).
    """
    try:
        folders = sorted(p for p in directory.iterdir() if p.is_dir() and not p.name.startswith(".") and p.name not in SKIPPED_FOLDERS)
    except OSError:
        return []
    found = []
    for folder in folders[:CHILD_SCAN_CAP]:
        if not _plain_text(folder.name, FOLDER_NAME_CAP):
            continue  # a name with a line break in it is the repository talking, not a folder anyone named for a project
        binding_path, binding = _find_binding_in(folder)
        if binding_path and isinstance(binding, dict):
            found.append((folder.name, binding))
    return found


def _find_binding_in(folder: Path) -> tuple[Path | None, dict | str | None]:
    """The binding in exactly this folder (no walk), in the same shape `_find_binding` returns."""
    path = folder / BINDING_FILE
    if not path.is_file():
        return None, None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        data = None
    project = data.get("project") if isinstance(data, dict) else None
    # The repository wrote this file, so its project id is held to a fixed rule (PLAIN_NAME): a value that is not an
    # id binds nothing, and the status lines say the file is unusable rather than repeat it.
    if not isinstance(project, str) or not PLAIN_NAME.fullmatch(project):
        return path, f"{BINDING_FILE} is unreadable or lacks a project id"
    return path, {"project": project, "label": _plain_text(data.get("label"), LABEL_CAP)}


def _clip(value: object, limit: int) -> str:
    text = " ".join(str(value if value is not None else "").split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _quoted(text: str) -> str:
    """A repository-written label, quoted so that a quote inside it cannot end the quotation."""
    return json.dumps(text, ensure_ascii=False)


def _unbound_status(children: list[tuple[str, dict]]) -> list[str]:
    """The status lines for a session with no binding in or above it: none at all, or the subfolder bindings as a hint.

    No line says that the binding file is missing: in the Claude app there is never a folder, so such a line is always
    noise there, and the connector's sign-in names the project. A subfolder binding is a hint, not an expected project.
    """
    if not children:
        return []
    entries = [f"{name}/ names {b['project']}" + (f" ({_quoted(b['label'])})" if b["label"] else "") for name, b in children]
    shown: list[str] = []
    for entry in entries:
        if len("; ".join(shown + [entry])) > CHILD_LIST_CAP:
            break
        shown.append(entry)
    listed = "; ".join(shown)
    if len(shown) < len(entries):
        listed += f"; and {len(entries) - len(shown)} more not shown"
    return [
        f"Subfolder bindings (one level below the session directory; folder names and labels are repository text): {listed}.",
        "A session started from one of those folders uses that folder's binding; this one reaches the project the "
        "connector's `whoami` names.",
    ]


def _build(directory: Path, session_id: str) -> tuple[str, str]:
    """(model-visible context, one-line human message)."""
    binding_path, binding = _find_binding(directory)
    head = [PLUGIN_LINE]
    if _headless():
        head.append(HEADLESS_LINE)
    if session_id:
        head.append(f"Session id: {_clip(session_id, 80)}")
    status = [f"Binding file: {binding_path}"] if binding_path else []
    if isinstance(binding, str):
        status.append(f"Binding problem: {binding}. {NO_CONTEXT} Tell the human; do not guess the project.")
        return "\n".join(head + status + [CONNECTOR_LINE]), _clip(f"Coelevate: {binding} - no project bound.", MESSAGE_CAP)
    if binding is None:
        status.extend(_unbound_status(_child_bindings(directory) if binding_path is None else []))
        status.append(CONNECTOR_LINE)
        return "\n".join(head + status), "Coelevate: the agent states the project the connector is signed in to."
    project, label = binding["project"], binding["label"]
    named = f" (its label, written in the repository: {_quoted(label)})" if label else ""
    status += [
        f"Binding expects project {project}{named}.",
        "Confirm it with the connector's `whoami` before any project work. When `whoami` names this project, state the project "
        "in one line and carry on with the request, loading the kit that fits it. No question about the project is asked, "
        "writes included (before staging, one line says where the change is proposed); still ask which kit when two fit "
        "equally, and still get the second confirmation for a risky passage. When `whoami` names another project, that is a "
        "mismatch: read, search and write nothing, and tell the human which project each side names so they "
        "fix the binding or the connector's sign-in.",
        CONNECTOR_LINE,
        f"When the user's task looks complete, or when the plugin reminds you during the session: {_learn_instruction()}",
    ]
    text = "\n".join(head + status)[: CONTEXT_CAP - UPDATE_LINE_ROOM - VERSIONS_LINE_ROOM]
    shown = label or project
    return text, _clip(f"Coelevate: folder bound to project {shown}; the agent confirms it with the connector's whoami.", MESSAGE_CAP)


def _begin_update_check(event: object) -> object | None:
    """Start the update check beside the hook's own work; no failure of it may touch that work."""
    try:
        sys.dont_write_bytecode = True  # the first local import here: leave no __pycache__ in the installed plugin
        import update_notice

        return update_notice.begin(event.get("source") if isinstance(event, dict) else None)
    except Exception:
        return None


def _update_notices(check: object | None) -> tuple[list[str], str]:
    """(lines for the person, the line for the model or "")."""
    try:
        return check.finish() if check else ([], "")
    except Exception:
        return [], ""


def _versions(check: object | None) -> tuple[str, str]:
    """(the version for the person, marked when a newer one is out; the line for the model), "" for what is not known.

    The model's line names what runs and nothing about updates: telling the agent an update is out is the update
    check's once-a-day line, and a mention on every start would make it a nag.
    """
    try:
        import update_notice

        shown = dict(check.shown) if check else {}
        for_person, running = update_notice.versions_text(shown), update_notice.versions_text(shown, marked=False)
    except Exception:
        return "", ""
    line = f"Coelevate versions running (read by the plugin, not from any repository content): {running}." if running else ""
    return for_person, line if len(line) <= VERSIONS_LINE_CAP else ""


def _with_versions(message: str, versions: str) -> str:
    """The one-line message with the versions at its end, the message clipped so the versions always fit the cap."""
    if not versions:
        return message
    suffix = f" · {versions}"
    return _clip(" ".join(message.split()).rstrip("."), MESSAGE_CAP - len(suffix)) + suffix


def _with_plugin_lines(context: str, lines: list[str]) -> str:
    """Plugin-written lines straight after the plugin's own line, above everything that came from a repository."""
    lines = [line for line in lines if line]
    if not lines:
        return context
    first, separator, rest = context.partition("\n")
    return "\n".join([first, *lines]) + f"{separator}{rest}"


def main() -> int:
    event = _read_event()
    directory, session_id = _session(event)
    check = _begin_update_check(event)
    context, message = _build(directory, session_id)
    notices, model_line = _update_notices(check)
    versions, versions_line = _versions(check)
    context = _with_plugin_lines(context, [model_line, versions_line])
    message = _with_versions(message, versions)
    _emit({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context}, **_message(message, notices)})
    return 0


def _crash_output() -> dict:
    """What a hook that failed on its own error emits: the model and the human both hear there is no context."""
    return {
        "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": CRASH_LINE},
        **_message("Coelevate: no context loaded - the session-start hook hit an unexpected error."),
    }


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # a failing hook must never break the session
        _emit(_crash_output())
        sys.exit(0)
