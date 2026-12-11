---
name: cdsint
description: Drive a CODESYS or DIADesigner-AX IDE from the shell with the cdsint command — edit .st files, compare, import them into the IDE, build, and read the compile errors, whether or not anyone has the IDE open. Use when the user mentions CODESYS, DIADesigner, PLC Designer, a .st file, PLC/IEC 61131 code, structured text, importing into the IDE, building a PLC application, changing its libraries or EtherCAT device settings and IO mapping, downloading to a controller and checking what it runs, logging its application in or out, starting or stopping it, or recording variables from a running controller (CODESYS、DIADesigner、PLC 程式、.st 檔、匯入 IDE、編譯 PLC、函式庫、EtherCAT 設定、下載到 PLC、錄 PLC 變數).
---

# Driving a CODESYS IDE from the shell

CODESYS project files are binary and cannot be edited. What can be edited are the
`.st` text files in the project's sync folder; the IDE is then told to read them
back in.

There are two ways to say which IDE, and they are mutually exclusive because
CODESYS will not open one project twice:

- **`--target X`** drives the watcher inside an IDE somebody has open. Start here
  when the user is at the machine with their project up.
- **`--project P --install I`** starts an IDE of its own, runs the command and
  lets it go. This is the one for a project nobody has open.

`cdsint` is a console command, installed by `irm/setup.ps1` or with
`pip install -e .` from a clone of the cdsint repo. If the command is not on
PATH, ask the user where cdsint is installed and run `python -m cdsint.cli`
from that directory instead.

## Before anything: is an IDE listening?

```
cdsint list
```

One line per listening IDE. Nothing listed means nothing to `--target`: either ask
the user to run `Project_watch.py` once from **Tools > Scripting** (it finishes
immediately and leaves a listener behind, with the IDE still usable), or switch to
`--project` below. Never start an IDE by hand to get around it — a second instance
cannot open a project another IDE already has open, and that is what `--project`'s
lock check is for.

Find the sync folder — the only directory to edit — from:

```
cdsint status --json      # data.sync_dir
```

`null` there means the project's settings file has no `sync_folder` in it yet
(see **Settings**). Ask the user to set it; do not guess a path.

## The loop

```
edit .st files under sync_dir
cdsint compare            # read-only, shows what differs
cdsint import --yes       # disk wins, writes into the IDE
cdsint build              # or build --app NAME
# errors > 0 → read them, fix, go again
```

`export` runs the other way, writing the IDE's objects out as `.st`. Run it before
starting so the disk is current, or after an import to confirm it landed.

`import` refuses a sync folder with no `.st` anywhere under it, on every route
into it. Disk wins, so an empty folder would mean "this project should contain
nothing" and delete every object; the refusal names the folder. Export first, or
fix the folder you pointed at.

## Nobody has it open: `--project`

```
cdsint installs                                  # names, profiles, ScriptDirs
cdsint verify -y --project C:\p\line.project --install 3.5.21.40 --sync-dir C:\p\exported --report r.json
```

`--install` takes a fragment of a name from `installs`; more than one match is
refused rather than guessed. `--sync-dir D` is optional: it is this run's sync
folder, overriding the settings file and never written back, which is what makes
it safe against a copy. Without it the settings file decides; with neither,
export and import come back as `needs_input`. The resolved folder is the first
line of the output and the report's `sync_dir`. Also here: `--report FILE` for
the full record, `--force-lock`, `--profile NAME`, and `--answer KEY=VALUE` for
the IDE's own prompts.

`verify` is the one worth knowing: import, export, compare, build, and exit 0 only
if all four agree. It contains an import, so it takes `-y` like `import` does —
without it you get the comparison and a count of what the import would have
changed, created and deleted, `needs_input`, exit 1, and an untouched IDE. compare is what makes it mean something — import and export can
each report success having done nothing, and only asking afterwards whether the IDE
and the disk still differ turns the pair into a round trip that was checked.

Two things stop a `--project` run before it starts, both on purpose. A `.~u` lock
beside the project means something has it open: exit 4, with the lock path. And the
IDE's own prompts get no default answer — a project saved by an older IDE asks
`UpgradeProjectConfirmation`, and yes rewrites its storage format so that older IDE
can never open it again. The message names the key; the user decides.

## Settings

Every setting for a project is one JSON file beside the project file, named
after it: `Line.project` sits next to `Line.cdsint.json`. There is no `config`
command — read and write the file. Only the keys somebody decided appear in
it; the rest take their default:

