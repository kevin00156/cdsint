# Product spec: cdsint

> This document describes what the finished thing looks like, not the order of
> construction and not a progress report.
> "How far along it is" is not written here: that is what `git log` and
> `CHANGELOG.md` answer, and progress written into a spec is always stale.
> Every rule lives only in the decision table of section 3; the other sections
> and the code comments cite the D numbers and do not repeat the content.
> The code comes from `kevin-cds-text-sync` (branch
> `fix/member-creation-parent-resolution`, commit 9aa9886). This repo only reads
> from it, never writes back.

---

## 0. In one sentence

**The `.st` text files on disk are the source of truth for a PLC project.
cdsint turns moving them in and out of the CODESYS-family IDEs, driving those
IDEs and verifying the result into something that can be called from outside.**

How the name splits: `cdsint` is the product, and it is also the name of the
settings file beside the project, `<project>.cdsint.json` (D9, D10).

The difference from upstream cds-text-sync 3.x and from the official CODESYS
MCP Server is the reason cdsint exists:

| | cdsint | upstream 3.x | official MCP Server |
|---|---|---|---|
| Source of truth | `.st` on disk | XML snapshot; text mode is optional | the project open in the IDE |
| Is the IDE usable outside a command's execution | yes | no, the daemon holds the main thread with `time.sleep` | yes |
| IDE-side dependencies | the IDE itself only | a separate Python 3.11 plus pywebview | paid subscription |
| Supported IDEs | stock SP17 to SP21, Lenze PLC Designer, Delta DIADesigner-AX | claims SP10 and above | stock SP22 and above |
| Runs with the IDE closed | yes, headless mode | no | no |

---

## 1. Who uses it, and how

Three scenarios. cdsint has to support all three, and on the same engine.

**Scenario A, an engineer's day.** The IDE has the project open, with VS Code
open beside it editing `.st`. After an edit, press "import" in the IDE's
Scripts menu, or type one line in a terminal. Between two commands the IDE is
fully usable.

**Scenario B, an AI agent's loop.** The agent has no way to see the IDE's
window; it can only read files and command output. It edits `.st`, runs compare
to see the differences, runs import to send them into the IDE, runs build to
get the error list, fixes, and goes again. Every dialog is answered by a
command-line flag; with no flag it reports "which flag is needed" instead of
hanging (D7).

**Scenario C, a pipeline.** The IDE is not open. `make` or CI starts a headless
IDE process, opens a copy of the project, imports, exports to verify, builds,
downloads to the test rig, and then confirms the rig is still holding what was
just put on it. Nobody is at the keyboard for the whole run.

---

## 2. Goals and non-goals

### Goals

1. The text on disk is the source of truth. A `.st` that exists on disk and not
   in the IDE gets created; if it cannot be created, report an error saying
   which file and why.
2. With the IDE open it can be driven from outside, and between commands the
   IDE is fully usable.
3. The IDE side needs only the IronPython 2.7 and standard library the IDE
   ships; nothing else gets installed.
4. Stock CODESYS 3.5 SP17 to SP21, Lenze PLC Designer 3.24 and 4.0, and Delta
   DIADesigner-AX 1.8 and 1.10 can all install it and run it.
5. With the IDE closed the same engine runs headless.
6. Every silent failure is a bug. An object not imported, a file not exported,
   a dialog nobody answered: each has to be reported by object name or file
   name (D13).
7. An action that changes the PLC needs explicit authorisation; the default is
   refusal (D8).

### Non-goals

- No rewrite of the sync engine. The GUID table, member creation, device
  renaming and pragmas inside it are knowledge beaten out of real projects;
  whoever rewrites it will not discover in the first week what they are
  missing.
- No static analysis, FSM diagrams, formatting, SVG conversion of
  visualisations, writing PLC variables, or watching single PLC values live.
  Upstream has them; cdsint does not chase them. Reading PLC variables has one
  form: `plc trace` records the variables a job names into a file, and reads
  each of them once beforehand only to check the name (6.8).
- No HTTP or MCP server in the first version. The CLI's `--json` is already
  machine-readable; wrapping it as MCP is a job outside the IDE, can be added
  any time, and does not touch the command hand-off protocol (D6).
- No online change unless the caller asks for it by name. `plc download` and
  `plc login --method download` are always full downloads; `plc login --method
  online_change` applies an online change only when the IDE says one can carry
  the difference, and one that cannot be made is a failure, never a quiet full
  download (6.12). Still not done: writing variables, forcing, reset (warm,
  cold, origin), source download, and `plc login`, `logout`, `run` and `stop`
  in the `--project` form, which logs out at the end of every run and so would
  leave nothing behind.
- No multi-user, no cross-network. The command directory sits under the local
  user's `%LOCALAPPDATA%`; whoever is logged in to this machine can issue
  commands.

---

## 3. Decisions taken

Each has a number, a decision and a reason. Other sections cite the number
only. How far along it is does not go here; that is what git log and
`CHANGELOG.md` answer.

**D1 Open a new repo `cdsint`; the code moves over from `kevin-cds-text-sync`,
no rewrite.**
Reason: the product changes name and the whole directory layout changes;
editing the old repo in place means moving every file anyway while still
minding the old paths. The new repo's git history starts at the moment of the
move; the old history stays in the source repo. The engine, the watcher and the
CLI move over as they are and get tidied afterwards, for the same reason as the
first non-goal: the knowledge in the engine came out of real projects. The last
"clean restart", the `cds/` skeleton, was written from scratch and was deleted
without a single acceptance box ticked.

**D2 One engine, one CLI namespace, the mode decided by flags.** `--target X`
goes through the watcher inside an open IDE; `--project P --install I` starts a
headless IDE. The two sets of flags are mutually exclusive, and argparse blocks
giving both with a mutually exclusive group.
Reason: the two scenarios exclude each other; CODESYS blocks a second process
from opening the same project file, so one command can never take both routes.
But the two do the same job, and giving them two vocabularies only lets the
subcommands each grow things that exist on one side only. No auto-detection,
because it would make the required flags depend on runtime state, and an
unexpected twenty-second IDE start is the hardest kind of surprise to track
down. Both halves (`cdsint/target.py`, and `cdsint/headless.py` with
`cds/ide/headless.py`) expose `run(steps)`, so `verify` is written once.

**D3 The IDE's Scripts menu has exactly three entries: export, import,
watcher. The body lives outside ScriptDir.**
Reason: the menu scans every `.py` under ScriptDir recursively; upstream
v2.9.0 found by experiment that even the hidden attribute does not escape it.

**D4 The IDE-side code is Python 2/3-compatible code that IronPython 2.7 can
run, standard library only. CPython 3 exists only outside the IDE.**
Reason: goal 3.

**D5 Waiting for commands inside the IDE uses a WinForms timer hung on the
IDE's message loop, and the script returns immediately. On the IDE side there
is no `time.sleep()`, no `system.delay()`, no threads, no
`execute_on_primary_thread`.** This is absolute; there is no "a background
thread that does not touch the API is fine" exception.
Reason: `system.delay()` does not service mouse and keyboard,
`execute_on_primary_thread` was removed in SP21, and the CODESYS API is not
thread-safe. One concurrency model for the whole IDE side is worth more than
one precisely worded exception. The timer design has been checked by a person
on ScriptEngine 4.0.0.0 and 4.2.0.0. The rule is guarded by
`tests/test_single_threaded_ide_side.py`: it parses every `.py` under
`engine/`, `cds/ide/` and `stub/`, plus the ones in `tools/` that get loaded
into the IDE (the criterion is whether the file imports `engine`, `cds` or
`tools/_root.py`). It looks at the two kinds of syntax node, calls and imports,
not at text, so a comment that mentions "thread" is not a false hit.

The one permitted exception is holding a `--noUI` process open with
`system.delay()`. With no window there is no screen to freeze, and with
nothing holding the process up the IDE exits the instant the script returns.
Every place that does it checks `system.ui_present` first and refuses when
there is a UI, so the exception cannot leave the situation that justifies it,
and every place is registered by file and by call in
`tests/test_single_threaded_ide_side.py`, so a third one goes red. There are
two: `park()` in `tools/headless_watch.py`, an acceptance tool that keeps a
headless watcher alive; and the wait of `plc trace` (6.8), which records for
`duration_s` seconds and has nothing to return to in between. That wait lives
in `cds/ide/`, the layer D12 gives the timer to, and the engine's recording
loop receives it as a function, so the loop itself has no waiting call in it
and CI runs it against a fake clock.

The watcher form of `plc trace` (6.8) needs no exception: its body returns
as soon as the trace has started, and the watcher looks at the recording
once a tick until it is done, so the wait is the timer's own.

**D6 Command hand-off is a file protocol; not a named pipe, not HTTP.** The
protocol spec is in `docs/WATCHER.md`.
Reason: the existing protocol has already run against real projects, and
IronPython and CPython both need only the standard library.

**D7 cdsint's own dialogs are answered by flags, never guessed. With no flag it
returns `needs_input`.** The IDE's own prompts are outside this rule: in
headless mode they go through `system.prompt_answers`, filled by
`--answer KEY=VALUE`; a prompt with no answer takes the IDE's default and its
key is written into the report.
Reason: scenario B rests on the agent not being able to see the window. For
the IDE's built-in prompts it is the IDE guessing, not cdsint, and the spec has
to state that boundary honestly rather than claim nothing is ever guessed. The
stand-in UI is in `cds/ide/silent.py`, shared by both forms. `--answer` exists
only in the `--project` form, and none of them has a default, because answering
Yes to `UpgradeProjectConfirmation` rewrites the project's storage format and an
older IDE can never open it again. Unanswered prompts print their key to stdout
through `LogMessageKeys`, and the message says which `--answer` to add.

One IDE prompt is answered by cdsint itself, with no flag:
`Strings.OverwriteExistingOnlineTrace`, answered OK by `plc trace` and by
nothing else. It asks whether to delete a trace of the same name already on the
controller, and `plc trace` downloads only its own `cdsint_trace` or the trace
the caller named with `--name` (6.8), so the trace being deleted is that
trace's own earlier download. Answering is not guessing for the caller; leaving it to a flag
would make every run after the first need the same `--answer` for no
information. The exception is by key and by command: the answer is set by the
trace step, not by `answer_prompts`, so no other command inherits it.

One IDE notice is logged instead of shown, in both forms: the OK-only box a
trace editor's CSV save ends in when the trace records a name the IDE's
symbols do not hold, a direct address such as `%QD3` among them. It has no
key and no choice, and in an interactive IDE it is modal, so a watcher run
stopped in it until someone pressed OK (`docs/trace-research.md` 18). Every
save of a trace's files by cdsint adds `LogSimplePrompts` to
`system.prompt_handling` for that save and puts the old value back after.
What the trace editor wrote to its own messages during the save, which names
each variable, is reported: in `notes` for `plc trace`, in the printed output
for `trace save`. The samples are recorded either way.

**D8 Only actions that touch the PLC are under permission control, in two
layers.** The `plc` list in the settings file decides whether this project
allows it; `-y` confirms this one call. The watcher refuses `plc connect`
outright, because it reads the controller through a connection of its own.
It downloads (`plc download`, 6.6), but only into an IDE that is logged out,
and logs out again afterwards. It does log the IDE's own active application in and out and start and stop it
(`plc login`, `logout`, `run`, `stop`, 6.12), and `plc trace` records through
that login (6.8). Each has a word in the list (6.5), and the ones that change
or move the controller (`--method`, `run`, `stop`) also need `-y`; a plain
`plc login` changes nothing on it.
Reason: an agent issuing a wrong command can now download straight to a PLC.
`export`, `import`, `compare` and `build` touch no hardware; putting them under
the permission list would only add a pre-check to every command in exchange
for a feature none of the three scenarios uses. This decision first said that
the watcher never logs in or out, since a login from the watcher takes the
online session away from the person at the IDE. The project owner reversed
that on 2026-10-21: an IDE an agent drives through cdsint is one almost nobody
is sitting at, and an agent that needs the application logged in (to record a
trace, to see the device online) or logged out (to change what only an offline
project can) used to stop and wait for a person to press Login or Logout.
That wait is what stalled the work. With no one at the IDE there is no session
to take, and the gates stay: the word, and `-y` for whatever changes the
controller. The refusal of `connect` stands, since a connection of its own
would still take a session. `download` was refused with it until the owner
reversed that on 2026-11-20: a deployment that ran `verify --project` and then
`plc download --project` started an IDE for each, half a minute apiece on top
of the work, when the project was already open in an IDE cdsint was
watching. The session it would take is handled by a rule rather than by the
refusal: a watcher download refuses an IDE that is logged in, whoever logged
it in, and leaves it logged out as it found it. The first layer used to be a project
property, which meant "someone decided this inside
the IDE"; after the settings moved to a text file (D10) that meaning no longer
holds, the first layer is just "the file says so", and the real gate is `-y`.

**D9 The product name is `cdsint`.** The same string is used for the pip
package, the Python package, the command, the `%LOCALAPPDATA%` directory, the
ScriptDir subfolder and the window title.
Reason: upstream has the same name and 93 stars, and the old README and
install scripts pointed at upstream. No hyphen, so the pip name, the import
name and the command name do not need two spellings. `cds-ide` would collide
with the IDE it drives, and every sentence of documentation would need one more
explanation.

**D10 Settings live in `<project>.cdsint.json` beside the project file, not in
the `.project`'s project properties.**
Reason: `.project` is a binary file that only an IDE process can open, so a
setting stored in it needs a live IDE before it can be changed, an agent needs
to start an IDE to read a setting, and every new project starts from zero. That
one fact grew four entry points (the Properties grid, the Settings window, the
`config` command, the first-export dialog) and three mechanisms that existed
only for it (a mandatory `--sync-dir`, the machine-name stamp, and the engine's
wrap-up after `config set`). A text file can be edited by any editor, no IDE
needed. It goes beside the project rather than inside the sync folder because
most of these settings are about this machine, not team policy, and because
only then can the sync folder itself be moved out, which lets the
project-property route be closed completely. The old `cds-sync-*` properties
are neither read nor migrated: no version has been released yet, the only key
without a default is the sync folder, and that one already has a dialog asking
for it. The schema is in `cds/core/settings.py`, one copy, shared by both
sides, testable in CI.

**D11 The four entry points return a result, and the stand-in UI reads the
return value to decide success or failure.**
Reason: the four `main()`s used to return `None` whether they succeeded or
failed, and the stand-in UI could only infer from whether `system.ui.warning`
and `error` had been called. That turned "warning may only be called at an
abort point" into a rule every future author has to remember, with
consequences far from the scene: someone writes one harmless warning halfway
through an export, and a successful export becomes exit 1. The return shape is
`result(ok, summary, **data)` from `engine/entry.py`; the stand-in UI reads
`ok`, and returning `None` counts as failure. `ok` means "this command finished
every object it was supposed to": if any one object cannot be classified,
created or exported, `ok` is False and the name is listed in `data` (D13); the
command still finishes the other objects instead of giving up part way.