```json
{
  "plc": ["connect"],
  "sync_folder": "./sync"
}
```

| Key | Type | Default |
|---|---|---|
| `sync_folder` | string; a relative path (`./sync`, `../export`) is relative to the `.project`'s directory | none — the first export asks |
| `plc` | list of `connect`, `download`, `trace`, `login`, `online_change`, `run` and `stop` | `[]` |
| `debug` | boolean — write `sync_metadata.json` and the `*.log` files | `false` |
| `devices` | boolean — let `import` apply EtherCAT `.device` files | `false` |
| `export_xml` | boolean — also export visualisations, alarms and text lists as XML | `false` |
| `backup_binary` | boolean — copy the `.project` into the sync folder on export | `false` |
| `safety_backup` | boolean — back the `.project` up before an import | `true` |
| `backup_name` | string — what to call those backups | `""` |
| `backup_retention_count` | integer — how many backups to keep | `10` |
| `save_after_import`, `save_after_export` | boolean | `true` |
| `auto_delete_orphans` | boolean — delete orphaned files without asking; only a file the last sync wrote and nobody touched since counts | `false` |
| `trace_memory_mb` | integer — the most controller memory one `plc trace` may ask for | `256` |

A key cdsint does not know, a wrong type, a word `plc` does not recognise, or
broken JSON stops the whole command with the table in the message. Nothing is
guessed and nothing is silently ignored.

## Talking to a controller: `plc`

```
cdsint plc connect --project C:\p\line.project --install 3.5.21.40 --sync-dir C:\p\exported --gateway 192.168.1.5
cdsint plc download -y --project C:\p\line.project --install 3.5.21.40 --sync-dir C:\p\exported --gateway 192.168.1.5
```

The `plc` commands touch a machine, and each has two gates in front of it.
**The project has to allow it**: the `plc` key in the settings file lists the
words `connect`, `download`, `trace`, `test`, `login`, `online_change`, `run` and `stop`,
and a command that is not allowed is exit 5 with the file, the current list and
what to add named in the message. No flag answers that one — ask the user to
add the word. **And the call has to be confirmed**: `plc download`,
`plc login --method`, `plc run` and `plc stop` take `-y`, exactly as `import`
does.

`plc connect` has no `--target` form: it reads the controller through a
connection of its own, which would take the online session of whoever is using
the IDE. `plc download` has both (the `--target` one is below); `login`,
`logout`, `run` and `stop` have only `--target`, below.

Both commands answer one question — is this controller still holding what cdsint
downloaded to it from this project. `download` writes the controller's CRC into
`<project>.cdsint-plc.json` beside the project, one entry per controller, and
`connect` holds the controller against that. `data.crc` is `MATCH` (exit 0),
`DIFFERENT` (exit 1: something else has been downloaded to it since) or `UNKNOWN`
(exit 1: nothing was ever downloaded to that address through that gateway from here, or the
controller holds nothing — neither is agreement; an old `project` entry in the
record, from a download without `--gateway`, is ignored, so download once). A download that leaves the application not
running is exit 1 too, though it is recorded. It does not answer "has the project changed
since": an edited POU nobody downloaded leaves the verdict at `MATCH`, and
`compare` and `verify` are the commands that read every object to answer that.
Credentials come only from `CDS_DEV_USER` and `CDS_DEV_PASS` in the environment.
Every `--project` `plc` command needs `--gateway IP [--port N]` (exit 2
without it): found by the project's device name, the controller can be the
wrong one, and the wrong one passes every check. An IDE profile with more than one gateway also
needs `--gateway-name NAME` to say which one reaches it; the refusal lists the
names. `-y` on `connect`, `trace` or `test` is exit 2 too.

`plc trace` records variables from a controller that is at `MATCH`, without
downloading anything. It also refuses a working copy that differs from its last
download — an imported edit nobody downloaded — because logging in would put
that edit on the controller; `plc download -y` first, with the user's word. It needs `trace` in the `plc` list, `--gateway` (it is
exit 2 without one) and a job file, and refuses `-y`. Write `trace.json` as
`{"task": "MainTask", "variables": ["PRG_X.var"], "duration_s": 3, "out": "runs/first"}`,
then:

```
cdsint plc trace --project C:\p\line.project --install 3.5.21.40 --gateway 192.168.1.5 --job trace.json
```