**D12 Three layering rules, checked on resolved imports.** `cds/core` may not
import `system`, `projects`, `online` or `clr`. `cds/ide` may not import
`online` and may not import engine modules. The engine may not import
`cds/ide`.
Reason: `cds/core` has to be fully tested in CI. `cds/ide` does plumbing only:
the protocol endpoint, the timer, the stand-in UI, prompt answers, the status
window, and `projects.open` for headless mode. Walking the object tree and
touching the PLC are all in the engine. The dependency direction is `cds/ide`
driving the engine by entry-point name, never the reverse. The guard is
`tests/test_layering.py`, which reads the AST, not the text: grep would count
the comment in `cds/ide/silent.py` that says "no engine import here" as a hit,
and someone fooled once by a false hit will not believe the next real one. The
single exception is `silent.py` loading `engine.codesys_ui` by string name,
only to swap two dialog functions for stand-ins and back, calling nothing on
it; that `__import__` is registered in the test as one entry, and a second one
goes red.

**D13 No silently skipped objects.** Anything that cannot be classified,
created or imported has to be reported by name. When a run has objects it
could not handle, the export does not delete orphan files, because it cannot
tell which files belong to them.
Reason: goal 6. `engine/unhandled.py` is the register for one command; objects
that could not be handled are recorded there by name, and the three commands
`export`, `compare` and `import` write it into the return value's
`data.failed_objects` and set `ok` to False (D11). The catch point is the
"handle this one object" step of every loop, so one broken object does not
drag the whole run down. The moved-over code still has a batch of bare
`except:`; the count and the ratchet are in `tests/test_bare_excepts.py`, see
6.1.

**D14 Credentials never appear on the command line, in files or in the
report.** They are read from environment variables only.
Reason: reports end up in git or pasted into tickets. The variable names are
defined once, in `cds/core/credentials.py`. The `--project` form reads them in
the IDE (`engine/plc_link.py`); the watcher forms have the CLI read them
(below). Once the password is handed to `set_default_credentials` it never
appears in any string
again, while the user name does appear in the notes (who logged in is the
basis for reading the record afterwards). One test runs a full download and
then confirms the password is in none of the result record, stdout or
messages.

The watcher forms cannot read the caller's environment, only the IDE's, so the
exception is a narrow one, decided by the project owner on 2026-10-21. For
`plc login`, `logout`, `run`, `stop` and `plc trace` (not `trace --stop`, which
makes no online call), the CLI copies `CDS_DEV_USER` and `CDS_DEV_PASS` from
its own environment into the command file, and refuses the command before
sending anything (exit 2, 4.3) when either is unset or empty: an IDE without
valid credentials can stop on its Device User Logon dialog (research 17.5),
and nobody is at a watcher to close it. The owner decided that refusal in
the final review of the same day; the CLI asks for them for a controller
without user management too, and whether any values log in there is
unmeasured (research 17.14). A hand-written command file
without them fails before its first online call, saying so. The
watcher hands them to the IDE with the logon dialog switched off immediately
before every online call, and never reads the IDE's own environment. The
password appears in no result, note, stdout or log; the user name does appear
in the notes, as above. The watcher rewrites its claimed
`.running` file without them right after claiming (and does not run the
command if it cannot), and the CLI removes its command file whenever it stops
waiting, answered or not. Three cases leave the password on disk under
`%LOCALAPPDATA%`. A watcher killed
between the claim's rename and the rewrite leaves it until a later watcher
start-up prunes the instance, no sooner than `ABANDONED_AFTER_S` after the
claim; with no later start-up it stays. A rewrite and a release that both fail
leave it with the watcher alive and beating, which `prune_stale` spares, so it
stays as long as that watcher lives and goes when the watcher stops cleanly or,
if it dies, at a later start-up's prune. Under IronPython, which has no
`os.replace`, the rewrite renames the old file aside to `<id>.running.old`
before the new one goes in, then deletes it; a delete that is refused leaves
the password there, so the command is not run, its error names that file,
and it goes with the instance directory as above. The
`--project` form is unchanged, including that a user without a password is
handed over as it was.

**D15 The `.st` format and the pragma names do not change.** Changing them
means a major version. The format is defined in 4.5.
Reason: the git history of every existing project is in this format; this is
the compatibility floor.

**D16 No old and new route side by side.** Replace means delete.
Reason: PRINCIPLES.md keeps no dead code. That is how the last `cds/` skeleton
got cleared out.

**D17 A newer release is offered, never installed unasked.** Every command
run from a downloaded install says on stderr when a newer release is out, or
when an IDE's Scripts menu does not reach the install; `cdsint update` and
`cdsint link` act on it. Neither is done from any other command: linking
writes into another program's directory, and Delta's needs an elevated
shell, which an unrelated command would only fail on.
Reason: this tool drives PLC projects and controllers, and its behaviour
changing between two commands of one job, with nobody having asked, is worse
than it arriving a week late. The check is once a day and silent when it
fails, because factory machines are often offline and a courtesy must not
fail or slow the command it rides on. A clone never checks: it is updated
with git and usually sits ahead of the newest release.

---

## 4. What the user sees

### 4.1 IDE menu

Under `Tools > Scripting > Scripts` there are exactly three items (D3):

| Entry | What it does |
|---|---|
| `Project_export.py` | Writes the IDE project out as `.st`. On first run, if no sync folder is set, it goes through the setup flow first (6.7) |
| `Project_import.py` | Reads the `.st` back into the IDE, disk wins. Same setup flow first |
| `Project_watch.py` | Starts the watcher, and the script returns immediately; run it again to stop |

Compare, build, diagnostics, resource statistics and performance measurement
do not appear in the menu. Compare and build are called from the CLI. The rest
moved to `tools/`.

### 4.2 CLI

The command is `cdsint`, CPython 3.11 or later, standard library only,
installed as a console script through `pyproject.toml`. The package may not be
called `cli`; upstream v2.9.0 renamed it precisely because the top-level
package name `cli` collided with users' own directories.

Every command has two forms (D2). `--target X` finds the watcher in an open
IDE; `--project P --install I` starts a headless IDE. The two sets of flags are
mutually exclusive, and argparse blocks them directly. Two groups of
exceptions, each refused with its reason rather than left out: `plc connect`
has only the second form (D8), as does `plc test` (D5), and `plc login`, `plc
logout`, `plc run`, `plc stop`, `trace save` and `trace show` only the first
(6.12, 6.11).

| Command | `--target X` | `--project P --install I` | What it does |
|---|---|---|---|
| `installs` | n/a | n/a | list the IDEs on this machine, their profile names, and whether they need admin |
| `list` | n/a | n/a | list the IDEs that are listening. It asks "who is listening", not about one IDE, so it takes neither form |
| `update` | n/a | n/a | replace a body `irm/setup.ps1` downloaded with the newest release, checked against its published SHA-256 (8), then run the new body's own `link` (D17). Refuses on a clone and while any CODESYS-family IDE is running. Then, without `--json` and while an IDE runs, it names each IDE whose toolbar still holds the ScriptDir dropdown `link` could not swap, as `link` does |
| `version` | n/a | n/a | print `SCRIPT_VERSION`, the body's path and whether `irm/setup.ps1` put it there, and the Python and Windows versions. Never reaches the network; the daily reminder (D17) already says when a newer release is out. `cdsint --version` prints its first line |
| `link [--script-dir D]` | n/a | n/a | junction every IDE's `ScriptDir\cdsint`, and the `Script Commands` beside that ScriptDir, onto this body's `stub\` and write `stub\body.path` (5.3). A ScriptDir needing an elevated shell is skipped without one, and a real directory in the way is left alone; either makes it exit 1. Without `--script-dir` it then replaces, wherever a toolbar still holds the ScriptDir dropdown and no IDE runs, that dropdown with `toolbar`'s three buttons in its place, so an upgrade, whose `update` runs `link`, needs no command of its own; `--json` does not list those files, because `update` reads its output as menu rows. While an IDE runs it swaps nothing and, without `--json`, names each IDE whose toolbar still holds the dropdown and says to close the IDEs and run `link` again |
| `unlink [--script-dir D]` | n/a | n/a | remove every `ScriptDir\cdsint` and `Script Commands` junction that points at this body's `stub\`. A junction onto another body and a real directory are left alone. Exit 1 only when a junction of this body's is still there (an elevated shell was needed, or the removal failed); no IDE found is exit 0 |
| `toolbar` | n/a | n/a | put export, import and watch buttons on every IDE's toolbar, by adding the three script commands `link` provides (5.3) to its `.opt.tbar` and keeping the original as `.cdsint-backup`: in place of the ScriptDir dropdown earlier releases or the user put on any toolbar, or first on the first toolbar when there is none. Run by `irm/setup.ps1`, which ignores its exit code, and never by `update`, so a removed button stays removed (`link` swaps only the dropdown, see above): any one of the three already there counts as done. Changes nothing while any CODESYS-family IDE is running. An IDE without the scripting plug-in would ignore the items, and so would one whose commands are not linked; the first is skipped and reported and is not a failure, the second says to run `link`. Exit 1 when an IDE that could have the buttons is left without them (running, never opened, not linked, a file of an unknown shape) or none was found |
| `ping`, `status`, `stop` | yes | n/a | the watcher's lifecycle, not under permission control |
| `export [--delete-orphans]` | yes | yes | write the IDE project out as `.st` |
| `import -y` | yes | yes | read the `.st` back into the IDE, disk wins |
| `compare` | yes | yes | list the differences between the IDE and the disk |
| `discover` | yes | yes | name every object and the kind it counted as, and list the type GUIDs no kind recognises (`data.unknown`). Read-only, no permission needed |
| `build [--app NAME]` | yes | yes | compile, return the error list |
| `verify -y` | yes | yes | import, export, compare the disk for a diff, build, all in one run. It contains an import, so it needs `-y` like `import` does |
| `plc connect --gateway IP [--port N] [--gateway-name NAME]` | refused | yes | read-only: list files, pull `Application.crc`, compare with the value recorded at the last download |
| `plc download -y --gateway IP [--port N] [--gateway-name NAME]` | yes, with `--after COUNT`, and only into a logged-out IDE; its device node is aimed at `--gateway` | yes | full download, write the boot application, start, read the CRC back and record it; in the watcher, log out again (6.6) |
| `plc trace --gateway IP [--gateway-name NAME] [--name T] --job FILE` | n/a | yes | log in, record the variables the job names (or what trace `T` is set to record) into files, log out, without downloading the application (6.8) |
| `plc test --gateway IP [--gateway-name NAME] [--within S] [--junit FILE]` | refused (D5) | yes | log in, wait for the unit tests the program runs on the controller to say they are done, read the results back, log out; `--junit` writes them as JUnit XML (6.13) |
| `plc trace --name T --job FILE`, `plc trace --stop` | yes | n/a | record trace `T` through the login already open in that IDE; `--stop` ends that recording early (6.8, "In the watcher") |
| `plc login` | yes | refused | log the IDE's active application in only if nothing on the controller would change; otherwise change nothing, exit 1, and say what differs and which `--method` values would apply it (6.12) |
| `plc login -y --method download [--no-boot-app]` | yes | refused | log in with a full download, write the boot application, leave the application stopped (6.12) |
| `plc login -y --method online_change [--no-boot-app]` | yes | refused | log in applying the difference by online change, write the boot application, the application keeps the state it had (6.12) |
| `plc logout` | yes | refused | log the application out |
| `plc run -y`, `plc stop -y` | yes | refused | start or stop the application of the login the IDE holds, and read the state back |
| `trace list` | yes | yes | every trace object in the project, with its whole path, its task and what it records (6.11) |
| `trace job --name T [--out FILE]`, `trace apply -y --name T --job FILE [--folder F]` | yes | yes | a trace object's definition, out to a job file or in from one (6.11) |
| `trace save --name T --out PATH [--formats LIST]`, `trace show -y --name T --file FILE` | yes | refused | what a trace recorded in this IDE, written to files, or a saved trace loaded into trace `T` for a person to see (6.11) |

There is no `config` command. The settings are one text file beside the
project (4.4); the file is the interface, and validation is in the one
function that reads it, which every route passes through.

There is no `uninstall` command either. `irm/setup.ps1 -Uninstall` undoes
what `irm/setup.ps1` did: it runs the body's own `unlink`, as the install runs
its `link`, then removes the pip record if it names this body, then deletes
the body and the state files cdsint writes in `%LOCALAPPDATA%\cdsint`, by
name, and nothing else there. Each step runs only once the one before it
worked, and it refuses while any CODESYS-family IDE is running. The command
being removed is not the one doing the removing, so a removal that stops
halfway never leaves the user needing a command that may no longer run:
running the script again picks up where it stopped, and a file it could not
delete is named.

Shared flags: `--timeout SECONDS` (default 120, the ceiling for **one command
step**; the `--project` form derives the process deadline from it: launch
allowance + number of steps × timeout + shutdown allowance, so `verify`'s real
waiting ceiling is larger than the literal value), `--json`.
Only in the `--project` form: `--profile NAME`, `--report FILE`,
`--force-lock`, `--sync-dir D` (optional, semantics below),
`--answer KEY=VALUE` (repeatable, D7). `--answer` answers the IDE's own
prompts, and in the `--target` half there is a person sitting in front of the
IDE whose prompts those are, so it does not go in the shared row.

Two safety lines tied to "disk wins". `import` (on all three routes: the menu,
`--target`, `--project`) refuses when there is not a single `.st` in the sync
folder, because that is not the fact "there is nothing on disk"; it is a folder
nobody has exported to or a wrong path, and following the disk-wins rule from
there would empty the project.

On the same routes it refuses the whole import, before anything changes in the
IDE, when a file it would send still holds an unresolved git conflict: a line
starting `<<<<<<< ` followed later by one starting `>>>>>>> `. Taken as the
truth, those lines would become the object's code. The refusal names every
such file, in the message and in `data.conflicted`. Only both ends, each at
the start of its line, count: ST has no operator spelled that way, and a
`=======` row is an ordinary divider inside a comment.

`--sync-dir` means "use this folder for this run": it is an argument of the
command, travels into the IDE side by the same route as `-y`, and when the
engine sees it, it overrides `sync_folder` from the settings file and is never
written back to any file. Without it the settings file's value is used; with
neither, export and import return `needs_input`, the same as in the `--target`
form. It used to be mandatory, on the grounds that a copied `.project` carries
the original project's folder property; after the settings moved to the text
file beside the project (D10), a copy of the `.project` alone carries nothing,
and that reason is gone. The resolved sync folder is printed on the first line
of the output and written into the report as `sync_dir`; that field holds the
value that actually took effect on the IDE side, not what the flag said.

`-y` uniformly means "confirm that this step changes state"; `import`,
`verify`, `plc download`, `plc login --method`, `plc run`, `plc stop`,
`trace apply` and `trace show` share it. Without it the command prints what
this run would do, returns `needs_input`, exits 1, and changes nothing. There
is no `-N`, because leaving out `-y` already means "don't"; the other dialogs
with a safe default each have a named flag, and `--delete-orphans` answers
"delete the orphans".

Why `plc connect` refuses the `--target` form is in D8.

### 4.3 Exit codes and output

| Exit code | Meaning |
|---|---|
| 0 | done |
| 1 | the command failed, including `needs_input` for a missing flag |
| 2 | the command line itself is wrong: flags that do not go together, a flag the command requires is missing (any `--project` `plc` command without `--gateway`), an input the command requires is missing (a watcher `plc` command that makes an online call, with `CDS_DEV_USER` or `CDS_DEV_PASS` unset or empty, D14), or no single live IDE found |
| 3 | timed out |
| 4 | headless mode: no usable IDE for this project — the project is open in another process, `--install` matched no install (the message lists which are installed), or the IDE failed to start |
| 5 | permission refused: the `plc` list in the settings file does not hold this command |
| 6 | the watcher is taken: another caller's changing command is queued or running there, and a command that changes something is refused rather than queued behind it; nothing ran |

2 has several causes, all in one row because the caller's response is the
same: do not retry the same line, read the message first. 2 and 4 are two causes of "is there a live IDE
for this project", split because the difference is useful to an agent. `list`
is outside 2's scope: it asks "who is listening", and when nobody is it prints
one line, `--json` gives an empty array, exit 0, because an empty list is an
answer, not a failure. `needs_input` does not get its own row, because the
agent has to read `needs_input.arg` in the JSON anyway to know which flag to
add, and a separate code would not save that parse.

6 is the only code whose cure is the same line, later. Several agents drive
one IDE, and an import that waited its turn behind another agent's import ran
on the project that agent had just changed, with nobody told (owner decision,
2026-11-20). So in the `--target` form a command that changes something (in
the IDE, on the controller, or in the sync folder) is refused while another
caller's changing command is queued or running there; one that only reads (`ping`,
`status`, `compare`, `discover`, `trace list`, `trace job`, `trace save`) and
`plc trace --stop` still queue, and a read waiting there does not refuse a
change, since it changes nothing a change could land on. The message names the other command, since
when, and the pid and working directory of whoever sent it. How the check is
made atomic between CLIs is `cds/core/turns.py`.

The `--json` output keeps the structure of the existing result file: `ok`,
`command`, `elapsed_s`, `messages`, `stdout_tail`, `error`, `needs_input`,
`denied`, `data`, `changes` (the `--target` form's change count after the
command, `null` in the other form; docs/WATCHER.md 3). The `--project` form adds `ide` (which install was used),
`sync_dir` (this run's source of truth, the same value as at the top of the
report), `report_path`, `notes`.

`messages` is what the run said on its way past, `{"level", "text"}` each. A
run that worked ends the list with its one-line summary at level `info`: for a
call that had nothing to do ("already logged in; nothing was done") that line
is the only thing telling it from one that acted. A failed run's summary is its
`error` instead and is not repeated here.

`notes` is what the launcher has to say about "this run" rather than about
"the work": it cleared a lock file, it had to kill an IDE, the exit code did
not match what the script recorded. Only the `--project` form has it, because
only that half starts an IDE. It goes into the record and not only onto stderr
because the agent reads exactly this JSON, and "I cleared a lock file for you"
is something it has to hear. Every record of one run carries the same list, so
reading only one of them misses nothing.

`denied` is normally `null`; when the settings file blocks the command it is
`{"file", "key", "action"}`, and exit code 5 is decided from it. It is a
separate field from `needs_input` because the two ask the caller to do
different things: `needs_input` is "add a flag and run again", `denied` is
"add a word to the `plc` list in the settings file".

A plain `plc login` that refuses because the working copy differs from what
the controller holds is neither: it is an ordinary failure, exit 1, with
`data.methods` listing the `--method` values that would apply the difference
(6.12). It is not `needs_input` because `needs_input` means "add this flag and
run again", and a caller that does that by reflex would stop the machine with
`--method download`. Which method to use is a decision to bring back to a
person, not a missing flag.

### 4.4 Settings file

Settings live in a JSON file beside the project file, named after the project
(D10): next to `Line.project` is `Line.cdsint.json`. UTF-8, real JSON types:
booleans, integers, strings, lists. It is a separate file from the download
record `Line.cdsint-plc.json`, because a preference a person decided and a
record a machine left after a run have different lifetimes.

Only keys a person has decided appear in the file; a key that is not written
takes the default in the code, and that default exists in one place only. So
"what I chose" and "what it filled in" stay distinguishable, and changing a
default in the code means going back to no file. The file written after the
first export or import's folder dialog has exactly one key, `sync_folder`.

| Key | Type | Meaning | Default |
|---|---|---|---|
| `sync_folder` | string | the sync folder. A relative path (`./sync`, `..`, `../export`, `sync`) is relative to the directory holding the project file, never to the IDE's working directory; an absolute path (a drive, a UNC share) is used as written | none, asked on first run |
| `plc` | list of strings | PLC authorisation; only `connect`, `download`, `trace`, `login`, `online_change`, `run` and `stop` are recognised as elements, see 6.5 | empty list |
| `debug` | boolean | write `sync_metadata.json` and `*.log` only when on | false |
| `devices` | boolean | let `import` apply device settings and IO mappings (6.10) | false |
| `export_xml` | boolean | also save visualisations, alarms and text lists as XML | false |
| `backup_binary` | boolean | copy the `.project` into the sync folder on export | false |
| `safety_backup` | boolean | back the `.project` up before an import | true |
| `backup_name` | string | the backup file name | empty |
| `backup_retention_count` | integer | how many backups to keep | 10 |
| `save_after_import`, `save_after_export` | boolean | save after a sync | true |
| `auto_delete_orphans` | boolean | delete orphans on disk automatically on export (an orphan is defined in 6.1) | false |
| `trace_memory_mb` | integer | the most controller memory one `plc trace` may ask for, see 6.8 | 256 |

The one function that reads the file is the only validation: an unknown key, a
wrong type, an unrecognised word in `plc`, broken JSON, and the whole command
refuses, with every key and default from the table in 4.4 printed as they are
in the message. The file is edited by hand, so typos will happen, and a setting
that quietly does nothing is worse than an error.

There is no machine-name stamp and no tool-version stamp. The former is a
proxy for "is the folder on this machine", and only the dialog route ever
wrote it; the situation the latter wanted to guard against is ruled out by D15,
so it would only demand one more flag after every upgrade. The paths of the
`.st` files and the sync folder are, as before, unaffected by this file (4.5).

### 4.5 Disk format

The existing format is kept, not one byte changed (D15):

- One `.st` per object, the declaration and the implementation separated by
  `// === IMPLEMENTATION ===`.