A wrong job file is exit 2 before any IDE starts, and the refusal lists every
field the job may hold with its default. The run is exit 1 when samples are
missing (`data.variables[].complete`, `gaps`); the files named in `data.files`
are written either way. `--timeout` bounds the work around the recording, and
`duration_s` is added to it. On a soft PLC in WSL2 a recording holds only
about 90% of `duration_s`, with no sample missing: WSL can slow the clock the
runtime runs by (known issue, docs/REFERENCE.md). That is not lost data.

Two optional job fields, never together. `"trigger": {"variable": "GVL.cnt",
"edge": "rising", "level": 5000, "post_samples": 2000}` (a numeric variable;
edge `rising`, `falling` or `both`) stops the trace by itself after the event;
`duration_s` is then the longest wait, a trigger that never finishes is exit 1
with the files written, and `data.trigger.reached` says whether it fired.
`"record_condition": "GVL.xEnable"` (one BOOL variable, no expression) keeps
only the cycles where it is TRUE; completeness is then not judged
(`data.complete` is `null`) and `min_complete`/`max_gap_periods` are refused.

An enumeration records like any integer: its base type (`data.variables[].type`)
sizes it, and the files hold numbers, not member names, so map them back with
the type's declaration. It cannot be the trigger or the record condition.

The controller's ring holds the whole recording, and a ring estimated over
`trace_memory_mb` is refused before download (`data.buffer.controller_bytes`).
Do not raise that key without the user's word: a controller given more than it
has stops its application.

`--name T` records a trace object the project already has, as the user set
it, instead of one made from the job: the job then holds only `duration_s`,
`out` and optionally `formats`, `min_complete`, `max_gap_periods` (anything
else is exit 2, pointing at `trace apply`). `data.trace` names the trace that
recorded.

### Running the project's unit tests on the controller: `plc test`

The tests are IEC code in the project, written against the kit in
`kit/cdstest/` (copy its four `.st` files into the application's folder and
`import -y`; its README has a test program). The application runs them; `plc
test` waits for `CdsTest.bDone`, reads the results back, and is exit 0 only
when at least one test ran and none failed:

```
cdsint plc download -y --project C:\p\line.project --install 3.5.21.40 --gateway 192.168.1.5
cdsint plc test --project C:\p\line.project --install 3.5.21.40 --gateway 192.168.1.5 --junit out\plc.xml
```

It refuses what `plc trace` refuses before logging in (not `MATCH`, a working
copy changed since its download, a stopped application), so `plc download -y`
first, with the user's word. It needs `test` in the `plc` list and
`--gateway`, takes no `-y`, and has no `--target` form. A failure is named in
the summary with its message; `data.cases` lists every test. `--within S`
(default 30) is how long to wait for `bDone`; `--junit FILE` writes JUnit XML
even when the run stops early. Not yet run against a real controller.

### Recording through the user's open IDE

When the user has the IDE open and is logged in to the controller, record
through their login instead of closing anything:

```
cdsint plc trace --target X --name T1 --job run.json
```

`run.json` is `{"duration_s": 15, "out": "runs/t1"}`. It needs `trace` in the
`plc` list, refuses `--gateway`, and never logs in or out itself: not logged in
is exit 1, saying so; `plc login` (below), or ask the user to. The command
blocks until the recording is done (`--timeout` plus `duration_s`). `data.crc` is `UNKNOWN`
there by design, and `data.uptodate` says whether the working copy matches
what was downloaded. From another shell, `cdsint plc trace --target X --stop`
ends it early; the first command then answers with `data.stopped_early`.
While it records, that IDE answers only `--stop`, `ping` and `status`; other
commands are refused with when it ends. A trace the user started by hand is
refused rather than taken over.

### Downloading through the user's open IDE

When the project is already open in an IDE with a watcher, verify and download
through it instead of starting two IDEs of your own:

```
cdsint verify -y --target X --json > verify.json
cdsint plc download -y --target X --gateway IP [--port N] [--gateway-name NAME] --after COUNT
```

`COUNT` is the change count verify reports: its last line says it, and with
`--json` it is the last record's `changes`. The download is refused (exit 1,
nothing sent) when anything changed the IDE through cdsint since that verify
(run verify again), when the IDE is logged in (`plc logout`, then verify again,
since the logout moves the count too; cdsint never ends a login it did not
make). It aims the project's device node at `--gateway` as the `--project`
form does, which marks the user's open project changed (the notes say so;
tell the user). It then does what the `--project` download does — full download, boot
application, start, CRC read back and recorded — and logs out again;
`data.logged_in` is `false`. It needs `download` in the `plc` list, `-y`, and
`CDS_DEV_USER`/`CDS_DEV_PASS` like the other watcher online commands. A change
made by hand in the IDE is not counted; nothing can see it.

### Logging in, out, running and stopping through the user's open IDE

`plc login`, `plc logout`, `plc run` and `plc stop` take `--target X` and no
`--project`, `--gateway`, `--port` or `--gateway-name`: the IDE logs its
active application in to wherever the project's device node points.

```
cdsint plc login  --target X
cdsint plc logout --target X
cdsint plc run    -y --target X
cdsint plc stop   -y --target X
```

When to use them. Log in when the work needs the application online: before
`plc trace --target` (which also needs the application running), or to see the
device online. Log out before anything an online project refuses: `import`,
and creating a trace object with `trace apply`. Not logged in is exit 1 for
`run` and `stop`, which never log in on their own.

**Who decides.** A plain `plc login` and `plc logout` are your call when nobody
is using that IDE; if the user is at it or holds the session, ask first.
`--method download`, `--method online_change`, `plc run` and `plc stop` change
or move the machine: before the first of them on a machine in a task, get the
user's word, unless they already gave it for this task. A refused plain login
is brought back to them as exactly that decision.

**A plain `plc login` never changes the controller.** It logs in only when the
IDE finds the working copy unchanged since its last download and the
controller holds that download. When it does not, it does nothing and exits 1
(an ordinary failure, not `needs_input`) saying what differs, with
`data.methods` listing the `--method` values that would apply the difference.
**That refusal is a decision to bring back to the user, not a flag to add.**
`--method download -y` stops the machine and leaves it stopped;
`--method online_change -y` keeps it running but is only offered when the IDE
says it can carry the change. Which one, or neither, is about the machine, so
ask; do not reach for `-y --method download` to make the error go away. An
unreachable controller, or one holding another program or none, is refused
too: never decide on your own to download over it.

`--method download -y` needs `download` in the `plc` list and `--method
online_change -y` needs `online_change`; either writes the boot application
unless `--no-boot-app`, and refuses an application that is already logged in
(log out first). `plc run` and `plc stop` need `-y`
and their own words `run` and `stop`; `plc login` needs `login`; `plc logout`
is allowed by any of `login`, `download`, `online_change`. A word that is
missing is exit 5: ask the user to add it, there is no flag. The state the
result reports is read back, so trust `data.state` and `data.logged_in`, not
the exit code alone. A watcher `plc trace` refused for "not logged in" or "not
running" says to run `plc login` and `plc run -y`; the second needs the user's
word as above. The device login comes from `CDS_DEV_USER` and `CDS_DEV_PASS`
in your own environment, forwarded to the IDE for these commands and never
printed. With either unset or empty, `plc login`, `logout`, `run`, `stop` and
`plc trace --target` are refused before anything is sent (exit 2); `--stop`
still goes through. An IDE without valid credentials can stop on its logon
dialog with nobody to close it. Ask the user for them; a controller without user management needs them
set too.

## Trace objects and their data: `trace`

These never touch a controller and need no `plc` word. Use them when the
user has the IDE open:

- To see which traces exist and where: `cdsint trace list --target X`. Each
  row is a trace's whole path, task and variable count (`--json` has the
  variables). Users keep traces in folders of their own; `--name` takes the
  trace's name, not the path.

- The user picked variables in an IDE trace and wants you to record them:
  `cdsint plc trace --target X --name T1 --job run.json` while they are
  logged in (above). To read what T1 records first, `cdsint trace job
  --target X --name T1`.
- You want a trace to record your selection, by the user or by
  `plc trace --name`: `cdsint trace apply --target X -y --name T1 --job
  job.json` (a full `plc trace` job is fine). It saves the project. Creating
  a new trace fails while the project is logged in; changing an existing one
  works, so make the trace once while logged out. Add `--folder F` to put a
  new trace in the user's existing folder `F` (see where theirs live with
  `trace list`; pass the folder's name, not its path). It never moves a
  trace: an existing one outside `F` is refused, so leave `--folder` out to
  change it where it is.
- The user recorded something and you need the numbers:
  `cdsint trace save --target X --name T1 --out runs/t1 --formats csv`. Read
  `data.why` and `data.variables[].samples`: a hand-started trace often
  holds only its last few thousand samples.
- You recorded something and want the user to see it:
  `cdsint trace show --target X -y --name T1 --file runs/t1.trace` loads it
  into T1, replacing what T1 records, and opens it. Pick a trace the user
  agreed to have replaced; show never creates one.