- Code is Structured Text and nothing else. A POU, method or action is always
  an `.st`; one without a textual implementation, such as an abstract method,
  is its declaration and an empty implementation. A graphical body is not
  synced. Code as native XML, which versions before this rule wrote
  (`<Name>.method.xml`, `<Name>.pou_xml.xml`), is refused by name on import:
  the IDE answers it with a modal dialog asking which language to give the
  object, which no flag answers and which, answered, drops `ABSTRACT`.
- Paths follow the IDE tree; a POU's members go in a folder named after the
  POU, for example `Function Blocks/MC_BasicControl/MC_BasicControl.Main.st`.
- A name becomes a file or folder name a part at a time (a member's file is
  `<POU part>.<member part>.st`), and `engine/file_names.py` holds the rule
  both ways. Each of `< > : " / \ | ? *` becomes `_`, which does not come
  back. A part that, before its first dot, is a Windows device name (`CON`,
  `PRN`, `AUX`, `NUL`, `COM1`–`COM9`, `LPT1`–`LPT9`, any case) gets `_`
  after that name: `AUX` is `AUX_.st`, a folder `COM1` is `COM1_`. A new
  object made from disk loses that `_` again, and only that one: `MAIN_`
  stays `MAIN_`. Looking up the IDE object for a disk part compares the part
  with each object's file name, not its raw name; two objects whose names
  come out as one part are refused by name, never one picked.
- The `//% cds-text-sync.kind=<kind>` pragma is stamped only on kinds the
  keywords cannot express: persistent GVLs, parameter lists, actions,
  interface methods.
- Build attributes use `//% cds-text-sync.<attr>=true`: `exclude_from_build`,
  `link_always`, `external_implementation`, `enable_system_call`.
- The mapping of kinds to GUIDs is in `profiles/default.json`: `guid_aliases`
  (a list of GUIDs per kind, the first being the primary one used when
  creating an object), `legacy_kind_names`, `sync_direction`
  (`bidirectional`, `export_only`, `import_only`, `disabled`). How many kinds
  there are is decided by that file and not repeated here.
- An application's Library Manager is one `Library Manager.libraries` text
  file, not an `.st` (6.9).
- Each device under an EtherCAT master is one `<name>.device` text file of
  its settings and mappings (6.10).
- `sync_cache.json` is local state, gitignored. `sync_metadata.json` and
  `*.log` are written only with debug on.

---

## 5. Architecture

### 5.1 Four layers

```
IDE side (IronPython 2.7, standard library only)
  engine/   the sync engine and the bodies of the four entry points: classify,
            export, compare, import, backup, cache, build, online pre-check,
            PLC connection and download
  cds/ide/  the watcher, the stand-in UI, the message store, project info, the
            status window, the IDE side of the headless launcher
  stub      Project_export.py, Project_import.py, Project_watch.py

Runs on both sides (Python 2/3 compatible, standard library)
  cds/core/ the file protocol: directories, instance registration, commands
            and results

Outside the IDE (CPython 3.11 or later)
  cdsint/   the CLI, the CLI side of the headless launcher, IDE install
            detection, report interpretation
  tools/    the maintainer's instruments: call tree, cache doctor, perf probe,
            a few probes. How many there are and what each does is decided by
            tools/README.md and not repeated here
```

The boundaries between layers are the three rules of D12.

### 5.2 Data flow in the three scenarios

**Scenario A, the menu button**: the stub loads the engine, the engine calls
the IDE API directly, and a person answers the dialogs.

**Scenario B, the watcher**:

```
The CLI writes a command file
  The watcher's timer picks it up on its next tick, deletes the command file, then runs it
    The stand-in UI takes over system.ui and codesys_ui.ask_yes_no; a flag with an answer answers, no flag raises NeedsInput
    The engine runs, the same code as scenario A, and returns a result
  Writes the result file, heartbeat back to idle
The CLI reads the result file, deletes it, prints it
```

**Scenario C, headless**:

```
The CLI finds the IDE, infers the profile, checks the lock file, assembles the command line
  Starts <exe> --profile=… --noUI --runscript=<IDE-side launcher>
    The launcher opens the project with projects.open(), puts --sync-dir into every command's arguments as this run's override, and pre-fills prompt_answers
    Loads the engine and runs export/import/build; dialogs are answered by the stand-in UI from the flags
    Writes the report file, the script returns, the process exits
The CLI waits for the process or the timeout, reads the report, and judges whether stdout came back and whether the exit code can be trusted
```

The engine is the same in all three scenarios; the only difference is who
answers the dialogs.

### 5.3 Install layout

Split into body and stubs, as in upstream v2.9.0:

```
Body  %LOCALAPPDATA%\cdsint\body\        or any git clone
      engine\  cds\  cdsint\  profiles\  tools\  docs\ …

ScriptDir\cdsint\                       what the IDE scans; only the three stubs
      Project_export.py   hard-codes the body path, adds it to sys.path, calls the body
      Project_import.py
      Project_watch.py

Script Commands\                        beside ScriptDir; the same stub folder
      config.json         the toolbar buttons: name, icon, script, in command order
      icons\*.ico
```

The plug-in reads up to sixteen script commands from `Script Commands\config.json`
in the install's own directory and sixteen more in the other place it looks for
ScriptDir; each is a command a toolbar can show, with its own icon. The
ScriptDir dropdown's icon is fixed in the plug-in's DLL, which is why the
buttons are these commands. Linking the whole folder, rather than merging into
a `config.json` somebody else wrote, keeps each entry's position, and so the
command the toolbar names, fixed by the stub's own file.

The ScriptDir location differs across the three vendors; it is the easiest
trap at install time, and the installer has to work it out itself:

| IDE | ScriptEngine.plugin | Where it scans |
|---|---|---|
| stock 3.5.21 | 4.2.0.0 | `%LOCALAPPDATA%\CODESYS\ScriptDir` |
| Lenze 4.0 | 4.1.0.0 | `%LOCALAPPDATA%\PLCDesigner\ScriptDir` |
| Lenze 3.24 | 4.0.0.0 | `C:\ProgramData\PLCDesigner\ScriptDir` |
| Delta 1.8, 1.10 | 4.0.0.0 | `<install dir>\CODESYS\ScriptDir`, needs admin |

Development mode keeps the current NTFS junction, but the junction points at
the "stub folder", not the whole repo.

---

## 6. Component specs

### 6.1 Engine

The sync engine under `engine/`, plus the bodies of the four entry points.
What is required of it:

- **Dirty-file protection**. On export, if a `.st` on disk has been changed
  since the last sync and not yet imported, do not overwrite it; list it and
  report it as "pending import". The decision is in
  `ObjectManager._disk_moved_since_sync`; it is asked only after the two
  contents are known to differ, and what it asks is "are this file's mtime and
  size the same as what the last sync recorded". The same means the IDE side
  moved, so overwrite as before; different means the disk side moved, so leave
  it unwritten, the path goes into `data.pending_import`, and that run's `ok`
  is False. When the cache has no record of the file it does not block,
  because that is not "unchanged" but "unknown": the cache is local state and
  gitignored, and a fresh clone has not one entry. A command that only looks
  may not take that evidence away: `find_all_changes` keeps the old cache
  entry for objects that are "different" or "unreadable this run", because
  that entry describes "what the disk looked like at the last sync", which is
  exactly what this decision asks about. It used to write back only the ones
  it saw as identical, so any `compare`, `verify`, or unconfirmed `import`
  (the comparison runs before the confirmation dialog) would let the next
  export overwrite that edit outright.
- **Orphans are files the last sync left**. The same evidence decides what
  export may delete (`engine/orphan_sweep.py`): a file no object claims is an
  orphan only when the cache has an entry for it and its mtime and size still
  match that entry. Any other unclaimed file is a file written for import to
  create, or an edit made after its object went, so it is kept, goes into
  `data.pending_import`, and `ok` is False. With no cache, as in a fresh
  clone, nothing is an orphan and `--delete-orphans` deletes nothing.
- **One save backup per operation.**
- **Time spent waiting for a person to press a button is not counted in the
  elapsed time.**
- **No bare `except:` in newly written code.** The moved-over ones need not be
  cleared in one go, but fix them in any function you touch.
  `tests/test_bare_excepts.py` is the ratchet: new places are pinned at zero,
  each moved-over file gets one number, and it may only go down.
- **Dialogs only through `codesys_ui.ask_yes_no` and `system.ui.choose`**,
  because the stand-in UI intercepts only those two. A new dialog has to be
  registered in the stand-in UI's answer table first;
  `test_every_shared_title_has_an_answer_and_no_answer_is_stale` in
  `tests/test_silent.py` blocks unregistered ones, in both directions: a title
  missing from the answer table is red, and a title in it that nobody asks is
  red too. Both sides take the titles themselves from `cds/core/dialogs.py`,
  so the test compares against that table, not a hand-copied list.