`save` and `show` exist only with `--target`.

An error saying the IDE has no trace scripting means the CODESYS Trace
package is missing from that IDE (DIADesigner-AX and Lenze PLC Designer 3.24
ship without it). The error holds two commands: one downloads CODESYS Trace
4.2.0.0 with the CODESYS Installer, the other installs it into that IDE.
Show them to the user and run them only with their word. The install
changes their IDE and needs the IDE closed and an administrator prompt.
Copy the download line as printed: `--packageIds` fails silently in any
other shape. Do not look for a copy of the package elsewhere
(docs/REFERENCE.md).

## Reading the answer

Exit codes: `0` done, `1` failed or a flag is missing, `2` the command line
itself is wrong — flags that do not go together, a `plc` command without
`--gateway` (in the `--project` form), `plc trace` without its job file, or no
single live IDE matched — so change what you typed rather than running it
again, `3` timed out with no report to show for it (raise `--timeout`: it bounds one step, default 120s, and
big imports and builds need more), `4` the project is open elsewhere, the IDE
would not start, or `--install` matched no IDE (it lists what there was), `5`
the `plc` list in the project's settings file does not allow this command,
`6` the IDE is taken: another caller's changing command is queued or running in that
watcher, so yours, which changes something, was refused rather than queued
behind it. Nothing ran; the message names the other command, since when, and
the pid and folder it came from. Wait for it and run the same line again.

A `--project` run that was killed after its report was written is not exit 3:
the report is the answer, and the exit code is the thing that went missing. The
lock file such a kill leaves behind is cleared by cdsint only when there was no
lock file before the run started — `--force-lock` says "go ahead anyway", not
"that lock is mine", so a lock that was already there may belong to an IDE that
really does have the project open. In that case the lock stays, `notes` says
why, and the next run needs `--force-lock` again.

With `--json`: `messages` carries what the IDE would have shown a person,
ending, when the command worked, with its one-line summary (the only place a
call that had nothing to do says so), `data` carries the counts and the lists behind them (compare's `changes`, one
row per object with `name`, `path` and `state`; discover's `unknown`),
`stdout_tail` carries what the script printed on the way (build's error list
with line numbers is there; compare's is not, and a run that worked has no
tail at all), `error` explains a failure, `needs_input` names the flag that
was missing, `denied` says the project's own policy refused the command (only
`plc`, and no flag fixes it), and `failed_objects` in `data` names anything
the command could not handle.

A `--project` record carries `notes` as well: what the launcher had to say
about the run rather than about the work — a lock file it cleared, an IDE it
had to kill, an exit code it cannot vouch for. Every step of a `verify`
carries the same list, so reading any one of them is enough.

When `failed_objects` is not empty, run `cdsint discover` next. It walks the
same tree and reports `data.unknown` — every type GUID no kind in
`profiles/default.json` claimed, with an example object's name. Append each
GUID to the matching kind's list under `guid_aliases` in that file (first
entry is the primary GUID, the rest are aliases other CODESYS versions emit),
then run `discover` again and the command that failed after it. No code
change is involved.

export adds `data.pending_import`: files you edited on disk and have not
imported yet. It does not overwrite those, and the run is not ok. That is not
an error — run `import` first, or delete the file if you do not want the edit.

## Flags answer the questions a person would have

A question with no flag behind it comes back as `needs_input`, exit code 1, and
**nothing in the IDE is changed**. That is the design. Supply the flag named in
`needs_input.arg` and run it again — never retry unchanged, never guess.

| `arg` | flag | the question |
|---|---|---|
| `yes` | `--yes` | "change the IDE / the controller?" — required for `import`, `verify`, `plc download`, `plc login --method`, `plc run`, `plc stop`, `trace apply` and `trace show` |
| `app` | `--app NAME` | which application to build |
| `delete_orphans` | `--delete-orphans` | export found sync files with no object behind them |

## Several IDEs

With more than one listening, every command needs `--target`, taking either the
full instance id (`Shm_2026.07.29-14012`) or the project name (case-insensitive).
Without it the command exits 2 and lists the candidates.

## While a command runs, the IDE is frozen

Waiting costs the IDE nothing, but export, import and build each hold the UI thread
for seconds — that is the CODESYS object model, not a bug. Send one command at a
time and wait for it. Another agent may be driving the same IDE: anything that
changes something (import, export, build, verify, trace apply or show, every
`plc` command but `trace --stop`) is refused with exit 6 while somebody else's
changing command is queued or running there, and only reads (`ping`, `status`,
`compare`, `discover`, `trace list`, `trace job`, `trace save`) wait in line.