- **The success/failure signal** goes through the return value (D11). Every
  `return` has to return a `result()`; message level no longer affects the
  verdict.

### 6.2 Watcher

The spec is in `docs/WATCHER.md`, not repeated here. The essentials:

- Instance directory `%LOCALAPPDATA%\cdsint\instances\<project stem>-<pid>\`;
  the registration file heartbeats every 2 seconds; a `busy` registration file
  is never cleaned up automatically.
- A command is deleted first, then run. An import that died halfway had better
  let the caller time out than run again.
- No two watchers in one IDE.
- There is a status window (`cds/ide/statusform.py`) showing what it is doing,
  how many it has done, and the last result. The window title is `cdsint`.

### 6.3 CLI

The package is called `cdsint`; its behaviour is the table in 4.2.
Structurally it is split into target resolution and result printing, the
headless launcher, IDE install detection, and the PLC subcommands, one module
each, none over 300 lines.

### 6.4 Headless launcher

The CLI side is `cdsint/headless.py`, the IDE side `cds/ide/headless.py`. The
behaviour was moved over from an earlier customer project's
`codesys-probe.ps1` and its Python version; both are retired, and this is the
only copy. The behaviours to keep, every one of them written after falling
into the hole:

| Behaviour | Why |
|---|---|
| List the installs: scan `Program Files` for `CODESYS *` and `Delta Industrial Automation\DIAStudio\DIADesigner-AX*`, and read the file names of `Profiles\*.profile.xml` as the profile names | `--noUI` without `--profile` exits straight away, and the right name has the shape "CODESYS V3.5 SP21 Patch 4", not the install directory's name |
| Check the registry `AppCompatFlags\Layers` for `RUNASADMIN` | An exe whose manifest says asInvoker can still be blocked by that flag, and the error message does not say who asked for it |
| More than one matching install: refuse, do not guess | This machine has five installed; a wrong guess silently probes an unrelated one |
| Check for the `.~u` lock file before starting, in both file-name shapes | Saves a twenty-second IDE start, and the message has a path a person can read |
| The project path travels in an environment variable, not in `--project` and not in `--scriptargs` | `--project` under `--noUI` does not actually open the project; `--scriptargs`'s quoting rules cannot take a Chinese path |
| The command line is assembled as a single string, not an array | PowerShell 5.1's array arguments re-quote and break `--profile="name with spaces"` |
| stdout and stderr are redirected to a file named after the report | A GUI-subsystem exe gives the shell no output; the file name follows the report so two parallel processes do not fight over the file |
| The default report is named after the project's full path (its name plus a short hash), the job file is a fresh temporary file deleted after the run, and a launch lock keyed the same way refuses a second run on the project while one runs; the lock is one the operating system holds on an open file, so it goes with its process and there is nothing stale to clear | Two checkouts of one project share a file name; and CODESYS's own `.~u` only appears once the IDE has the project open, so two runs started together both pass that check and then share a report |
| The IDE is put in a Windows job object that is killed when cdsint's handle to it closes | A launcher killed outright runs no clean-up code, and used to leave a `--noUI` IDE with no window holding the project's lock |
| On timeout, kill. Only an incomplete report (no `intended_exit`) counts as "a dialog hung"; a complete report is authoritative, and only "the script finished but the IDE did not exit in time" is noted. After the kill, wait until the process is really gone | A hang is ten times harder to diagnose than an error; and a complete report is evidence that a slow shutdown should not override |
| After a kill, clear only lock files that "did not exist before this run started" and that the killed IDE made — it writes its report, still without `intended_exit`, the moment the project is open, and a lock with no such report behind it is left — and write into `notes` that it did; a lock file that was there before the start (that is, `--force-lock` was used) is left alone, with the reason stated | `--force-lock` means "run anyway", not "that lock is mine". Clearing it could release a project another IDE really has open, and the next run has two IDEs on one project. The same holds when the process was not killed, and when it never opened the project, since then somebody else opened it meanwhile: the lock stays |
| A kill with no report behind it, or a Ctrl-C, of a run that included `plc download` says the controller may now be stopped or partly written | A full download stops the application before it writes; "a dialog, probably" is not all the reader needs when the machine may be standing still |
| The script writes the exit code it intends to use into the report, and the CLI compares it with the one actually received | Whether the exit code makes it back has to be verified; if it does not, read the report instead |
| `system.prompt_handling` turns on `LogMessageKeys`, so an unanswered prompt prints its key; `--answer KEY=VALUE` fills `prompt_answers` | Delta 1.10 opening a 1.8 project asks whether to upgrade, and the default answer is "don't open it". This is the exception D7 spells out |
| No close after opening | close asks whether to save, and nobody can answer under `--noUI` |

Known and unsolved: Delta 1.10 headless, the first `save()` after a project
has just had its storage format upgraded throws NullReferenceException. The
launcher prints one line and continues, without aborting.

The table's "the project path travels in an environment variable" lands as one
environment variable, `CDSINT_HEADLESS_JOB`, pointing at a JSON job file that
holds the project path, the command list and the `--answer` answers; the
reason is the same as that row's, and it also spares both sides from growing
one environment variable per new flag. The IDE side writes a JSON report when
done (and a first one without `intended_exit` the moment the project is open),
and the CLI side adds what only the outside knows: `stdout_reached`
(only counts when both markers were seen), `exit_code_actual` and
`exit_code_trusted`, `timed_out`.

### 6.5 Permissions

Where D8 lands.

**The `plc` list in the settings file** (4.4), its elements recognised as
exactly `connect`, `download`, `trace`, `test`, `login`, `online_change`,
`run` and `stop`, case-insensitive, empty by default. A `plc` command checks it before
running; if the command is not allowed it returns exit 5, and the refusal says
three things: where the file is, what the value is now, and what to add. A
misspelt word is not guessed into the right one; the function that reads the
file prints it as written and refuses the whole command (4.4).

There is one word per thing a project may allow, not one per command, so a
command is allowed by any one of the words `cds/ide/permit.py` `words_for`
gives it:

| Command | Allowed by |
|---|---|
| `plc connect`, `plc download`, `plc trace`, `plc test` | the word of the same name |
| `plc login` | `login` |
| `plc login --method download` | `download` |
| `plc login --method online_change` | `online_change` |
| `plc logout` | any of `login`, `download`, `online_change` |
| `plc run`, `plc stop` | `run`, `stop` |

A login by a method is the same act as that method's own command, so
`--method download` needs `download` and `--method online_change` needs
`online_change`; each command has its own word. `download` therefore widened:
it used to allow only the `--project` download, which always names
`--gateway`, and it now also allows the watcher's full download to whatever
controller the device node points at (owner, 2026-10-21; a second word for the
same act would be one more name to remember). Existing settings files keep
working unchanged. `logout` is allowed by any word that can log in, because a
list that lets an agent log in must let it log out, or the next `--method`
stalls on "log out first" until a person comes. When several words would do,
the refusal says "Add one of ..."; the result's `denied.action` is the first
of them.

**`-y`.** `plc download`, `plc login --method`, `plc run` and `plc stop` need
it. Without it the command prints what this run would do, returns
`needs_input`, exit 1, and nothing connects or changes; that is exactly the
same as `import` without `-y`. `plc connect`, `plc trace`, `plc test`, a plain `plc login`
and `plc logout` change nothing the caller would confirm. `-y` and
`--no-boot-app` on a plain `plc login` are accepted and ignored, because the
parser's tables key on the action, not on `--method`, and no table form says
"yes, only with a method". Exit 5 has one meaning only: "the list does not
allow it".

**`plc trace` does not need `-y`.** `-y` confirms a change of state, and a
trace run changes none the caller would have to confirm: it never downloads
the application, never starts or stops it, and never writes a variable (6.8).
What it does put on the controller is a trace: its own `cdsint_trace`, or
the one `--name` named, replacing that trace's earlier download. The `trace`
word in the list is the whole gate, in both forms.

The first layer used to carry the meaning "only a person inside the IDE can
write it"; that was the project-property era (D8). Now it is one key in a text
file, and whoever can write the file can write it. The real gate is `-y`, and
it is already there.

Every other command is outside permission control.

### 6.6 PLC connection and download

Moved from the probe, placed in the engine next to `codesys_online.py` (D12).
`connect` is offered only in the `--project` form (D8); `login`, `logout`,
`run` and `stop` only in the watcher (6.12), and `download` and `trace` in
both (6.8, and "In the watcher" below). `entry_plc.py` is the front for the `plc` commands, `plc_trip.py`
the steps of one run, `plc_link.py` the part that connects to the controller,
and `plc_crc.py` the verdict itself (pure bytes, paths and JSON; no IDE). The
download and trace commands add their own steps on top of the trip, in
`plc_download.py` and `plc_trace.py` (6.8); the watcher's session commands are
in `plc_session.py`, `plc_method.py` and `plc_power.py`, with the checks they
share with `plc trace` in `plc_keep.py` (6.12).

- `connect`: set `online.auth_fallback_modes` to `CredentialSourceKind.None`
  to switch off the credential dialog (on ScriptEngine 4.2.0.0 it is, by
  experiment, a writable property, not a method; only when the property does
  not exist does it fall back to calling `set_auth_fallback_modes`, and with
  neither it refuses to connect, because under `--noUI` a dialog that cannot
  be switched off is a hang, not a failure). Credentials come only from the
  environment variables `CDS_DEV_USER` and `CDS_DEV_PASS` (D14). List the
  gateways, `find_address_by_ip`, `set_gateway_and_ip_address` on the device
  node, `create_online_device` to connect, list `PlcLogic/<app>`, pull
  `<app>.crc` from it and take bytes 5 to 8, `<app>` being the name of the
  project's active application; a project without one is refused. Every bench
  so far had one called `Application`, so that is the only name this layout
  has been seen for, and the rest of this section says `Application.crc` for
  short. If there is a source archive, pull it back. Compile nothing.
- `download`: first pull the controller's current `Application.crc`, then
  `login(OnlineChangeOption.Never, False)` for a full download,
  `create_boot_application`, `start`, `logout`, then pull again. The two values
  must differ: every compile stamps a new four-byte identifier on every block
  of the boot application, so if the download really landed the value changes;
  unchanged means "no error reported but nothing was written", and the run
  counts as failed. If it landed, record the new value. The application's
  state is read after `start` and before `logout`, and anything but `run`
  fails the run even so: the record is still written, because the controller
  does hold this download, but a download that leaves the machine standing
  still has not done its job. An exception anywhere from the login on says
  the controller may now be stopped or partly written. A first pull that
  fails is "nothing loaded" only when a listing of `PlcLogic` works and does
  not name `<app>`, or the listing of `PlcLogic/<app>` works and does not
  name its `.crc`. When a listing names the `.crc` that could not be read, or
  a listing itself fails, nothing is sent: a download that writes nothing
  could not then be told from one that lands, and a listing that raised says
  no more about absence than the fetch before it, which most likely failed on
  the same dropped link. That `PlcLogic` itself is there on a controller with
  nothing loaded is an assumption of this rule, not yet seen on the bench.
- **What is compared.** The controller's current `Application.crc`, against
  the value this project left on this controller after its last completed
  download. The record is written to `<project>.cdsint-plc.json` beside the
  project file, one entry per controller, keyed `gateway/IP:port` by the
  gateway actually used, named with `--gateway-name` or not. So one working
  copy can serve two rigs at once without them overwriting each other, two
  identical rigs at one address behind two gateways included, and a gateway
  added to the profile later leaves the existing keys alone. Copy the
  project elsewhere and the record does not follow, which is right: it
  describes what this working copy has done. An entry under any other key is
  never read: a download without `--gateway` once filed its CRC under
  `project`, which names no controller, so a record holding only that answers
  `UNKNOWN` until one download to the named address writes a
  `gateway/IP:port` entry.
- **The locally built boot application is not compared.** That was the
  original approach, and on the rig two independent reasons for it were
  measured and both fail (2026-09-06, 3.5.21.40 / ScriptEngine 4.2.0.0). One:
  the `.app` on the controller is 2118764 bytes and the offline build is
  2098340, with 1.68 million bytes differing; the two files are simply not the
  same thing, and their CRCs cannot be equal. Two: the offline value is not a
  property of the source; it changes whenever the project is written to.
  Pointing the device at a gateway changes it, logging in changes it, setting
  one project property changes it, and every `--project` run sets
  `cds-sync-folder`, so two `plc connect` runs a minute apart built 128DBA21
  and 59B20109. It is stable only for "a working copy nobody has touched", and
  even a byte-identical copy at a different path differs, because it comes
  from the `.compileinfo` and `.bootinfo` the IDE keeps beside the project
  file.
- **`MATCH` therefore means something narrower than it originally did: "this
  controller is still holding what cdsint put on it from this project", not
  "the controller is running this source tree".** If the project changed and
  was not downloaded again, `connect` still returns `MATCH`, because the
  controller really has not changed. Whether the project agrees with the disk
  is answered by `compare` and `verify`, which read every object; that is the
  only way of asking that does not miss "changed but not saved". There is one
  road to a stronger claim: do a source download along with the download, and
  have `connect` pull the source archive back and compare it. That is a
  separate job, not done yet.
- **`plc trace` leans on `MATCH` harder than `connect` does**, and the gap in
  the previous point matters more there. A login with
  `OnlineChangeOption.Keep` does not notice a program that differs from the
  controller, so `MATCH` is the only thing standing between a trace and a
  reader who assumes the recorded variables mean what the working copy says
  they mean. It still does not say the working copy is unedited since the
  download. The name check in 6.8 narrows the gap for the traced variables, and
  only for those: a variable the controller does not have is refused by name,
  but a variable whose meaning changed in an undownloaded edit is not caught.
- The report of both commands has to contain the comparison result, `MATCH`
  or `DIFFERENT`; the pipeline uses it as the gate.

A few more things. Every `plc` command in the `--project` form needs
`--gateway` and exits 2 without it; the IDE side refuses it again before
anything is switched or connected. A project that finds its controller by
device name can reach the wrong one (two controllers can answer to one name;
`docs/trace-research.md` 7.2), and the IDE's "the address differs from the
project" prompt defaults to Yes. What the wrong controller
answers passes every check: a download to it passes its own read-back, since
that controller's CRC moves too; a connect to it answers `MATCH` if a download
went there; and a trace recorded from it looks exactly like a right one. So
the device node is always aimed at the address given, which changes that
setting in the open project; the project is never saved by a `plc` command.
`--port` defaults to 11740; `-y` on `connect` or `trace` is exit 2, since
neither has anything for it to confirm. The gateway the address is reached
through is the IDE profile's own, and `--gateway-name NAME` picks it; without
the flag a profile with one gateway uses that one, and a profile with more
refuses and lists them, since the first one listed is not a choice anybody
made and the same address behind another gateway can be another controller
(D7). A name the profile does not have is refused too, even beside a lone
gateway, because a flag that is quietly overruled aims at a controller nobody
asked for. A project with more than one device node is refused with the
names listed; there is no flag to pick one. The comparison has three answers, `MATCH`, `DIFFERENT` and `UNKNOWN`;
when either side cannot be obtained it is `UNKNOWN`; only `MATCH` exits 0,
because outside these two commands there is nothing like `verify` that turns
findings into a verdict, so the exit code itself has to be the verdict. The
files pulled back from the PLC are written to
`%TEMP%\cdsint\plc\<project>-<hash>\`, the hash being of the project file's
full path so that two working copies of one project never share it,
overwritten on every run of the same project and deleted before writing, so
that a call that wrote no file cannot have the previous run's answer read as
this run's. A file that cannot be deleted fails that fetch by name rather than
being left to be read.

**In the watcher** (`plc_download_watch.py`, owner decision 2026-11-20).
`plc download --target X -y --gateway IP --after COUNT` takes the same steps
and leaves the same things: a full download, the boot application, the
application started, the CRC read back and written to the same record entry,
since the controller is named from `--gateway` exactly as above. It differs
where the IDE is somebody's:

- The device node is aimed at `--gateway` as above, which changes the open
  project's device setting: the project is marked changed, a later save
  keeps it, and the result's notes say so. It was first meant to be checked
  rather than aimed, and the bench showed that nothing on the node can say
  where a login goes: `get_address()` kept a value an IP aim had overridden,
  `find_address_by_ip` answered every address and port with the node it had
  found before, and a node found by scanning (`3001.401F`) holds no IP at
  all. So the check could pass a wrong port, which is the one direction that
  downloads to the wrong controller; aiming is what the `--project` form
  already proves on the bench (owner decision, 2026-11-20).
- An IDE that is logged in is refused, whoever logged it in (a person, `plc
  login`, a `plc trace` recording, which the watcher refuses anyway), with
  "plc logout first"; cdsint never ends a login it did not make. The download
  logs out at the end, and the logout is read back (`data.logged_in` false),
  so the IDE is offline again as it was.
- `--after COUNT` is required: the change count `verify` reported
  (docs/WATCHER.md 3). Every caller of one watcher shares the project's sync
  folder, so nothing on disk can say whose content the IDE holds; the count
  can say that nobody's command has changed it since the verify. A stale
  count is refused before the body runs, naming the change that moved it.
- The device login comes from the caller's `CDS_DEV_USER`/`CDS_DEV_PASS`,
  forwarded and handed over before every online call, as for the session
  commands (6.12).

What cannot be seen is said rather than guessed: a change made by hand in the
IDE does not move the count, nor do unsaved edits there; an IDE whose own
thread is held (a build started by hand) does not answer, so the command times
out rather than being refused; and whether a dialog a person has open in that
IDE stops the watcher's ticks has not been measured.

### 6.7 Setup flow

Three routes to the settings, one per kind of user:

1. **First run.** When `Project_export.py` or `Project_import.py` starts and
   the settings file has no `sync_folder`, it opens a folder dialog. A chosen
   folder at or below the project file's directory is written as `./...`;
   anything else (another drive, outside the project) keeps the absolute path,
   because a relative path like `..\..\` holds only as long as the project
   does not move. It writes a settings file with the single key `sync_folder`,
   creates the directory, and writes `.gitattributes` and `.gitignore`. The
   confirmation message says the other settings and their defaults are in the
   settings table of docs/REFERENCE.md. No flag can answer this dialog, so unattended
   (the `--target` form, or the `--project` form without `--sync-dir`) it
   returns `needs_input`, and the message says which file and which key to
   write beside the project, or to run an export from the menu once.
2. **Changing it later.** Open the file and edit it. No `config` command and
   no Settings window, because those are a second editor for the same file,
   and every new key would need one more row.
3. **A different folder for this run.** `--sync-dir`, semantics in 4.2.

Gone: the machine-name mismatch dialog, the version mismatch dialog, and
`--force` (4.4 says why).

### 6.8 PLC trace

`cdsint plc trace --project P --install I --gateway IP [--port N] --job FILE`
records the variables a job file names, for as long as it says, from a
controller already holding this working copy's program, and writes the result
to files. Nobody has to be at the IDE and no dialog is left open. The
measurements behind every rule here are in `docs/trace-research.md`.

**One run, in order.** Each step that refuses stops the run there.

1. Refuse with exit 5 unless the `plc` list holds `trace` (6.5), and with
   exit 2 unless `--gateway` is given (6.6). Then refuse if the IDE cannot
   script traces, with the command that makes it able to (6.11).
2. Pull `Application.crc` and compare it with this working copy's record, as
   `connect` does (6.6). Anything but `MATCH` is exit 1, and the message
   points at `plc download -y`. Then check that the IDE will agree, because
   `MATCH` alone does not stop a `Keep` login from downloading: pull
   `Application.app` and compare the 32 bytes after its application name
   (the code and data identities the controller logs for every download)
   with the `<project>.<device>.<application>.<guid>.bootinfo_guids` file the
   IDE wrote beside the project on the download. The IDE decides what the
   controller runs from that file and the `.compileinfo` beside it; when they
   are missing, measured on the bench, a `Keep` login downloads the whole
   application without asking. A missing `.bootinfo_guids` or `.compileinfo`,
   more than one candidate, an `.app` header in a layout cdsint does not
   recognise, or identities that differ, is exit 1 pointing at
   `plc download -y`. This also catches a working copy downloaded to two
   controllers: the record is per controller, those files are not.
   Last, refuse if the application's `is_uptodate` is false: the working
   copy's code, IO mapping, device settings or libraries differ from that
   download, and a `Keep` login applies such a difference itself, by online
   change or by full download, without asking (measured on the bench,
   `docs/ethercat-research.md` 5.2). An IDE without `is_uptodate` is refused
   too. It needs no build, and the trace object of step 3 does not change
   it, which is why it is asked before that object exists.
3. Open the project. With `--name T`, reach trace `T` wherever it sits in
   the project tree, read what it is set to record, and check that with the
   job's run as one whole job ("Naming a trace", below). Without it, refuse
   if the project already has an object named `cdsint_trace` anywhere; it is
   not renamed around, because the overwrite prompt in D7 is only safe to
   answer while that name is cdsint's alone. Create `cdsint_trace` under the
   application, in memory only, and set its variables, task, resolution,
   sampling rate and, when the job has them, its trigger or record
   condition. Either way, refuse if the trace plug-in lacks the private
   member that sets the buffers (below). The buffers are set after step 5,
   once the variables' types are known.
4. Log in with `OnlineChangeOption.Keep`. `Keep` puts on the controller
   whatever the working copy has that it lacks; after step 2 that is nothing,
   so the application is not downloaded and not changed. A refusal because another
   client is already logged in to the controller says exactly that, not
   "project differs", so nobody downloads for nothing.
5. Read every variable once with the online session's `read_value()`. Each
   one that fails is listed by name in `data.failed_objects` (D13), and the run
   stops without downloading the trace. The IDE and the build check none of
   these names; the controller is the only thing that does, and `start()`
   failing on a bad name names nothing. The types read here size the
   controller's ring, which is checked against `trace_memory_mb` now, before
   anything reaches the controller ("The controller's memory", below). A
   member of an enumeration reads back as `Type.MEMBER`, which names no base
   type, so the trace's configuration is saved here too, with an editor of
   its own, and each variable's class and size are read from it
   ("Enumerations", below).
6. Refuse if the application is not running. Starting it is a change to the
   controller's state the caller did not ask for.
7. Download the trace (the trace editor's own download, not an application
   download; D7 covers its overwrite prompt), start it, wait `duration_s`
   (D5 says how the wait is allowed), stop it, and save each requested format.
8. Log out. The project is never saved (and, as in every headless run, never
   closed, 6.4), so the project file is never written and the trace object
   never reaches disk.
9. Check completeness from the saved samples and write the report.

**Naming a trace.** `--name T` records a trace object the project already
has, as it is set: what to record is then `T`'s, and the job holds only the
run (`duration_s`, `out`, `formats`, `min_complete`, `max_gap_periods`). A
job with `--name` that names `task`, `variables`, `resolution`,
`every_n_cycles`, `trigger` or `record_condition` is refused at the parser
(exit 2), pointing at `trace apply` (6.11), because two answers to "what to
record" have no rule for which one wins. A variable switched off in the IDE
is not recorded, and the run's notes name it. Nothing is created and the
project is not saved; the buffers set on `T` (below) stay as they were set,
and the report says what they were. Two traces of one name are refused, as
in 6.11.

**In the watcher.** `cdsint plc trace --target X --name T --job FILE` records
trace `T` through the login that IDE already holds, a person's or one `plc
login` made (6.12), and answers when the recording is done. It never logs in
or out itself, so its steps are fewer than the ones above:

1. Refuse with exit 5 unless the `plc` list holds `trace`. `--gateway`,
   `--port` and `--gateway-name` are refused at the parser: the login
   already chose the controller, a person's or one `plc login` made.
   `--name` is required: CODESYS adds no object to an application that is
   logged in, so the trace has to exist.
2. Reach `T` and merge its definition with the job, as above.
3. Refuse unless the application is logged in, saying to run `plc login`;
   refuse if `T` is already recording, started by hand, since taking it over would end
   that recording and lose what it held.
4. Read every variable, check the types and `trace_memory_mb`, refuse if the
   application is not running (saying to run `plc run -y`), and set the
   buffers, as in steps 5 and 6. Each online call here is preceded by the
   credentials hand-over of 6.12.
5. Report, without refusing, whether the working copy is up to date
   (`uptodate`). The controller's CRC is not read: that takes a device
   connection of cdsint's own, and closing it can end the person's session,
   so `crc` is `UNKNOWN` and the notes say why.
6. Download the trace and start it. The steps up to here run inside one
   nested script run, which the online calls need from the watcher's timer
   (`docs/trace-research.md` 15.2). Then the body returns, and the watcher
   looks at the recording once a tick (D5): when `duration_s` is up, or the
   trace has stopped by itself (its trigger is done, or the person logged
   out, pressed stop, or lost the connection), it stops the trace if it is
   still going, waits for it to stop (the editor's `stop()` returns early,
   research 15.3), saves, judges, and answers the caller. A trace that
   stopped before `duration_s` without a trigger fails, saying so, with
   what it held saved.

While it records, the watcher answers only `plc trace --stop`, `ping` and
`status`, and refuses anything else saying until when; its registration's
state is `recording` (`docs/WATCHER.md`). `plc trace --stop --target X`
ends the recording early: the report carries
`"stopped_early": {"after_s": ..., "why": "plc trace --stop"}`, and
completeness is judged against the time it actually recorded, since samples
the caller chose not to wait for are not missing. Closing the watcher from
the IDE finishes the recording the same way, with `why` "the watcher was
stopped", and the caller is answered. A recording whose poll throws is
stopped and saved as far as either still works, since what it holds
outlives the login (research 15.5), and fails saying what was thrown.
`trace show` refuses a trace that is recording, as `plc trace` does.
`--stop` in the `--project` form is refused at the parser. The CLI waits
`--timeout` plus `duration_s` for the answer.

**The buffers.** The controller keeps a ring of samples that the IDE empties
whenever its main thread is free: every 80 to 180 ms on an idle machine, and
not at all while the IDE is held up, which on a busy machine was measured at
13 s in one stretch. Whatever the ring cannot hold until the IDE comes back is
lost. So the ring holds the whole recording (the expected sample count of
`duration_s`), and so does the IDE's own per-variable buffer, doubled; then no
stall shorter than the recording loses anything. Neither is a job field. The
script API exposes neither buffer; they are set through the private
`PerformWithWriteableCopy` of the trace plug-in's script object. Before it is
used, its presence is checked, and an IDE without it is refused rather than
left to record with 100 entries, because a trace that silently loses 70% of its
samples is the failure this command exists to prevent. Every non-public
member cdsint depends on is in `engine/ide_private.py`; section 7 records
which IDEs have each.

**The controller's memory.** The runtime allocates the whole ring when the
trace is downloaded and keeps it until the next `plc trace` replaces it, and
it does not refuse a ring it cannot hold: measured on CODESYS Control for
Linux SL, it kept allocating until the operating system killed it, stopping
the application. So the command bounds the ring itself. Its cost is estimated
as entries × (12 + the size of each variable; 12 because the bench measured 22.5 bytes an entry for 12 bytes of values), the sizes coming from the types
`read_value()` reports (step 5); a variable whose type has no known size is
refused by name.

**Enumerations.** A member's literal names its type but not the base type
that sizes it, and the type may be a library's, which has no declaration in
the project. The trace's configuration, saved before the download, gives
every variable the class and size the IDE is about to send; for a member of
an enumeration the class is looked up among the twelve base types an
enumeration may have (CODESYS: `INT` when none is written) and has to agree
with that type's size, or the variable is refused by name, as an
enumeration whose base type is not known. The editor that saves it is not
the one that downloads: an editor keeps the buffer sizes it was opened with,
and one opened before the buffers are set downloads the default ring. The
saved files hold an enumeration's numbers, not its members' names. An
enumeration is neither a `trigger` nor a `record_condition`. An estimate over the settings file's `trace_memory_mb` (4.4)
refuses the run before the trace is downloaded, naming the estimate, the limit
and the key. The default is small on purpose: cdsint does not know the
controller, and a limit too high for it stops a machine, while one too low
only asks for a line in the settings file.

**The job file.** JSON; an unknown key, a missing required key or a wrong type
refuses the run before any IDE starts.

| Field | Type | Required | Meaning |
|---|---|---|---|
| `task` | string | yes | the IEC task to sample in; it must be cyclic, since completeness is measured against its period |
| `variables` | list of strings | yes | paths as `read_value()` takes them (`PRG_X.var`, `GVL.var`), no application prefix |
| `duration_s` | number | yes | how long to record, in seconds; at most a day, since the controller's ring holds the whole recording and a longer job is a sparse sampling or a typo |
| `out` | string | yes | output path without extension, relative to the working directory; existing files are overwritten |
| `formats` | list of strings | no, `["trace", "csv"]` | any of `trace`, `csv`, `txt` |
| `resolution` | `"us"` or `"ms"` | no, `"us"` | timestamp unit in the files |
| `every_n_cycles` | integer | no, 1 | sample every Nth cycle |
| `min_complete` | number | no, 0.99 | completeness below which the run fails |
| `max_gap_periods` | integer | no, 20 | a gap longer than this many sampling periods fails the run |
| `trigger` | object | no | start keeping samples around an event instead of for a fixed time; below |
| `record_condition` | string | no | a BOOL variable; a sample is recorded only in the cycles where it is TRUE; below |

**`trigger`** has four keys, all required: `variable` (a path, as in
`variables`, of a numeric type), `edge` (`"rising"`, `"falling"` or `"both"`),
`level` (a number, converted by the IDE to the variable's type) and
`post_samples` (an integer of at least 1). The trace records from its start,
fires when `variable` crosses `level` on `edge`, keeps `post_samples` more
samples, and stops by itself. `duration_s` becomes the longest the run waits
for that: a trace that has not stopped by then is a run whose trigger never
came, exit 1, with whatever was recorded still written. Without a trigger
the opposite holds: a trace that is no longer running when `duration_s` ends
stopped early, which its timestamps cannot show, and that is exit 1 too. A BOOL trigger
variable is refused: how the IDE takes a boolean level is not known
(docs/trace-research.md 4), and only a rising edge on a counter has been
measured.

**`record_condition`** is the path of one BOOL variable. An expression is
refused by the IDE at `start()` without saying why, so it is refused here
first: the condition is read in step 5 like every variable, and anything that
does not read back as a BOOL is refused by name. With a condition the samples
are no longer one per cycle, so completeness cannot be judged from them:
`complete` is `null` in the report, `min_complete` and `max_gap_periods` may
not be given, and the run's verdict is only that it recorded and saved.
Nothing is lost for the reason completeness exists to catch, because the
controller's ring holds the whole recording ("The buffers", above).

`trigger` and `record_condition` together are refused: they were only
measured apart.

**Completeness.** Per variable, over the span the samples cover: the number
of samples against the number the sampling period (task period × `every_n_cycles`)
says that span should hold. Every interval longer than 1.5 periods is listed as
a gap. A run below `min_complete` or with a gap over `max_gap_periods` exits
1, and its files are still written, because the samples it did get are the
evidence for why. Since the controller's ring holds the whole recording, a
stalled IDE cannot cause a gap any more; what is left is the controller
itself not running cycles, which the bench showed with a per-cycle counter
that stepped by exactly one across every gap. That is worth failing on,
because a controller skipping cycles is a fact about the machine the reader
of a trace needs, and on a realtime controller it is rare. The message says
so, and names the two ways on: loosen the job's limits where skipped cycles
are expected (a soft PLC in a VM), or look at the task's cycle time and the
controller's load where they are not. Lengthening the task's cycle is not
suggested by default: it changes the control program, not the recording.

**Exit codes** keep the meanings of 4.3: 0 recorded and within the job's
limits; 1 anything else that ran (no `MATCH`, another client logged in, a
name that does not resolve, application not running, incomplete samples,
`needs_input`); 2 bad command line, including a missing `--gateway`; 3 timed
out; 4 no usable IDE; 5 `trace` not in the `plc` list. `--timeout` is the
ceiling for the trace step excluding `duration_s`, which is added to it,
in both forms.

**Report `data`.**

```json
{
  "action": "trace",
  "controller": "Gateway-1/127.0.0.1:11741",
  "crc": "MATCH",
  "task": "MainTask",
  "period_us": 4000,
  "resolution": "us",
  "duration_s": 3.0,
  "buffer": {"controller_entries": 750, "controller_bytes": 18000,
             "ide_per_variable": 1500},
  "files": {"trace": "out.trace", "csv": "out.csv"},
  "variables": [
    {"name": "PRG_X.var", "type": "INT", "samples": 745, "expected": 745,
     "complete": 1.0, "gaps": [], "longest_interval": 4210}
  ],
  "complete": true,
  "failed_objects": [],
  "why": null,
  "trace": "cdsint_trace",
  "uptodate": true,
  "stopped_early": null
}
```

`gaps` are `[from, to]` pairs and `longest_interval` a single interval, both
in the file's timestamp unit, which `resolution` names. `type` is the type
`read_value()` reported, or for a member of an enumeration its base type. A run with a `trigger` also carries `"trigger":
{"reached": true}` (or `false`), from the editor's own trigger state; its
samples are continuous, so completeness is judged as for any other run.
`trace` is the trace object that recorded: `cdsint_trace`, or the one
`--name` named. `uptodate` is the application's `is_uptodate`, which the
`--project` form gates on (step 2) and the watcher only reports.
`stopped_early` is set only in the watcher, by `--stop` or by the watcher
closing.

**Where the code lives** (D12). Everything that talks to the IDE or the
controller is in `engine/`, next to the other `plc` modules. Reading the saved
samples and judging completeness is plain Python on a file, in `cds/core/`, so
CI tests it without an IDE.

### 6.9 Library Manager

An agent changes which libraries an application uses by editing one text
file, and `import` applies it. The measurements behind every rule here are in
`docs/library-manager-research.md`.

**Not native XML.** Importing the Library Manager's native XML merges: it
adds and restores references and never removes one, so a file cannot say
"drop this library". The XML also carries a timestamp and a hash table whose
order changes by itself. The kind therefore leaves `XML_KINDS`, is written
and read as text built from the script API, and its `sync_direction` becomes
`bidirectional`. `export_xml` does not gate it. An old
`Library Manager.library_manager.xml` in a sync folder is an orphan after the
first export when the sync cache recorded it (6.1); without that record it is
kept and listed as waiting for import, and has to be deleted by hand.

**The file.** Beside where the XML was, one per application:
`.../Plc Logic/Application/Library Manager.libraries`, UTF-8, one entry per
line, sorted by kind and then name, `#` starts a comment:

```
library      Util, 3.5.19.0 (System)                        qualified_only
library      CAA Memory, * (CAA Technical Workgroup)        qualified_only namespace=MEM
placeholder  MyUtil = Util, 3.5.14.0 (System)
redirect     Standard = Standard, 3.5.18.0 (System)
# system     SM3_Basic = SM3_Basic, 4.20.0.0 (CODESYS)      resolved by SoftMotion profile 4.20.1.0
```

- `library NAME, VERSION (COMPANY)`: a plain reference. `VERSION` is exactly
  what the IDE writes: a version, `*`, or a partial wildcard such as `1.*`.
- `placeholder NAME = DEFAULT`: a placeholder the user added, with its default
  resolution.
- `redirect NAME = FIXED`: a placeholder pinned with `set_redirection`.
- Options after a `library` line: `qualified_only`, `optional`,
  `hide_when_referenced`, `publish_symbols`, `namespace=X`. Each is written
  only when set (a namespace only when it differs from the library's own
  name), and applied as written.
- `# system` lines: references with `system_library` set, or resolved by a
  device, a SoftMotion profile, licensing or Essentials. They belong to the
  devices, not the user; export writes them as comments so a reader sees the
  whole list, and import never applies them.

The file is what `export` renders from the API, so two exports of an unchanged
application are identical, and compare parses both sides into entries and
compares those, so spacing and comments are not differences.

**Import.** In this order, for each application whose file differs:

1. Parse the file. A line that does not parse is a failure by line number,
   and nothing in that application is changed.
2. Diff by name against the IDE's references. References are matched by
   name, never by `id`, which changes every session.
3. Remove what the file no longer has, never a system reference. Add what it
   has that the IDE does not, set redirections and options.
4. After each `add_library`, read the reference's `managed_library`. A
   reference that does not resolve (4.2.0.0 accepts a library or version
   that is not installed without a word, and the build ignores it) is removed
   again and is a failure naming the line. On 4.0.0.0 the add itself raises,
   and that is the same failure.
5. Read every reference back and compare with the file. Anything not as
   written, including a placeholder that resolved to another version than
   its default, is in `data.failed_objects` by application and line (D13).

A `.libraries` file with no Library Manager beside it in the IDE is a failure
by path; import does not create a Library Manager. A Library Manager with no
file is left alone on import and never deleted: the object is the
application's, and an absent file means "not synchronised yet", not "empty".

Installing libraries into a repository is not part of import. It changes the
machine and every open project that uses the library, and is left out until
somebody asks for it as a command of its own.

**Build.** After a library changes, `build()` can say "application is up to
date, 0 errors" for code it did not compile; only `clean()` then `build()` is
an answer. So `build` (and `verify`'s build step) hashes the application's
library list, rendered as above, and compares it with the hash recorded at
that application's last build in `<project>.cdsint-build.json` beside the
project. Different, or no record, means `clean()` first, and the new hash is
recorded then. An import that changed an application's Library Manager
drops that application's record, because the record knows only cdsint's own
builds: a person who built another list in the IDE, followed by an import
that puts the recorded list back, would otherwise leave the digests equal
and the IDE compiled for the other list. The record is local state like
`sync_cache.json`.

**Where the code lives** (D12). Rendering, parsing and diffing the file is
plain Python in `cds/core/`, tested in CI. Reading and changing references is
an engine manager, `engine/managers_library.py`.

### 6.10 Device settings

An agent changes an EtherCAT master's or slave's settings (cycle time, DC,
station addresses, startup SDO values, PDO entries, a SoftMotion axis's
scaling), a controller's built-in IO settings, and the variables mapped to
their channels by editing one text file per device, and `import` applies it
when the project allows it. The measurements behind every rule here are in
`docs/ethercat-research.md`.

**Not native XML.** Importing a device's native XML over the existing tree
adds a renamed copy with new GUIDs and every IO mapping doubled; a single
slave does not import at all; and on DIADesigner-AX a deleted master is
rebuilt at once from the network topology with every slave renamed. The
script API changes one value at a time on both IDEs, with the same parameter
identifiers. So `device` and `device_module` stay `disabled` for the object
sync, and the devices below are handled by a pass of their own, through the
API.

**Which devices.** Every device whose identification has type 64 (an EtherCAT
master), and every device below one: slaves, their modules, and the
SoftMotion axes under drives. Outside a master, every device with at least
one mappable IO channel of its own, such as DIADesigner-AX's `BuiltIn_DIO`
and `BuiltIn_Pulse_Encoder` under the controller's `BuiltIn` folder. It is
the channel that decides, not the name or the model: on an AX-8 the
controller, `BuiltIn`, `BuiltIn_DIO` and `BuiltIn_Pulse_Encoder` all identify
as `4102|16f7 0412`, and only the last two have channels (research 12). The
AX-8 controller itself has none, so its run mode, FTP and network settings
are in no file; a controller that did have a channel of its own would get
one. Nothing else about the device tree is touched. A device outside a master
whose parameters cannot be read is named in `failed_objects`, which also
keeps the export from deleting its file as an orphan (D13). A sync folder
exported before this rule has no file for a built-in IO device; the next
export writes it, and until then import leaves that device alone, as it does
any device with no file.

**The file.** One per device, laid out like the tree:
`.../<PLC device>/EtherCAT_2.device`, `.../EtherCAT_2/X5_7SEtherCAT_1.device`,
`.../EtherCAT_2/X5_7SEtherCAT_1/Axis_1.device`. A node below a master that
is not a device, such as the `Port 1` connector a modular coupler's modules
hang under, is a folder with no file: `.../Slave_1/Port 1/Slave_2.device`.
UTF-8, `#` starts a comment:

```
device  65|766_0001000000000001|Revision=16#00000001
c1/1074855936 = 0                      # Physical Address of the Slave
c1/1610743808 = 'x 1'                  # DC sync0 factor
c1/1627394048/Value = 6                # Op mode / Value
map c1/33554435 = Application.GVL_Axis.aDriveErrorCodes[1]   # Error Code, %IW5
# map c1/33554436 =                    # Torque Actual Value, %IW6
```

- `device TYPE|ID|VERSION`: the identification the device must have. It is
  never applied: a device whose identification differs is refused by path,
  because changing it (`update()`) removed the SoftMotion axis under a drive
  and moved 11766 channel addresses.
- A value line: the connector (`c<id>`, or `dev` for device parameters), the
  parameter identifier, and for a sub-element its identifier after `/`, then
  the value exactly as the API reads it. Only leaves (elements with no
  sub-elements) with `ReadWrite` offline access are written, and never one
  inside a channel: a channel's value is the process image, and the sample
  project has 12296 channels and bits. Nor is a slave's DC sync0 or sync1
  cycle time: the plug-in makes it the master's `MasterCycleTime` times the
  slave's sync factor whatever is written, and a master cycle change reaches
  every slave by itself (research 4.2); a file that names one is refused for
  that key. The factor is written. Everything else follows from the written
  values or is the IDE's.
- A `map` line: a channel with a variable mapped. A mappable channel with no
  `map` line has no variable. Export writes each channel with no variable as
  a commented-out `map` line carrying its name and address, so the file names
  every channel there is to map: mapping one is deleting the `# ` and typing
  the variable. It is a comment, not an empty `map` line, so it is never read
  and older files without these lines mean the same.
- Comments carry the parameter's visible name and a channel's IEC address,
  for the reader; they are never read back.

**Import**, when the settings file allows it (below):

1. Parse the file. A line that does not parse changes nothing on that device
   and is a failure by line number.
2. The device at that path must exist with the identification in the file,
   or the file is a failure by path. Import never creates, removes, updates
   or moves a device; a device with no file is left alone.
3. Read every parameter of the device once, then write only the values and
   mappings that differ. Reading first also avoids the first write after
   opening a project failing half way (research 8.1). A changed PDO
   assignment goes first, and not as a value (below).
4. Read everything back. A value not as written is a failure naming the
   device and the key. So is a channel list that does not match the assigned
   PDOs (below).
5. When any device changed, the result says so in `data.devices_changed`, and
   `data.full_download` carries the IDE's own judgement: true when
   `is_online_change_possible` is false after the change, which it was for a
   changed cycle, startup SDO or station address (research 5.1). A full
   download stops the application; this is the caller's warning before any
   `plc` command.

**PDO assignment.** Which PDOs a slave sends is each PDO's `Sm` line (`-1` is
unassigned). The IDE lays the process image out from the slave's channel
list, and writing `Sm` and the sync manager's `length` as values leaves that
list as it was: the build is clean and every slave behind this one reads the
wrong bytes (GitHub #16). So when a file changes an `Sm`:

- It is assigned through the EtherCAT plug-in's own save, which the script API
  does not offer (`engine/ide_private.py`, research 13). It rebuilds the
  channel list, renumbers the channel keys, keeps each variable on its PDO
  entry, and computes the sync manager and FMMU lengths and the channel
  counts. Addresses of the slaves behind follow on the save or the build.
- The file's other values come next, except the ones the rebuild computed,
  then its mappings. A line that disagrees with a computed value is a failure
  naming both numbers. A file with a `map` line still numbered for the old
  list writes no mapping, and names each such line.
- Refused before anything is written, the project unchanged: a file whose
  sync manager length is not the size of the PDOs it assigns, an entry `Size`
  changed in the same file, a mandatory PDO unassigned, a sync manager that
  does not exist, a device whose list did not match its PDOs before, a device
  without channels or sync managers of its own (a modular drive, or its
  module), and an IDE whose plug-in has no such save. The message says when
  the change is to be made on the Process Data page instead.

A file that changes no `Sm` but would leave the list not matching, such as an
entry's `Size`, is refused the same way.

**The check.** After any device file is applied, for each connector with
channels: the bits of the assigned PDOs' entries equal the bits of the
channels, in each direction, and each sync manager's length is its PDOs'
size. Otherwise the device is in `failed_objects`, also when it was already
so before the import. A connector with PDOs and no channel is not compared:
a modular drive's module carries the channels. A device whose file changes
nothing is not checked.

**Permission.** A new settings key, `devices` (boolean, default `false`).
Without it, export and compare work as usual and import applies nothing to a
device: each device whose file differs is a failure by path saying that
`devices` is off. Device settings do not touch the controller, but most of
them turn the next download into a full one, and a full download stops the
machine; the key is the project saying that is acceptable.

**Cost.** Reading a device's parameters is one pass over them; the sample
project's 81 devices, 46354 values, take 4 to 8 seconds, which export,
compare and import each pay once.

**Where the code lives** (D12). The file format, parsing and diffing are
plain Python in `cds/core/`. Reading and writing a device is an engine
module, and one pass per command (export, compare, import) is added beside
the object sync, not inside it.

### 6.11 Trace objects and their data

`cdsint trace list|job|apply|save|show` says which traces the project has,
and moves what a trace records, and what it recorded, between the project
and files. None of the five touches a controller, so none is under the `plc`
list (D8). The measurements behind
every rule here are in `docs/trace-research.md` 15.

| Action | What it does | Forms | Confirms |
|---|---|---|---|
| `trace list` | every trace object: its whole path and what it records | both | no |
| `trace job --name T [--out FILE]` | the trace's definition as a job file | both | no |
| `trace apply --name T --job FILE [--folder F]` | make trace `T` record the job file's definition, creating it if there is none, in folder `F` if given | both | `-y` |
| `trace save --name T --out PATH [--formats LIST]` | write what `T` recorded in this IDE, and judge it | `--target` | no |
| `trace show --name T --file FILE` | load a saved trace into `T` for a person to see | `--target` | `-y` |

**The definition is a job without its run.** A trace object holds what to
record (`task`, `variables`, `resolution`, `every_n_cycles`, `trigger`,
`record_condition`), not for how long or where to write, so `trace job`
writes a job file with no `duration_s` and no `out`. Add those two and it is
a `plc trace` job (6.8). `trace apply` takes either: a full job's run fields
are checked like any other and then dropped. A variable switched off in the
IDE is not part of what the trace records, so `job` leaves it out and names
it in `data.left_out`; `data.usable` says whether `plc trace` would take the
definition as it stands.

**The IDE has to be able to script traces.** All five, and `plc trace`, work
through the script driver of the CODESYS Trace package, and an IDE built on
CODESYS can ship without it (`docs/trace-research.md` 16). So each checks
for it first, before the project or a controller is touched, and an IDE
without it is refused with two commands: the CODESYS Installer's
`APInstaller.CLI.exe` line that downloads the package, and the line that
installs it into that IDE with its own `PackageManagerCLI.exe` and its
profile. cdsint runs neither: the install changes the IDE for every project
opened in it, which is the person's to decide.

**Apply replaces, and never doubles a name.** An existing trace loses its
variables, trigger and condition before the definition goes in, since
anything left would be recorded beside it. A name that belongs to something
else (a folder, a POU) is refused with what it is, and so are two traces of
one name, which `--name` cannot tell apart. While the application is logged
in, CODESYS adds no object to it, so a new trace is refused then, saying so;
an existing one is changed while logged in. `-y` answers apply's question the
way it answers import's. Apply saves the project, as import does: the
`--project` form would otherwise change nothing that outlives the run. A
save that fails makes the run not ok, with the change still in the open
IDE.

**Apply places a new trace, and moves none.** Without `--folder` a new trace
goes under the application. `--folder F` puts it in folder `F`, found by
name anywhere in the active application; a missing folder is refused rather
than made, since a typo would otherwise become a folder, and so are two
folders of one name, a name that is not a folder, an empty name and a path
(`F` is a folder's name, the last part of the path `trace list` prints). A
folder of that name in another application, such as an old project's
sub-application, is refused too: a trace moved there belongs to that
application, which does not have the task the trace was made with. The
script API's `trace.create` takes only an application (handed a folder it
makes nothing, `docs/trace-research.md` 15.12), so the trace is made there,
moved, and then configured through what `create` returned, which still
reaches it after the move (15.13). An existing trace is changed where it
is: with `--folder` naming a folder it is not in, apply is refused, because
leaving it where it is would let the caller believe it was moved.

**List names what is there.** `trace list` reports every trace object in
the project, wherever it sits, as `data.traces` rows of `name`, `path` (from
the top of the project tree), its definition as `trace job` writes it
(`task`, `variables` switched on, `resolution`, `every_n_cycles`, and
`trigger` or `record_condition` when set), `left_out` and `unread`. A trace
whose settings cannot be read is still listed, with `unread` saying why,
since its name and place need no private member. An object in the project
that will not say what it is might be a trace, so the list is then not ok
and `failed_objects` names it (D11, D13). It changes nothing and opens no
editor.

**Data lives in the IDE that recorded it.** An IDE the `--project` form
starts has recorded nothing, and nobody sees what is loaded into it, so
`save` and `show` have only the `--target` form; the CLI refuses the other at
the parser (exit 2) and the launcher refuses it again.

**Save reports, it does not judge.** The files are written, then the CSV is
judged as `plc trace` judges its own (6.8 "Completeness"), with the job's
default limits, and the verdict goes in `data.variables`, `data.complete` and
`data.why`. The exit code says only whether the files were written: nobody
chose this trace's buffers, and one left at the IDE's default keeps only its
last few thousand samples, which is worth reading and not worth failing on. A
trace that holds no samples says so instead of blaming the controller.

**Show loads into a trace the caller names.** Loading a file replaces the
target's definition with the file's, so the caller names the target with
`--name` and confirms with `-y`, as for apply. It never creates one: CODESYS
adds no object while logged in, which is when a person most wants to look,
and a name that is not a trace is refused as for `job`. The project is not
saved. What was loaded is read from the editor, not from the trace's
settings, which on the bench still named the old variables straight after
the load.

**The private members** (6.8 "The buffers" says why each is checked before
use and refused by name when missing): `ScriptTraceObject.CreateScriptTraceObject`
reaches a trace somebody made in the IDE, for `list` (every trace),
`job`, `apply` on an existing trace, `save`, `show` and `plc trace --name`;
a trace `apply` creates is configured through what `trace.create`
returned, `--folder` or not; the
trace editor's `_view` holds the editor whose `LoadTrace` is the Trace menu's
"Load Trace...", for `show`. Both are in `engine/ide_private.py`.

### 6.12 Logging in and out, running and stopping, from the watcher

`cdsint plc login`, `logout`, `run` and `stop`, with `--target X`. An agent
asked to record a trace or change what only an online (or only an offline)
project can change needs the application logged in or out, and nobody is at
the IDE to press the button; D8 says why this is allowed. The design is
`docs/superpowers/specs/2026-10-21-watcher-online-design.md`, the bench
measurements behind every rule are `docs/trace-research.md` section 17, and
the steps are `engine/plc_session.py` (a login and a logout),
`engine/plc_method.py` (`--method`) and `engine/plc_power.py` (`run`, `stop`),
listed in `engine/entry_plc.py`.

| Command | `plc` word | `-y` | What it does |
|---|---|---|---|
| `plc login` | `login` | no | log in only if nothing on the controller changes; otherwise change nothing, exit 1 |
| `plc login --method download` | `download` | yes | log in with a full download, write the boot application, leave the application stopped |
| `plc login --method online_change` | `online_change` | yes | log in applying the difference by online change, write the boot application, keep the application's state |
| `plc logout` | any of `login`, `download`, `online_change` | no | log out |
| `plc run`, `plc stop` | `run`, `stop` | yes | start or stop the application |

**What they act on.** The IDE's active application, logged in to wherever the
project's device node points, as the IDE's Login button does. `--gateway`,
`--port` and `--gateway-name` are exit 2: the device node chooses, and cdsint
does not aim it anywhere else. The result names the address the device node
points at, read from the node's gateway and address and not decoded; when the
node will not say, the notes say so. If the IDE asks "the address differs from
the one stored in the project", the command has no answer for it. No case
produced that prompt, so what follows is unmeasured (research 17.11). It
would not fail the way an unanswered prompt does under `--project` (D7): only
that form sets `system.prompt_handling` for a whole run (the watcher sets it
around a trace file's save only), and in an interactive IDE the prompt
is a modal window, so the command would stop in it until someone closes it. `--project` refuses all four at
the parser (exit 2): that form logs out at the end of every run, so a login, a
run or a stop there would outlive nothing.

**One run, and what it reports.** Each command is a list of steps run inside
one nested script run, because the watcher calls from a timer tick
(`docs/trace-research.md` 15.2). A step goes on, fails the command, or ends it
early with success (already logged in, already in the asked state). Every
state the result claims is read back from the application after the action,
and a call that returned without an error but reads back otherwise fails
the command, saying what it read. `data` carries `logged_in`, `state`,
`address`, `changed` (`nothing`, `download` or `online_change`),
`boot_application`, `uptodate`, `online_change_possible` and `methods`. A
failure once there is a session still reads back whether it is logged in.
While a recording is held the watcher answers only `plc trace --stop`, `ping`
and `status` (6.8), so none of these can end a recording.

**Credentials and the logon dialog.** A login, a device connection or a
boot-application write that meets missing or stale credentials waits on the
IDE's "Device User Logon" dialog with no bound, and `--timeout` only expires
while the IDE stays stuck (research 17.5, 17.8). So immediately before every
online call, the credentials the command carried are handed to the IDE with the
dialog switched off: creating the online application, the identity check's
device connection, login, logout, the boot application, start and stop, and in
the watcher's `plc trace` each variable read, the trace download and the
start. Held credentials went stale across a runtime restart and a project
reopen (17.5), which is why once is not enough. The credentials come from the
CLI's environment and nowhere else (D14); the IDE's own environment is never
read. The CLI refuses these commands without both (D14, exit 2), and a
hand-written command file without them fails before its first online call,
saying so.

**`plc login`, no method.** A `Keep` login applies any difference between the
working copy and the controller by itself, without asking (research 12.1;
`docs/ethercat-research.md` 5.2), so a plain login makes sure there is none
before it logs in, and changes nothing on the controller:

1. Refuse with exit 5 unless the list holds `login` (6.5).
2. Already logged in: success, saying so, nothing done.
3. The application's `is_uptodate` must be true. False means the working
   copy's code, IO mapping, device settings or libraries differ from the IDE's
   record of the last download, or the download files are missing (research
   17.3); a missing or non-boolean answer is refused too, since it cannot
   promise anything. This is read from the project, before any login.
4. The controller must hold that download: its `Application.app` header is
   compared with the copy's `.bootinfo_guids`, as 6.8 step 2 does, over a
   device connection of cdsint's own, which is safe here because nobody is
   logged in (research 17.4). `is_uptodate` alone misses a controller someone
   else downloaded to, and one holding no application, and `Keep` downloads
   to either without a prompt.
5. Log in with `OnlineChangeOption.Keep`, which now has nothing to apply, and
   read the state back. A login refused because another client is already
   logged in to the controller says that, not "project differs".

A refusal in step 3 or 4 is exit 1 and an ordinary failure (4.3), with the
reason, "nothing was done", and `data.methods`: `download` always, and
`online_change` too when the failure is step 3 and `is_online_change_possible`
is true. `data.methods` is set only for those cases: a controller that did not
answer, or whose file would not come while its listing still names the
application, may hold exactly this download, and a download is not the cure.
A missing or non-boolean `is_uptodate` is refused without `data.methods`, since
it says nothing about which method would work.

**`plc login --method download`.** Asks `-y` before anything connects. Already
logged in: exit 1, "log out first"; a login state that will not read is
refused too, saying so, for both methods. It logs in with
`OnlineChangeOption.Never`, `delete_foreign_apps` false, as the `--project`
download does, and downloads even when nothing differs, since the caller asked
for one. Unless `--no-boot-app` it then writes the boot application, so a
restarted controller comes back running what the agent last put there. The
application is left stopped and its state is read back and reported; the
command does not demand `stop` of it, since a true report beats failing a
download that landed. `plc run -y` starts it. It does not start it itself,
which is where it parts from `plc download`.

**`plc login --method online_change`.** Asks `-y` first; already logged in is
exit 1, "log out first". Before any login it refuses, with
`data.methods` `download` and nothing touched, when the IDE does not say
`is_online_change_possible`. It runs the identity check of step 4 above, since
`Force` onto a controller holding another program or none is unmeasured
(research 17.11). It logs in with
`OnlineChangeOption.Force`. `Try` falls back to a full download when an online
change is not possible; `Force` refuses instead, but with a bare "Login
failed" that names no reason and after logging in and out again, which is why
`is_online_change_possible` is read first (research 17.2). So an online change
never becomes a download here, and nothing falls back from one method to the
other. With nothing different it is a plain login with `Keep`, the measured
no-change login (research 17.4, 17.13; `Force` on that state is unmeasured),
reports `changed` as `nothing` and writes no boot application. Otherwise the boot application is
written unless `--no-boot-app`. The application's state is read back and
reported, as every command here does; it is not compared with a state from
before the login, because a session not yet logged in has none to give (it
read `none` for a running application, research 17.13). That an online change
keeps the state is research 17.7's measurement, not a check this command makes.

A boot application that fails to write after a login that worked fails the
command, saying so and that a restart of the controller brings back what it
held before, and the result still reports the session as it is. A login that
raised during a download says the controller may now be stopped or partly
written; one during an online change says it did not complete and that it never
falls back to a full download.

**The CRC record** (`<project>.cdsint-plc.json`, 6.6). A download or an online
change moves the controller's `Application.crc`, so an entry recording the old
value no longer describes it, and the record must never say `MATCH` for a
controller holding something else. The record's keys come from `--gateway`,
which these commands do not have, and the device node's address is not decoded
into one, so before the login the controller's CRC is read (over the identity
check's connection for an online change, over one of its own for a download)
and only the entries whose recorded CRC equals it are removed; another bench's
entry stays. A controller that does not answer that connection stops the
command there, with the record and the controller untouched; one that answers
but whose CRC file will not come has every entry removed, and the notes say
so.
A change with `--no-boot-app` is covered too, because the CRC stays put while
the running code changes. A `plc connect` then answers `UNKNOWN` for a removed
entry until a `--project` `plc download -y` records it again. Removal comes
before the login, so one that fails halfway leaves no `MATCH`, and a record
that cannot be rewritten refuses the command before anything is touched.

**`plc logout`.** Not logged in: success, saying so. Otherwise log out and
read it back. It changes nothing on the controller.

**`plc run`, `plc stop`.** Not logged in: exit 1, pointing at `plc login`;
neither logs in on its own, because a login nobody asked for would be a second
way to change what a controller does. Already in the asked state: success,
saying so. Otherwise start or stop, then read the state back; anything but the
asked state is exit 1.

**What this does not cover.** The watcher still refuses `plc connect` and
`plc download` by name, and its message for `plc download` points at `plc login
--method download -y`. Its refusals of `plc trace` say to run `plc login` and
`plc run -y`. The headless launcher refuses all four. Not measured as of the
research: how long a downloading login holds the IDE beyond the bench's
application (research 17.8), and the points research 17.11 lists.

### 6.13 Unit tests on the controller

`cdsint plc test --project P --install I --gateway IP [--port N]
[--gateway-name NAME] [--within S] [--junit FILE]`. The unit tests are IEC
code in the project, written against the kit in `kit/cdstest/`, and the
application runs them: on the controller, in its task, with its own types and
timing. The command does not run them. It waits until the kit's
`CdsTest.bDone` reads TRUE, reads the results back through `read_value()`, and
turns them into a verdict, an exit code and, with `--junit`, a JUnit XML file
a CI system shows by test name. The steps are `engine/plc_test.py`, the
arithmetic `cds/core/plc_tests.py`, listed in `engine/entry_plc.py`.

**What it needs is what `plc trace` needs.** A controller running this
working copy's program, unchanged, reached through a Keep login that applies
nothing (6.8 steps 1 to 4, `engine/plc_held.py`): the CRC MATCHes, the IDE's
download info agrees, `is_uptodate` is true, and the application is running.
Tests that passed on a program that is not this copy's say nothing about it.
`plc download -y` is the step before; this command never downloads, starts,
stops or saves anything, so it takes no `-y` (exit 2) and its `plc` word,
`test`, is the whole gate.

**`--project` only.** It holds the script until the tests are done, and a
watcher's timer may not wait (D5), so `--target` is refused at the parser and
by the watcher, with that reason. `--gateway` is required, for the reason 6.6
gives.

| Step | Refuses with |
|---|---|
| a wait is lent (`--noUI`) | "this run cannot wait" (D5) |
| `--gateway`, the device, the application | as every `plc` command |
| the project has an object `CdsTest` | where the kit is and what to add |
| the CRC MATCHes; the download info agrees; `is_uptodate` | as `plc trace` does, saying the results could not be said to be this copy's |
| Keep login; the application runs | as `plc trace` does |
| `CdsTest.bDone` is TRUE within `--within` (default 30 s) | that it was not, and that `--within` gives it longer |
| the results read: `nTests`, `nFailed`, `nStored`, then each stored test's `sName`, `bPassed`, `sMessage` | which name could not be read |

It always logs out. **The verdict** is ok only when at least one test ran,
every test that ran was kept by name (`nStored` is not less than `nTests`; the
kit keeps 200), and none failed. A failure is named in the summary with its
message. `data` carries `controller`, `crc`, `why`, `uptodate`, `tests`,
`failed`, `cases` (each `name`, `passed`, `message`), `within_s` and `junit`.

**`--junit`.** One `<testsuite>` named after the project file, one
`<testcase>` per stored test, a `<failure>` with its message for each that
failed. A run that stops before the results still writes the file, with one
failed testcase named after the suite whose message is why, so CI shows red
with a reason rather than no tests at all. The folder is made if it is not
there.

**The deadline.** With `--project` the process deadline adds `--within` when
it is given (`cdsint/job_file.py` `waits_s`); the 30 s default fits inside the
step's own `--timeout`.

**Not measured on a bench as of this writing:** that `read_value()` reads a
GVL member and an array element's field by these names, how it shows a
STRING (the parser takes `'text'` with IEC `$` escapes, `STRING#'text'`, or
bare text), and that the kit compiles as written.

---

## 7. Compatibility matrix

This section differs from the rest of the document: it is a measurement
record, not a spec. Each cell says "what somebody had verified as of that
day", so every table carries a date, and the date matters more than the
numbers; a measurement without a date means nothing.

**Compatibility matrix, as of 2026-09-06.** "verified" means there is a report
or a person's record; anything else is "should work".

| Feature | stock 3.5.21.40 | Lenze 3.24 | Lenze 4.0 | Delta 1.8 | Delta 1.10 |
|---|---|---|---|---|---|
| Menu export and import | verified | verified, in daily use | installed, not verified | verified; the k1.1.1 bug was caught on it | verified |
| Watcher does not block the IDE | verified, real clicks | should work, same 4.0.0.0 | should work | should work | verified, by a person |
| CLI export, import, build | verified, 229 objects | not verified | not verified | not verified | verified |
| Headless starts | verified | verified | not verified | not verified | verified |
| Headless opens the project and runs the engine | verified | not verified | not verified | not verified | verified |
| Headless build | verified | not verified | not verified | not verified | verified; only really compiles after a fix, see below |
| `verify --project` in one command | verified | not verified | not verified | not verified | verified |
| PLC connect, download | verified, 2026-09-06, full round on two WSL soft PLCs | not verified | not verified | not verified | not verified |
| PLC trace: private buffer member `PerformWithWriteableCopy` present | verified by reflection and by recording, 2026-09-23 | not checked | not checked | not checked | not checked |
| Watcher: private `ScriptOnline._executor`, which online calls from the watcher's timer go through (`docs/trace-research.md` 15.2): the import pre-flight and the watcher's `plc trace` checks | verified by reflection and by the import pre-flight in an interactive IDE, 2026-10-12 | not checked | not checked | not checked | not checked |
| Watcher: `login`, `logout`, `create_boot_application`, `start`, `stop`, `create_online_device` and `upload_file` from the watcher's timer through the same nested script run, with `OnlineChangeOption` `Keep`, `Never`, `Force` and `Try` (6.12). No private member beyond the row above | each call measured by probe in an interactive IDE against one soft PLC, 2026-10-21 (`docs/trace-research.md` 17); `plc login` (plain and both `--method`s), `logout`, `run`, `stop` and a watcher `plc trace` after them run end to end there through the watcher, each checked against the controller's audit log, 2026-10-21 (17.13) | not checked | not checked | not checked | not checked |
| Device import: the script connector's private `PerformWithWriteableCopy` and the EtherCAT plug-in's `LoadSavePDOData` (6.10, `docs/ethercat-research.md` 13) | not checked | not checked | not checked | not checked | verified in the `--project` form, plug-in 4.10.0.0, 2026-11-25; not checked through the watcher |
| Trace commands: private `ScriptTraceObject.CreateScriptTraceObject` and the trace editor's `_view` / `LoadTrace` (6.11) | verified by job, apply, save and show in an interactive IDE, 2026-10-12 | not checked | not checked | not checked | not checked |

Every cell in this table is "one vendor's IDE opening its own project". One
round each was verified on 2026-09-05: stock 3.5.21.40 opening the softplc
copy, Delta 1.10 opening the Shm copy; `export`, `import`, `compare` and
`build` all exit 0, 229 objects, build 0 errors. Later the same day
`verify --project` was run once more against the same two copies, and all four
steps passed.

Details of the PLC row (2026-09-06, two WSL soft PLCs): on A and on B,
`download -y` followed by `connect` was `MATCH` exit 0; downloading twice in a
row to the same one moved the controller's value from DC848126 to CF9DD644, so
the check in 6.6 that "an unchanged value means nothing landed" holds on a real
machine; after downloading a different copy to A, the original copy's
`connect` returned `DIFFERENT` exit 1, while B was unaffected and still
`MATCH`. `connect` does not compile; one run takes 63 to 71 seconds.

**ScriptEngine 4.0.0.0's build has two traps, both measured and fixed on Delta
1.10**; Lenze 3.24, same version, should be the same (not verified). One:
`get_message_objects` has no single-argument form on 4.0.0.0; both overloads
need a severity as well. Giving only the category throws
`Value cannot be null. Parameter name: category`, and the whole build result
becomes one traceback. Two: that category also has to be holding messages at
the time; a build that recompiled nothing leaves it empty, and the same call
throws the same line. 4.2.0.0 tolerates both, which is why stock never exposed
them.

More important is the one below: **on Delta 1.10 the first `app.build()` in a
process does not really compile**. Three runs in a row in the same IDE
measured 7.4 seconds with no messages at all, 31.7 seconds with 101 warnings,
5.8 seconds with the same 101. And the `--project` form only ever gets the
first one in a process, so it used to report a clean result it had never
compiled. What it does now: if a build did not even write its own summary
line, build again; if neither did, report "this IDE produced no build output
at all" rather than 0 errors.

Opening a project across vendors is a different matter, and it now has defined
behaviour: when stock opens Delta's Shm project, the plug-in for 7 objects is
missing, all three commands exit 1, put those 7 names into
`data.failed_objects`, and finish the other 229 as normal (D13, D11). This is
not "cross-vendor supported"; it is "cross-vendor does not lie".

**Performance baseline, 229 objects, measured 2026-09-05, commit `1645a62`.**
Each cell is the median of three. What is measured is the command step's
`elapsed_s`, the number the caller sees in the report; IDE start plus project
open is not included and is listed separately below. Stock opens the softplc
copy, Delta the Shm copy, each its own vendor's project.

Conditions: before every export the sync folder is emptied, so each run writes
all 229 files from scratch; before compare one POU is changed on disk, so there
is exactly one difference; nothing is touched between the two builds.

**Whether the same machine has just run one makes a two-to-three-fold
difference; that is the most important finding of this measurement.**

| Operation | stock (machine cold) | stock (machine warm) | Delta (machine cold) | Delta (machine warm) |
|---|---|---|---|---|
| export | 33.4 s | 12.2 s | 26.6 s | 9.9 s |
| compare, one POU changed | 30.6 s | 10.9 s | 23.7 s | 8.6 s |
| build | 44.1 s | 14.8 s | 42.9 s | 16.3 s |

"Cold" is the first few runs after this machine has not started a headless IDE
for a while; the three runs differ by up to ±20% (Delta's build from 23.9 to
45.4 seconds). "Warm" is the same set run again; the three differ by under 2%.
The wall time of a whole run follows: cold, 78 to 184 seconds per run; warm,
33 to 48 seconds; the difference is the IDE start and the project open.

The difference is not the project copy or the sync folder's path: after
warming up, a fresh copy of the project was made at a path never used before
and export was run once more, still 12.1 seconds. So it is the state of the
whole machine (the OS file cache, .NET assemblies, antivirus scanning a new
path, that sort of thing), not any one file. Anyone comparing numbers needs
both sides in the same state.

An earlier set of baselines was export 59.7 / 56.6 seconds, compare 50.6 /
47.1 seconds, build 23.3 / 32.5 seconds, also 2026-09-05, also 229 objects,
but that set recorded neither whether the machine was cold or warm nor whether
the sync folder was empty, so it serves only as a reference and cannot be used
to compute an improvement.

**Before and after folding the engine's parallel paths, 229 objects, measured
2026-09-07.** Not directly subtractable from the two sets above: the machine
state differed, and this set's compare is "change one `.st` on disk" rather
than "change one POU". Its purpose is to answer one question: how much speed
was paid for folding the same rule from two copies into one. Each cell is the
median of four runs with the first dropped.

| Operation | stock 3.5.21.40 (softplc copy) | Delta 1.10 (Shm copy) |
|---|---|---|
| export | 22.9 → 24.1 s | 23.3 → 21.7 s |
| compare | 15.8 → 17.3 s | 15.3 → 15.2 s |
| build | 25.8 → 25.2 s | 30.5 → 30.5 s |

**This set of numbers has a trap, written down here so the next person does
not step in it.** The cells above were measured at different times, and the
state of the copy and the sync folder differed before each measurement, so the
error is large enough to swamp what is being measured: the same script,
measuring code that had "only had dead code deleted", also showed compare
"7.8% slower". The more usable method controls the starting point and runs old
and new code back to back: every set starts from a clean `.project` copy, an
empty sync folder, one export, and one `.st` changed. Two such paired
measurements were made, and they pointed in opposite directions: the first,
old code 16.59 seconds, new code 17.63 seconds (new 6.3% slower); the second,
new code 17.74 seconds, old code 17.96 seconds (new 1.2% faster). An hour and
a half passed between the two, and the same old code drifted from 16.59 to
17.96 seconds; the machine's own variation is 8%, the same order of magnitude
as the thing being measured. So the only thing that can be said is this: **the
difference in compare lies inside this machine's measurement error; no
identifiable slowdown was measured.** Being more certain would take several
interleaved pairs within the same hour, which this ticket did not do.

The exported `.st` and `.xml` did not change by one byte: two copies, 229
objects, measured once after each layer was done, and the 231-line list of
paths and SHA-256 hashes had the same hash from start to finish.

**A full `verify --project` run, the same 229 objects, measured 2026-09-05.**
Every step in this set is the "no differences" case (disk and IDE already
agree), so it is faster than the set above; that set stays as the baseline,
and the two cannot replace each other. IDE start plus project open is counted
separately, thirty-odd seconds for both vendors.

| Step | stock 3.5.21.40 (softplc copy) | Delta 1.10 (Shm copy) |
|---|---|---|
| import | 24.2 s | 18.4 s |
| export | 14.8 s | 14.8 s |
| compare | 13.2 s | 14.0 s |
| build | 23.5 s | 31.3 s |
| whole run (including start) | 124.6 s | 142.3 s |

---

## 8. Quality requirements

**The rules are in `PRINCIPLES.md`**; the size limits have two tiers: code
written in this repo is under the hard limit, and the moved-over `engine/` is
only required to "not let a touched function grow, and have new functions and
files respect the limit". Documentation that says something different from the
code is worse than no documentation.

**Tests come in three layers**:

| Layer | Runs where | How |
|---|---|---|
| pure functions in `cds/core` and the CLI | CI | ordinary unit tests |
| engine logic | CI | run against fake IDE objects; the stand-ins are in `tests/fakes.py` |
| real-IDE acceptance: start a project copy headless, run export, import, build, compare the output | locally, by hand or on a schedule, once per vendor | `cdsint verify --project` is that script. The `--target` half needs an open IDE; `tools/headless_watch.py` can bring one up |

**CI** runs on a push to any branch, not only `main` and `claude/**`.

**The version has one source**: `SCRIPT_VERSION` in
`engine/codesys_constants.py`. `pyproject.toml` reads that line directly with
`version = {attr = "engine.codesys_constants.SCRIPT_VERSION"}` under
`[tool.setuptools.dynamic]`, the watcher's registration file gets it passed in
by `stub/Project_watch.py`, and README.md does not state a version number.
There is no release script and none is needed: a release is changing that
line, dating its section in `CHANGELOG.md`, and pushing the tag `v` plus that
number. CI's release job publishes the GitHub release once the tests pass, and
refuses a tag that is not the version or a section that is not dated
(`tools/release_notes.py`). It attaches three files to the release: an
archive of the commit the tests ran on, `cdsint-<tag>.zip`; its SHA-256,
`cdsint-<tag>.zip.sha256`; and `irm/setup.ps1`, so that the one-line install
from `releases/latest/download/setup.ps1` runs the installer of the release it
installs. `cdsint update` and `irm/setup.ps1` install the newest published
release from that archive, and only when it matches its checksum; a mismatch
or a missing checksum is refused with the old body untouched. GitHub's own
archive of a tag is not used: it is whatever the tag points at when somebody
asks, not what was tested, and has nothing to check it against. The one
unverified install is `setup.ps1 -Version main`, the branch as it stands,
which says so.

---

## 9. Documentation

- `README.md`: for someone deciding whether to install it. What it needs, the
  one-line install and the skill, what it does, and a few things to ask an
  agent. Nothing a reader would look up rather than read; that goes in
  `docs/REFERENCE.md`.
- `docs/REFERENCE.md`: the three scenarios, install details, the CLI command
  table, exit codes, permissions, settings, FAQ, and the text formats of
  libraries, devices and pragmas.
- `skills/cdsint/SKILL.md`: the operating manual for scenario B; paths and
  command names updated with the move. Add the section on the `--project`
  form.
- `docs/SPEC.md`: this document, what it looks like when done.
- `docs/WATCHER.md`: new file. The watcher's protocol spec, the watcher spec
  and the timer design, extracted from sections 5, 6 and 14 of
  `WATCHER_CLI_PLAN.md`. The six pointers in the code that cite section
  numbers now point at it.
- `CHANGELOG.md`: one section per release, written as "symptom, root cause,
  fix", not as a file list.