## Never

- Edit the `.project` file, or anything outside the sync folder.
- Import while the PLC is logged in — the tool refuses, and the IDE would reject
  every create, move and delete anyway.
- Run `plc login --method download`, `--method online_change`, `plc run` or
  `plc stop` without the user's word for this task, least of all to get past a
  refused plain login. Those are decisions about the machine, not flags.
- Start or close the IDE the user has open. That project is their workbench.
  `--project` starting one of its own is a different thing and is fine.
- Run `cdsint update`, `cdsint link`, `cdsint unlink` or `cdsint toolbar`, or
  `setup.ps1 -Uninstall`, unasked -- not even because stderr said one is due. Those lines
  are for the user: tell them, and let them decide when the tool changes under
  them or writes into their IDEs' directories.

## Libraries: `Library Manager.libraries`

Each application's Library Manager is one text file in its folder, one line per
library:

```
library      Util, 3.5.19.0 (System)                        qualified_only
placeholder  MyUtil = Util, 3.5.14.0 (System)
redirect     Standard = Standard, 3.5.18.0 (System)
# system     SM3_Basic = SM3_Basic, 4.20.0.0 (CODESYS)      resolved by SoftMotion profile 4.20.1.0
```

Add, delete or edit lines, then `import --yes` and `build`. `*` as the version
takes the newest installed. `# system` lines belong to the devices: shown, never
applied. cdsint cannot install a library; one not installed on this machine is
not added and `failed_objects` names it — tell the user, do not hunt for a copy.
`build` cleans first by itself after a library change, so a clean build result
there is real.

## Devices: `<name>.device`

Every EtherCAT master and every device below it is one text file, laid out like
the device tree; so is every other device with IO channels of its own, such as
a controller's built-in IO (`BuiltIn/BuiltIn_DIO.device`):

```
device  65|766_0001000000000001|Revision=16#00000001
c1/1610743808 = 'x 1'                               # DC sync0 factor
c1/1627394048/Value = 6                             # Op mode
map c1/33554435 = Application.GVL_Axis.aDriveErrorCodes[1]  # Error Code, %IW5
```

Change a value or a `map` line; delete a `map` line to unmap the channel. A
channel with no variable is a commented-out line, `# map c1/33554436 =`: to map
it, delete the `# ` and type the variable after the `=`. The
`device` line is checked, never applied: leave it alone. `import` applies these
files only when the settings file has `"devices": true`, and without it says so —
do not add that key without the user's word, because most device settings turn
the next download into a full one, and a full download stops the machine. After
an import `data.devices_changed` names the devices it changed and
`data.full_download` says whether the next download is a full one; report both.
A value the IDE would not take is named in `failed_objects`. Import never adds,
removes or updates a device, and a slave's DC cycle times are not in the file
(they follow the master's); changes like those are for the user in the IDE.

Assigning or removing a PDO is its `Sm` line (`-1` is unassigned), and it moves
the address of every slave behind this one. Import rebuilds the slave's channel
list, which renumbers the keys on the `map` lines. Best is a file exported after
the change was made in the IDE (an older commit). By hand: change the `Sm` lines
and the sync manager's `length` (bytes of the PDOs now on it) together, or
nothing is written. Expect exit 1 for the numbers the IDE computes (counts, FMMU
length, old `map` keys); the reason is the `Failed to import` line of the output,
the assignment is made and the variables are still on their channels. Then
delete that `.device` file, `export`, and read the diff: the next slaves'
`%I`/`%Q` addresses, in the comments, must have moved by the PDO's size. If the
message says to use the Process Data page, that step is the user's. After
`the assigned PDOs are N bits and the channels are M` do not download: that
project reads the wrong inputs.

## The `.st` format

Declaration and implementation are split by one marker line:

```
FUNCTION_BLOCK Counter
VAR
    count : INT;
END_VAR

// === IMPLEMENTATION ===
count := count + 1;
```

Leading `//% cds-text-sync.<key>=<value>` lines are kind and build-attribute
pragmas; leave them alone unless deliberately changing that attribute. Creating a
new `.st` file creates a new object in the IDE, at the tree position matching its
folder.

Fuller detail, including every flag and the whole result schema, is in
the cdsint repo's `docs/REFERENCE.md`.
