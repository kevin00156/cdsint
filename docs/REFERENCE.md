# cdsint reference

Everything the [README](../README.md) leaves out: how each command behaves, the
settings file, and the text formats cdsint reads and writes. An agent with the
skill installed reads [`skills/cdsint/SKILL.md`](../skills/cdsint/SKILL.md)
first; this is where it looks up a flag or a field.

## Three ways it gets used

### An engineer, with the IDE open

Open the project, run **Project_export** once from **Tools > Scripting >
Scripts**, and pick a sync folder when it asks. From then on the `.st` files
beside your project are yours to edit in whatever editor you like, and
**Project_import** reads them back. Run **Project_watch** once and the same
things work from a terminal, with the IDE still usable between commands:

```
cdsint compare              # what differs, changes nothing
cdsint import --yes         # disk wins
cdsint build                # 0 errors, 101 warnings
```

### A team, through git

The sync folder is the thing under version control; the `.project` binary is the
hardware and HMI, owned by whoever maintains those. A developer pulls `main`,
edits `.st`, imports, builds, and opens a pull request on the text. The reviewer
reads a diff instead of a binary. Whoever owns the project file merges, exports
once, and everyone pulls.

### A pipeline, with nothing open

No IDE, no person. cdsint starts one, drives it and lets it go:

```
cdsint installs                                     # what is on this machine
cdsint verify -y --project C:\p\line.project --install 3.5.21.40 --sync-dir C:\p\exported --report r.json
```

`verify` imports the text, exports it back, checks the IDE and the disk still
agree about every object, and builds. Exit 0 means all four held.

Two flags are worth a sentence. `-y` confirms the import, the same way `import`
needs it: without it `verify` compares, prints what the import would have
changed, created and deleted, and stops without touching the IDE. `--sync-dir`
says "use this folder for this run": it overrides the `sync_folder` in the
project's settings file and is never written back, which is what makes it safe
to point at a copy. Leave it out and the settings file decides; with neither,
export and import say so and change nothing. The folder that run treated as
the truth is the first line of the output and the `sync_dir` field of the
report.


## Install, in detail

The one-line install is in the [README](../README.md#install).

### Keeping it current

Every command says, on stderr and at most once a day, when there is a newer
release or an IDE whose menu does not have cdsint in it yet — one installed
after cdsint was, usually. Neither happens by itself:

```
cdsint version    # which one this is, where it runs from, on what Python
cdsint update     # the newest release, and any IDE added since
cdsint link       # just the IDE menus; as administrator for Delta
cdsint toolbar    # export, import, watch buttons on the toolbars; every IDE closed
```

`update` refuses while any CODESYS-family IDE is running, because one that has
run a cdsint script keeps the old engine loaded. `irm/setup.md` has the rest.

### From a clone, to work on cdsint itself

```
git clone https://github.com/kevin00156/cdsint
cd cdsint
.\irm\setup.ps1 -Clone .
```

The same install, pointed at the clone: the menus run what you are editing, and
the command is pip-installed with `-e`. The `-e` is not optional. The IDE half
runs out of the same tree as the command — `profiles/`, `stub/` and `tools/`
beside the packages — and a wheel carries only the packages. A `cdsint`
installed without `-e`, or from a git URL, still answers `installs`, `list` and
every `--target` command, but a `--project` command refuses before it starts an
IDE, and says so. A clone updates with `git pull`; it never checks for
releases.

### Taking it out

```powershell
& ([scriptblock]::Create((irm https://github.com/kevin00156/cdsint/releases/latest/download/setup.ps1))) -Uninstall
```

Everything the install did, undone in the order that keeps a failure harmless:
`cdsint unlink` takes cdsint out of every IDE's Scripts menu, then the `cdsint`
command is removed from pip, then the body is deleted with the state cdsint
keeps beside it in `%LOCALAPPDATA%\cdsint`. Each step runs only once the one
before it worked, because a body deleted while a menu still points at it is a
menu entry that fails on every click. Anything else in that directory was put
there by somebody else, and stays.

It refuses while any CODESYS-family IDE is running, and needs an elevated shell
when Delta has cdsint in its menu. A menu pointing at another cdsint, a clone
say, is left alone, and so is a pip command that runs another tree. With
`-Clone C:\path\to\cdsint` it takes out that clone's menus and command and
leaves the clone. A cdsint older than 0.3.0 has no `unlink`: `cdsint update`
first.

### How the menu finds the code

The IDE finds scripts by scanning one directory tree for `.py` files and putting
every one of them in **Tools > Scripting > Scripts**. So only the three stubs
are reachable from there: `cdsint link` makes each IDE's `ScriptDir\cdsint` an
NTFS junction onto the body's `stub\`, and writes the body's path into
`stub\body.path`. `cdsint installs` shows each IDE's ScriptDir.

<details>
<summary>By hand, if you would rather</summary>

Write the body's path — one line, no trailing slash, no BOM — into a file
called `body.path` next to the stubs:

```powershell
[System.IO.File]::WriteAllText("stub\body.path", (Get-Location).Path, `
    (New-Object System.Text.UTF8Encoding($false)))
```

Then point the IDE's ScriptDir at `stub\` with an NTFS junction. **Which
directory that is depends on the IDE**, and getting it wrong is the usual reason
nothing shows up in the menu:

| IDE | ScriptDir |
|---|---|
| CODESYS 3.5 SP17–SP21 (all versions share one) | `%LOCALAPPDATA%\CODESYS\ScriptDir` |
| Lenze PLC Designer 4.0 | `%LOCALAPPDATA%\PLCDesigner\ScriptDir` |
| Lenze PLC Designer 3.24 | `C:\ProgramData\PLCDesigner\ScriptDir` |
| Delta DIADesigner-AX 1.8, 1.10 | `<install dir>\CODESYS\ScriptDir` — needs an admin shell |

```
mklink /J "%LOCALAPPDATA%\CODESYS\ScriptDir\cdsint" "C:\path\to\cdsint\stub"
```

</details>

## The commands

Every command that touches a project takes one of two forms, and never both:

- `--target X` drives the watcher inside an IDE somebody has open. `X` is an
  instance id or a project name, and it can be left out when only one IDE is
  listening.
- `--project P --install I` starts an IDE of its own, does the work and lets it
  go. `I` is a name from `cdsint installs`.

| Command | `--target` | `--project` | What it does |
|---|---|---|---|
| `installs` | — | — | the IDEs on this machine, with profile names and ScriptDirs |
| `list` | — | — | which IDEs are listening; it asks about this machine, not about one IDE |
| `update` | — | — | replace a downloaded install with the newest release, once it matches its published SHA-256, and link any IDE added since |
| `version` | — | — | which cdsint this is, where it runs from, and on what Python and Windows; paste it into a bug report |
| `link [--script-dir D]` | — | — | put this install in every IDE's Scripts menu; a toolbar still carrying the old Py dropdown gets the three buttons in its place |
| `unlink [--script-dir D]` | — | — | take this install out of every IDE's Scripts menu; a menu pointing at another cdsint stays |
| `toolbar` | — | — | put export, import and watch buttons on every IDE's toolbar; the install runs it once, and every IDE must be closed |
| `ping`, `status`, `stop` | yes | — | one listener's lifecycle |
| `export [--delete-orphans]` | yes | yes | write the project out as `.st` |
| `import -y` | yes | yes | read the `.st` back in, disk wins |
| `compare` | yes | yes | list what differs, change nothing |
| `discover` | yes | yes | name every object and the kind it counted as; run it when something reports `failed_objects` |
| `build [--app NAME]` | yes | yes | compile, report the errors |
| `verify -y` | yes | yes | import, export, compare and build, all four or nothing |
| `plc connect --gateway IP [--port N] [--gateway-name NAME]` | — | yes | is the controller still holding the last download from here |
| `plc download -y --gateway IP [--port N] [--gateway-name NAME]` | yes, with `--after COUNT` | yes | download to the controller, read the CRC back, write it down; through a watcher, only into a logged-out IDE, aiming its device node at `--gateway`, and logged out again afterwards |
| `plc trace --gateway IP [--gateway-name NAME] [--name T] --job FILE` | — | yes | log in, record the variables a job file names (or what trace `T` records), log out, without downloading anything |
| `plc test --gateway IP [--gateway-name NAME] [--within S] [--junit FILE]` | — | yes | wait for the unit tests the program runs on the controller, read the results back, fail on any that failed; `--junit` writes them for CI |
| `plc trace --name T --job FILE`, `plc trace --stop` | yes | — | record trace `T` through the login already open in that IDE; `--stop` ends it early |
| `plc login [-y --method download\|online_change] [--no-boot-app]` | yes | — | log the IDE's application in; without `--method` only when nothing on the controller changes, otherwise say what differs and which method would apply it |
| `plc logout` | yes | — | log it out |
| `plc run -y`, `plc stop -y` | yes | — | start or stop the application of the open login, and read the state back |
| `trace list` | yes | yes | every trace object in the project: its whole path and what it records |
| `trace job --name T [--out FILE]` | yes | yes | write what trace object `T` records as a job file |
| `trace apply -y --name T --job FILE [--folder F]` | yes | yes | make trace `T` record a job file's variables, creating it if needed, in folder `F` if given |
| `trace save --name T --out PATH [--formats LIST]` | yes | — | write what `T` recorded in this IDE, and say whether samples are missing |
| `trace show -y --name T --file FILE` | yes | — | load a saved `.trace` into trace `T` for a person to look at |

Shared flags: `--timeout SECONDS` (default 120) is how long **one step** may
take, in both forms; with `--project` the deadline for the whole process is
derived from it — a launch allowance, plus that many seconds per step, plus a
shutdown allowance — so a four-step `verify` waits well past 120 seconds.
A `plc trace` adds its job's `duration_s` on top, in both forms: `--timeout`
bounds the work around the recording, not the recording itself. A `plc test`
adds its `--within` the same way, when one is given.
`--json` prints the raw record. A `--project` run's record carries four
fields the other form has no use for: `ide`, `sync_dir`, `report_path`, and
`notes` — what the launcher had to say about the run rather than about the
work, such as a lock file it cleared or an exit code it cannot vouch for.
They are in the record and not only on stderr because the caller reading
the JSON is exactly the one who needs to hear about a cleared lock.
Only with `--project`: `--sync-dir D` (optional — this run's sync folder,
overriding the settings file and never written back), `--profile NAME` when an
install has several, `--report FILE` (left out, the report goes to
`%TEMP%\cdsint\<project name>-<hash of its full path>.json`, so two projects
that share a file name do not share a report), `--force-lock`, and
`--answer KEY=VALUE` (repeatable) for the IDE's own prompts. VALUE is a
`PromptResult` name spelled exactly — `OK`, `Cancel`, `Abort`, `Retry`,
`Ignore`, `Yes` or `No` — and any other spelling is refused with exit 2 before
an IDE starts. One `--project` run per project at a time: a second one on the
same project is refused with exit 4 while the first runs. The launch lock is
the operating system's, so a run that was killed takes it with it.

There is no `config` command. The settings are a text file next to the
project; **Settings** below is the whole of it.

**Every dialog of cdsint's own is answered by a flag, never guessed.** A question
with no flag behind it comes back as `needs_input` naming the flag you need, exit
code 1, and nothing in the IDE changed.

### When something reports `failed_objects`

That list names objects the command could not handle, and the run is not ok.
The usual cause is a type GUID this build of CODESYS emits that
`profiles/default.json` does not know: `classify_object` recognises nothing,
so the object is exported nowhere and counted nowhere.

`cdsint discover` is the diagnostic. It walks the same tree, prints it, and
names every type GUID no kind claimed:

```
cdsint discover
cdsint discover --project C:\p\line.project --install 3.5.21.40 --sync-dir C:\p\exported --json
```

The fix is a JSON edit, not a code change: append the GUID to the matching
kind's list under `guid_aliases` in `profiles/default.json` (the first GUID in
each list is the primary one; the rest are aliases other CODESYS versions
emit), then run `discover` again and the export after it.

`data.total` counts every object in the tree, so it is larger than the number
of files an export writes — property accessors, tasks and device modules are
skipped on purpose, and an object that vanished is only visible if they are
counted too. On one 229-file project `discover` reports 407.

### Three lines you cannot cross by accident

Disk wins. That cuts both ways: an import reads the sync folder as the answer to
"what should this project contain", and an export must not scribble over that
answer. Four situations are therefore refused rather than measured:

- **An empty sync folder.** No `.st` anywhere under it is not the answer
  "nothing" — it is a folder nobody has exported to, or the wrong folder — so
  `import` refuses it on all three routes (Scripts menu, `--target`,
  `--project`) instead of deleting every object in the project.
- **A file left mid-merge.** A file the import would send that still has a
  line starting `<<<<<<< ` followed later by one starting `>>>>>>> ` is an
  unfinished `git merge`, not code. `import` refuses the whole run on all three
  routes before changing anything, and names every such file in the message and
  in `data.conflicted`. A marker inside a line, in a string or a comment, does
  not count, and neither does a `=======` row on its own.
- **A copy that remembers where the original synced.** A `.project` copied
  somewhere else no longer carries the original's folder — that went with the
  settings move — but the settings file beside it might, so `--sync-dir`
  overrides it for one run without writing anything back. The folder that
  actually took effect is printed first and written into the report as
  `sync_dir`, because the flag says what was asked for and only the IDE side
  knows what was used.
- **A file you edited and have not imported.** `export` leaves it alone, names
  it in `data.pending_import`, and the run is not ok. Run `import` first, or
  delete the file if you did not want the edit. This one only applies when the
  sync folder has been synced from this machine before: the answer comes from
  `sync_cache.json`, which is local and gitignored, so a fresh clone has no
  record to compare against and the first export there writes.

`verify` contains an import, so it needs `-y` exactly as `import` does. Without
it you get the comparison, the count of what the import would have changed,
created and deleted, `needs_input`, exit 1, and an untouched IDE.

### Talking to a controller

The `plc` commands are the ones that touch a machine, so they are the only
ones with a permission layer in front of them, and the layer has two parts that
cannot stand in for each other.

- **The project has to allow it.** The `plc` key in the project's settings
  file is a list, and it recognises exactly `connect`, `download`, `trace`,
  `test`, `login`, `online_change`, `run` and `stop`:

  ```json
  { "plc": ["connect", "download", "trace", "login", "run", "stop"] }
  ```

  A command is allowed by the word of its own name; `plc login` by `login`,
  `plc login --method download` by `download` and `plc login --method
  online_change` by `online_change`, and `plc logout` by any one of those
  three. `download` thus allows both the `--project` download and the
  watcher's.

  A command that is not in the list comes back as exit 5, and the message
  names the file, what the list holds now, and what to add. This is a policy,
  not a wall — whoever can write the file can write this key — so the gate
  that actually stops a download is the `-y` below.
- **This call has to be confirmed.** `plc download`, `plc login --method`,
  `plc run` and `plc stop` need `-y`, the same `-y` as `import` and `verify`.
  Without it: what the command would do, `needs_input`, exit 1, controller
  untouched. A plain `plc login` and `plc logout` need none (a `-y` or
  `--no-boot-app` on a plain `plc login` is accepted and ignored), and `plc
  connect`, `plc trace` and `plc test` take none (a `-y` on those is exit 2).

Every `plc` command in the `--project` form also needs `--gateway`, and is
exit 2 without it: a
controller found by the project's device name can be the wrong one, and the
wrong controller passes every check — a download's read-back, a connect's
`MATCH`, a trace's samples. `--port` is the port behind it (11740 when left
out). The address is reached through one of the IDE profile's gateways:
`--gateway-name NAME` says which, and it is needed only when the profile has
more than one. Without it such a profile is refused with the names listed,
and a name the profile does not have is refused too. `-y` on `connect` or
`trace` is exit 2, since neither has anything to confirm.

`plc connect` has no `--target` form. The watcher lives inside an IDE, and
connect reads the controller through a connection of its own, which would take
the online session of whoever is using that IDE, so it always starts an IDE of
its own.

`plc download --target X -y --gateway IP --after COUNT` downloads through the
IDE that has the project open, so a deployment does not start an IDE of its
own for verify and another for the download. `COUNT` is the change count
`verify --target` reported (its last line, or the last `--json` record's
`changes`); if anything was changed in that IDE through cdsint since, the
download is refused and nothing is sent. So is an IDE that is logged in,
whoever logged it in: `plc logout` first, then verify again, since the logout
moves the count as well. The project's device node is aimed at `--gateway`
through the gateway `--gateway-name` picks, as the `--project` form does:
the open project is then marked changed, and saving it keeps that setting;
the notes say so. Otherwise it is the `--project`
download (full download, boot application, start, CRC read back and
recorded under the same controller entry), followed by a logout that is read
back: `data.logged_in` is `false`. Edits made by hand in the IDE are not
counted. `plc login --method download -y` (below) downloads too, but leaves
the application stopped and logged in and writes no CRC record.

`connect` and `download` end in the same comparison: the CRC the controller reports now,
against the one it reported right after the last `plc download` from this
project, kept in `<project>.cdsint-plc.json` beside the project, one entry
per controller. `MATCH` is the only answer that exits 0 — it means the
controller still holds what cdsint last put on it from here. `DIFFERENT`
means something else has been loaded since. `UNKNOWN` means there is no
record for this controller's `gateway/IP:port` (never downloaded to it that way from here,
the project was copied without its record, or the only record is an old
`project` entry from a download made without `--gateway`, which names no
controller and is ignored; one download to the address fixes it) or its CRC
could not be read, which is not the same as agreement. A download that leaves the application anything
but running is exit 1 as well, though its CRC is still recorded, since the
controller does hold it. Whether the *source* on disk still matches the
project is `compare`'s question, not this one's; a boot application built
offline changes its CRC on every compile, so it cannot serve as that answer.

Credentials come from `CDS_DEV_USER` and `CDS_DEV_PASS` in the environment,
never from a flag, a file or the report.

Both commands are built and were run end to end on 2026-09-06, against two
CODESYS Control soft PLCs under WSL, driven by CODESYS 3.5.21.40. No Lenze or
Delta controller has been tried, and the two ways of switching the credential
dialog off have only been checked on ScriptEngine 4.2.0.0 — on a version with
neither, `connect` refuses rather than hanging.

### Logging in and out, running and stopping: `plc login`, `logout`, `run`, `stop`

These four work on the application of the IDE a watcher is in, so they take
`--target` and nothing else: `--project` and `--gateway`, `--port` and
`--gateway-name` are exit 2. The IDE logs in wherever the project's device
node points, as its Login button does, and the result names the address the
node points at.

```
cdsint plc login   --target softplc
cdsint plc login   --target softplc -y --method online_change
cdsint plc login   --target softplc -y --method download
cdsint plc logout  --target softplc
cdsint plc run     --target softplc -y
cdsint plc stop    --target softplc -y
```

A plain `plc login` never changes the controller. It logs in only when the IDE
finds the working copy unchanged since its last download and the controller
holds that download. Otherwise it does nothing, exits 1, and says what
differs, with `data.methods` naming the `--method` values that would apply it.
That is a refusal to bring back to a person, not a flag to add: choosing
between a download and an online change decides whether the machine stops.

- `--method online_change -y` applies the difference by online change: the
  application keeps running and keeps its state (as measured, not checked:
  the result reports the state read back afterwards). It is refused, touching
  nothing, when the IDE says an online change cannot carry the difference, and
  it never turns into a download.
- `--method download -y` logs in with a full download and leaves the
  application stopped; `plc run -y` starts it.
- Both write the boot application so a restarted controller keeps what was
  put on it; `--no-boot-app` skips that. Both ask `-y` before anything
  connects, and both refuse when the application is already logged in: log
  out first.
- `plc logout` and `plc login` need `-y` of nobody. `plc run` and `plc stop`
  do, and neither logs in: not logged in is exit 1, pointing at `plc login`.
  Already in the asked state is success.

Each needs a word in the project's `plc` list (see above): `login`,
`online_change`, `run` or `stop`; `--method download` needs `download`, and
`logout` is allowed by any of `login`, `download` and `online_change`.

Every state the result reports (`data.logged_in`, `data.state`) is read back
from the application after the action. After a download or an online change
the controller no longer holds what the CRC record in
`<project>.cdsint-plc.json` says, so the entries recording the old CRC are
removed (all of them if the controller answered but its CRC would not come;
one that does not answer stops the command with nothing changed), and a
`plc connect` answers
`UNKNOWN` for a removed entry until a `plc download -y` records it
again.

**Credentials.** The IDE running the watcher does not have
`CDS_DEV_USER` and `CDS_DEV_PASS`; the CLI does, and forwards them in the
command it hands over (for these four and for `plc trace --target`). The watcher gives them to the IDE immediately before
each online call, because a logon dialog nobody answers holds the IDE for
good. The password is in no result, note, stdout or log; the user name is in
the notes. With either unset or empty
the CLI refuses the command before sending anything, exit 2: an IDE without
valid credentials can stop on its Device User Logon dialog, and nobody is at
a watcher to close it. A controller without user management needs them set
too. The command file that carries them is removed when the CLI stops
waiting, and the watcher rewrites the claimed copy without them as soon as it
has it. Three rare cases leave the password on disk under
`%LOCALAPPDATA%`. A watcher killed between
claim and rewrite leaves it until a later watcher start-up prunes the instance,
no sooner than `ABANDONED_AFTER_S` after the claim (docs/WATCHER.md section
2.1), and for good if none starts. A rewrite and
release that both fail leave it for as long as that watcher lives; it goes when
the watcher stops cleanly, or at a later start-up's prune if it dies. An IDE
whose Python has no `os.replace` (IronPython) sets the old copy aside as
`<id>.running.old` during the rewrite; if that will not delete, the command
is not run and its error names the file.

### Recording a trace: `plc trace`

```
cdsint plc trace --project C:\p\line.project --install 3.5.21.40 --gateway 192.168.1.5 --job C:\p\trace.json
```

records the variables a job file names, for as long as it says, from a
controller that is still holding this working copy's last download (`MATCH`,
as above; anything else stops the run and points at `plc download -y`), and
whose program has not been edited since (a working copy that differs from its
last download is refused the same way, because the login would put the edit
on the controller). It logs in without downloading, never starts or stops the application and never
writes a variable, so it takes no `-y` (one given is exit 2); the `trace` word in
the `plc` list is its whole gate. `--gateway` is compulsory: a controller
found by the project's device name can be the wrong one, and a trace from the
wrong controller looks exactly like a right one.

The job file is JSON:

```json
{
  "task": "MainTask",
  "variables": ["PRG_X.var", "GVL.speed"],
  "duration_s": 3,
  "out": "runs/first"
}
```

These are all the fields it may hold. The same table is what a refusal
prints, and a test holds this copy to it:

```
  task             a non-empty string; required. the cyclic IEC task to sample in
  variables        a non-empty list of distinct variable paths, without Application.; required. paths as read_value() takes them, e.g. PRG_X.var or GVL.var
  duration_s       a number greater than 0 and at most 86400 (a day); required. how long to record, in seconds
  out              a non-empty string; required. output path without extension; existing files are overwritten
  formats          a non-empty list of distinct words from trace, csv and txt; default ["trace", "csv"]. which files to save
  resolution       either "us" or "ms"; default "us". timestamp unit in the files
  every_n_cycles   a whole number of at least 1; default 1. sample every Nth task cycle
  min_complete     a number from 0 to 1; default 0.99. completeness below which the run fails
  max_gap_periods  a whole number of at least 1; default 20. a gap longer than this many sampling periods fails the run
  trigger          an object: "variable" a path, "edge" "rising", "falling" or "both", "level" a number, "post_samples" a whole number of at least 1; optional. stop by itself post_samples after variable crosses level on edge; duration_s is then the longest wait for that
  record_condition one variable path, without Application.; optional. a BOOL variable; record only the cycles where it is TRUE
```

`out` is relative to the directory you run `cdsint` in. An unknown field, a
missing required one or a value of the wrong kind is exit 2 before any IDE
starts. The run exits 1 when a variable's samples fall below `min_complete`
or a gap is longer than `max_gap_periods`, and the files are written anyway,
because the samples it did get are the evidence for why. Since the
controller holds the whole recording, a missing stretch is most likely cycles
the controller itself did not run, usually because its CPU was busy. On a
realtime controller that is rare and worth knowing; a soft PLC in a VM or
without a realtime kernel does it routinely, so there, loosen
`max_gap_periods` in the job. `data.variables`
has one row per variable with `samples`, `expected`, `complete` and `gaps`;
`data.files` names what was written.

**Known issue: a soft PLC in WSL2 records about 90% of `duration_s`.** WSL's
own time sync can slow the Linux clock that every WSL distro shares by up to
10%, while `date` still looks right (microsoft/WSL#12583). A runtime there
runs its tasks by that clock, so a 20 s recording holds about 18 s of
samples, every cycle present, and is judged complete. Nothing was lost: the
controller ran fewer cycles in those 20 s. A controller on its own hardware
records the full length. cdsint does not correct for it
(docs/trace-research.md 13.3).

A `trigger` records from the start, fires when its variable (a numeric one;
a BOOL or an enumeration is refused) crosses `level` on the `edge`, keeps `post_samples` more
samples and stops by itself; `duration_s` is then the longest the run waits
for that. A trigger that has not stopped the trace by then is exit 1, with
what was recorded still written, and `data.trigger.reached` says whether it
fired at all:

```json
"trigger": {"variable": "GVL.udiCount", "edge": "rising", "level": 5000, "post_samples": 2000}
```

A `record_condition` names one BOOL variable, and a sample is kept only in
the cycles where it is TRUE. Those samples are not one per cycle, so nothing
is judged against a count: `min_complete` and `max_gap_periods` are refused
beside it, `data.complete` is `null`, and each row's `expected`, `complete`
and `gaps` are `null` too. `trigger` and `record_condition` together are
refused.

The controller holds the whole recording in a ring it allocates when the
trace is downloaded, and it does not refuse a ring it cannot hold: a soft
PLC was measured allocating until the operating system killed it. So the
ring's cost, entries × (12 bytes + each variable's size), is estimated from
the types the controller reports, and a run over the settings file's
`trace_memory_mb` (default 256) is refused before anything is downloaded;
`data.buffer.controller_bytes` is the estimate. Raise the key only for a
controller you know has the memory.

A variable of an enumeration is recorded as its base type: `INT` unless the
declaration says otherwise (`) DINT;`), and the same for a library's type
such as `SMC_AXIS_STATE`. The base type comes from the trace configuration
the IDE saves before the download, since the value the controller reads back
(`E_Mode.RUN`) does not name it; `data.variables[].type` shows it, and a note
says which variables were enumerations. The files hold the numbers, not the
members' names. An enumeration whose base type the IDE does not report as
one of the twelve integer types is refused by name, and an enumeration cannot
be the `trigger` or the `record_condition`.

`--name T` records a trace object the project already has, as it is set,
instead of one made from the job. The job then holds only the run —
`duration_s`, `out`, and optionally `formats`, `min_complete` and
`max_gap_periods` — and any definition field in it is exit 2, pointing at
`trace apply`. A variable switched off in the IDE is not recorded, and the
notes say so. `data.trace` names the trace that recorded.

### Recording through an open IDE: `plc trace --target`

```
cdsint plc trace --target softplc --name T1 --job run.json
cdsint plc trace --target softplc --stop
```

With the project open and logged in to the controller, `plc trace` records
trace `T1` through that login, and answers when the recording is done. It
never logs in or out, so a session is left as it was; not logged
in is exit 1, saying to run `plc login`, and an application that is not running
is refused saying to run `plc run -y`. `--gateway`, `--port` and `--gateway-name` are
exit 2: the login already chose the controller. `--name` is required,
because CODESYS adds no object to an application that is logged in — make
the trace with `trace apply` while logged out, or use one of your own.

What it checks: the names resolve on the controller, the types fit, the ring
fits `trace_memory_mb`, the application is running, and `T1` is not already
recording (a trace you started by hand is refused, not taken over). It does
not read the controller's CRC — that needs a connection of cdsint's own,
and closing it can end your session — so `data.crc` is `UNKNOWN`;
`data.uptodate` says whether the working copy matches what was downloaded.

While it records, that IDE answers only `plc trace --stop`, `ping` and
`status`, and refuses other commands saying when the recording ends; `list`
shows it as `recording`. `--stop` ends the recording early: the first
command then answers with `data.stopped_early` (`after_s`, `why`), and
completeness is judged against the time it recorded. Closing the watcher in
the IDE ends it the same way.

### Testing on the controller: `plc test`

The unit tests run where the program runs, on the controller, in its own task
with its own types and timing. They are IEC code in the project, written
against the four files in `kit/cdstest/` (its README has a test program to
start from): each test calls `CdsTest_Check(name, ok, message)` or
`CdsTest_EqualDint(name, got, wanted)`, and the program sets `CdsTest.bDone`
when they have all run. `plc test` does not run them; it waits for `bDone`,
reads the results back, and turns them into an exit code:

```
cdsint plc download -y --project Line.project --install 3.5.21.40 --gateway 10.0.0.2
cdsint plc test --project Line.project --install 3.5.21.40 --gateway 10.0.0.2 --junit out\plc.xml
```

It asks what `plc trace` asks before it logs in, for the same reason: the
controller has to be running this copy's program, unchanged (CRC `MATCH`, the
IDE's download info, `is_uptodate`), and running, or the results are about
some other program. So `plc download -y` is the step before it, and it never
downloads, starts or stops anything itself. Exit 0 only when at least one test
ran, every one that ran was kept by name (the kit keeps 200), and none failed;
the summary names each failure with its message, and `data.cases` lists them
all. `--within` (default 30 seconds) is how long to wait for `bDone`.
`--junit FILE` writes the same results as JUnit XML for a CI system to show by
name; a run that stops before the results still writes it, as one failed test
that says why. `--project` only: it holds the script while it waits, which a
watcher may not do. The settings file needs `test` in its `plc` list.

Not yet measured on a bench: that `read_value()` reads these names as written
and how it shows a STRING, and that the kit compiles as written (SPEC 6.13).

### Trace objects and their data: `trace`

```
cdsint trace list  --target softplc
cdsint trace job   --target softplc --name T1 --out t1.json
cdsint trace apply --target softplc -y --name T1 --job t1.json
cdsint trace save  --target softplc --name T1 --out runs/t1 --formats csv,trace
cdsint trace show  --target softplc -y --name T1 --file runs/t1.trace
```

Five commands for trace objects in the project and what they recorded. None
of them talks to a controller, so none needs a word in the `plc` list.

**The IDE needs the CODESYS Trace package.** These five and `plc trace` work
through the script driver that package brings. Stock CODESYS 3.5.20 and
3.5.21 have it, and so does Lenze PLC Designer 4.0.1; DIADesigner-AX 1.8 and
1.10 and Lenze PLC Designer 3.24 do not. In an IDE without it each of them
stops before it touches the project or a controller, and prints two
commands. The first downloads the package with the CODESYS Installer, which
comes with stock CODESYS; no login is needed:

```
"C:\Program Files (x86)\CODESYS\APInstaller\APInstaller.CLI.exe" --downloadAddOn --targetDirectory C:\pkg --packageIds "[{\"Guid\":\"4e530ec4-2e4e-4639-b965-5b6267572c9b\",\"Version\":\"4.2.0.0\"}]"
```

It leaves `C:\pkg\CODESYS Trace 4.2.0.0.package`. The second installs that
file into this IDE, for example:

```
"C:\...\DIADesigner-AX 1.10\CODESYS\Common\PackageManagerCLI.exe" --profile="DIADesigner-AX 1.10" --install="C:\pkg\CODESYS Trace 4.2.0.0.package"
```

Run the install from an administrator prompt with the IDE closed, then
start the IDE again. Windows PowerShell mangles the quotes of both lines
unless they read `& "...\APInstaller.CLI.exe" --% --downloadAddOn ...`;
cmd and Git Bash take them as written. cdsint runs neither for you: the
install changes the IDE for every project opened there.

The `--packageIds` element has to name its fields `Guid` and `Version`
exactly. Any other shape (`Id`, `Item1`/`Item2`, `Key`/`Value`) makes the
installer download the all-zero guid and fail without saying why, and a
relative `--targetDirectory` fails as "Failed to download" too. The
CODESYS Store has no download page for the package that we found, so the
CODESYS Installer is the way in.

It has to be CODESYS Trace 4.2 or later, the first version with the script
driver. 4.2.0.0 asks for an IDE built on CODESYS 3.5.17 or later;
it was installed and tested in DIADesigner-AX 1.10, where `list`, `job` and
`apply` worked headless and the project built. A project saved in an IDE
that has it, opened in one that does not, asks once whether to upgrade its
storage format, and then opens with its traces and builds. In DIADesigner-AX
1.8, creating a trace with `--project` fails even with the package, through
a fault of that IDE's own that 1.10 no longer has (`docs/trace-research.md`
16).

- **`trace list`** names every trace object in the project, wherever it
  sits, with its whole path and what it records, as `trace job` would write
  it (`data.traces`). Use it to find a trace kept in a folder; `--name` and
  `--folder` take a name, the path's last part, not the path. An object it
  could not read is named in `failed_objects`, and the list is then not ok:
  a trace could be hiding behind it.

- **`trace job`** writes what trace `T1` records — task, variables,
  resolution, every-nth-cycle, trigger or record condition — as a job file.
  It has no `duration_s` and no `out`: add those two and it is a `plc trace`
  job. A variable switched off in the IDE is left out and listed in
  `data.left_out`; `data.usable` says whether `plc trace` would take it.
- **`trace apply`** makes `T1` record a job file's definition, replacing
  whatever it recorded before, or creates `T1` when there is none. It takes
  a `trace job` file or a full `plc trace` job. It needs `-y`, as `import`
  does, and saves the project as `import` does. A name that belongs to a folder or a
  POU is refused, and so is creating a trace while the project is logged in
  to the controller: CODESYS adds no object to an application that is online.
  An existing trace can be changed while logged in. `--folder F` puts a new
  trace in the existing folder named `F` in the active application. It never
  moves a trace: an existing trace already in `F` is changed there, and one
  that sits elsewhere is refused.
- **`trace save`** writes what `T1` recorded in this IDE (`--formats`, any of
  `trace`, `csv`, `txt`; default `trace,csv`) and judges the samples as
  `plc trace` does. Missing samples do not fail it: they are reported in
  `data.variables`, `data.complete` and `data.why`, because a trace started
  and stopped by hand with the IDE's default buffers keeps only its last few
  thousand samples.
- **`trace show`** loads a saved `.trace` into trace `T1` and opens it, so a
  person sees what an agent recorded. Loading replaces what `T1` records with
  the file's definition, which is why it needs `-y`; it never creates a
  trace, and does not save the project.

`save` and `show` have no `--project` form: recorded data lives in the IDE
that recorded it, and an IDE cdsint starts has none and nobody to see it.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | done |
| 1 | the command failed, or it needs a flag you did not give |
| 2 | the command line itself is wrong: flags that do not go together, a flag the command needs (any `--project` `plc` command without `--gateway`, `plc trace` without `--job`), a trace job file that is wrong, or no single live IDE matched |
| 3 | timed out with nothing to show for it |
| 4 | the project is open elsewhere (another IDE, or another `cdsint --project` run on it), `--install` matched no IDE, or the IDE would not start |
| 5 | the `plc` list in the project's settings file does not allow this command |
| 6 | the IDE is taken: another caller's changing command is queued or running in that watcher, so this one, which changes something, was refused rather than queued; nothing ran, and the same line later is the cure |

## Settings

Every setting for a project lives in one JSON file beside the project file,
named after it: `Line.project` sits next to `Line.cdsint.json`. Any editor
opens it, no IDE needed. It is a separate file from the download record
`Line.cdsint-plc.json`, because one is what a person decided and the other is
what a machine wrote down.

Only the keys somebody has decided appear in it. Everything else takes the
default below, and that default lives in one place in the code — so a file
like this is complete:

```json
{
  "plc": ["connect"],
  "sync_folder": "./sync"
}
```

| Key | Type | Meaning | Default |
|---|---|---|---|
| `sync_folder` | string | where the `.st` files live. A relative path (`./sync`, `../export`, `sync`) is relative to the directory holding the `.project`, however the IDE was started; an absolute path (a drive, a UNC share) is used as written | none — the first export asks |
| `plc` | list of strings | which PLC commands this project allows; only `connect`, `download`, `trace`, `login`, `online_change`, `run` and `stop` are recognised | `[]` |
| `debug` | boolean | write `sync_metadata.json` and the `*.log` files | `false` |
| `devices` | boolean | let `import` apply device settings and IO mappings (`.device` files) | `false` |
| `export_xml` | boolean | also export visualisations, alarms and text lists as XML | `false` |
| `backup_binary` | boolean | copy the `.project` into the sync folder on export | `false` |
| `safety_backup` | boolean | back the `.project` up before an import | `true` |
| `backup_name` | string | what to call those backups; empty means the project's own filename | `""` |
| `backup_retention_count` | integer | how many timestamped backups to keep | `10` |
| `save_after_import` | boolean | save the project after an import | `true` |
| `save_after_export` | boolean | save the project after an export | `true` |
| `auto_delete_orphans` | boolean | delete orphans without asking, as `--delete-orphans` does. An orphan is a file with no object behind it that the last sync here wrote and nobody has touched since; any other such file is kept and reported as waiting for import, and a fresh clone, with no sync cache yet, has no orphans | `false` |
| `trace_memory_mb` | integer | the most controller memory one `plc trace` may ask for | `256` |

**A file that is wrong stops the command.** A key cdsint does not know, a
value of the wrong type, a word `plc` does not recognise, broken JSON — any of
them and the whole command refuses, with the table above in the message. The
file is edited by hand, so a typo will happen; a setting that quietly does
nothing is worse than one that says so.

The first export or import of a project that has no file yet asks where the
sync folder goes and writes it — that one key, nothing else. With nobody at
the keyboard there is no dialog to answer, so the command comes back saying
which file to write and what to put in it.

## FAQ

**Nothing appears in the Scripts menu.** The ScriptDir differs per vendor; run
`cdsint installs` and compare with where the junction went.

**`cdsint list` says nobody is listening.** Run **Project_watch** once from the
Scripts menu. It arms a timer and returns immediately — the IDE is yours again
straight away. Running it a second time stops the listener.

**A `--project` run says the project is open in another process.** Something has
it open and CODESYS will not open it twice. Close that, or pass `--force-lock` if
you know the lock file is stale.

**A `--project` run stops on a prompt.** The IDE asks its own questions, and
cdsint does not answer them for you — a project saved by an older IDE asks
`UpgradeProjectConfirmation`, and saying yes rewrites its storage format so the
older IDE can never open it again. The keys are printed; answer the one you mean
with `--answer UpgradeProjectConfirmation=Yes`.

**Where do the settings live?** In a text file beside the project — see
**Settings**.

**Why is my FB `AUX` in `AUX_.st`, and my folder `IO: Inputs` in `IO_ Inputs`?**
A file or folder name cannot hold `< > : " / \ | ? *`, so each becomes `_`.
Windows keeps `CON`, `PRN`, `AUX`, `NUL`, `COM1`–`COM9` and `LPT1`–`LPT9`
(any case, with any extension) for devices, so a name that is one of those
before its first dot gets `_` after it. A new file is created as the object
`AUX` again; `MAIN_.st` stays `MAIN_`. Two objects that come out as one file
name (`AUX` beside `AUX_`, `IO: A` beside `IO_ A`) are refused by name; rename
one of them.

## Libraries: `Library Manager.libraries`

Each application's Library Manager is one text file beside its code,
`.../Plc Logic/Application/Library Manager.libraries`, one line per library:

```
library      Util, 3.5.19.0 (System)                        qualified_only
library      CAA Memory, * (CAA Technical Workgroup)        qualified_only namespace=MEM
placeholder  MyUtil = Util, 3.5.14.0 (System)
redirect     Standard = Standard, 3.5.18.0 (System)
# system     SM3_Basic = SM3_Basic, 4.20.0.0 (CODESYS)      resolved by SoftMotion profile 4.20.1.0
```

Add, delete or edit lines and run `import` (or `verify`). The version is what
the IDE writes: a fixed version pins it, `*` takes the newest installed.
`# system` lines are what the devices put there; they are shown, never
applied. A library that is not installed on this machine is not added, and
`failed_objects` names it. The next `build` cleans first whenever an
application's libraries changed since its last build, because a plain build
after a library change can report 0 errors for code it did not compile; it
remembers what each application was built with in `<project>.cdsint-build.json`
beside the project. SPEC 6.9 has the rules.

## Devices: `<name>.device`

Every EtherCAT master and every device below it (slaves, modules, SoftMotion
axes) is one text file, laid out like the device tree:
`CODESYS_Control_for_Linux_SL/EtherCAT_2/X5_7SEtherCAT_1.device`. So is every
other device with IO channels of its own, such as a controller's built-in IO
(`Device/BuiltIn/BuiltIn_DIO.device` on a Delta AX-8); the controller itself
is not.

```
device  65|766_0001000000000001|Revision=16#00000001
c1/1074855936 = 0                                   # Physical Address of the Slave
c1/1610743808 = 'x 1'                               # DC sync0 factor
c1/1627394048/Value = 6                             # Op mode
map c1/33554435 = Application.GVL_Axis.aDriveErrorCodes[1]  # Error Code, %IW5
```

Change a value or a `map` line and run `import`; delete a `map` line to unmap
the channel. Import applies it only when the settings file has
`"devices": true`: most device settings turn the next download into a full
one, and a full download stops the machine. Every write is read back, and a
value the IDE replaced is named in `failed_objects`. A slave's DC cycle times
are not in the file: they follow the master's `MasterCycleTime` times the
slave's DC factor, which is. Import never adds, removes or updates a device, and a
file for another device model is refused. After an import that changed a
device, `data.devices_changed` names them and `data.full_download` says
whether the IDE now needs a full download. SPEC 6.10 has the rules.

Which PDOs a slave sends is each PDO's `Sm` line, `-1` for unassigned.
Changing one makes import rebuild the slave's channel list as the Process
Data page does, so the channel keys on the `map` lines are renumbered and
the addresses of the slaves behind move. The surest file is an export of a
project where the change was made in the IDE, such as an older commit. Edited
by hand, the sync manager's `length` has to be changed with the `Sm` lines, or
the file is refused and nothing of it is written. The channel counts, the FMMU
length and the map keys are the IDE's to compute: a line left at its old
number fails the import naming the IDE's number, with the assignment made and
every variable kept on its channel. Then delete that one file and `export`.
Where the channel list cannot be rebuilt (a modular drive, an IDE without the
means) the message says to use the Process Data page.

After any device file is applied, import fails the device when its channels
do not add up to its assigned PDOs. To check a PDO change yourself, export
and compare the `%I` and `%Q` addresses in the comments of the *next* slave's
file; the `map` lines of the changed slave do not show it.

## Sync pragmas in `.st` files

An exported file may start with one or more `//% cds-text-sync.<key>=<value>`
lines. They carry what the ST text alone cannot say, and import reads them back:

- **`kind=<kind>`** is written only for kinds the text cannot express on its
  own — persistent GVLs, parameter lists, actions, interface methods. Without
  it, importing the file into a project that does not already have the object
  would recreate it as a guessed POU instead of the right kind.
- **`exclude_from_build`**, **`link_always`**, **`external_implementation`**
  and **`enable_system_call`** are the IDE's build attributes, the ones under
  an object's **Properties > Build**. They sync both ways: delete the line on
  disk and the next import clears the flag in the IDE.

Pragmas are stripped before content is compared, so a file that has none stays
in sync with no noise. Leave them alone unless you mean to change that
attribute.

## Type profiles (`profiles/default.json`)

Object-type GUIDs and per-kind policy live in this JSON file, next to the code
rather than in it, so teaching the engine about a new IDE build is an edit
rather than a change:

- **`guid_aliases`** maps each kind (`pou`, `gvl`, `persistent_gvl`, ...) to
  one or more GUIDs. The **first** is the primary one, used when creating an
  object; the rest are aliases — the different GUIDs other CODESYS versions
  emit for the same kind. When `cdsint discover` reports an unknown GUID,
  append it to the matching kind's list and run again. The sync cache rebuilds
  itself.
- **`sync_direction`** is the per-kind policy: `bidirectional` (the default),
  `export_only` (written to disk so git can see it, never read back or deleted
  from the IDE), `import_only`, or `disabled`
  (invisible to sync, which is where `device` and `device_module` sit).

## Layout

```
engine/     the sync engine and the bodies behind the menu entries.
            IronPython 2.7, standard library only.
cds/core/   the file protocol the IDE and the CLI talk over. Pure Python,
            runs on both sides, fully unit-tested.
cds/ide/    the listener, the stand-in UI, the status window, the IDE side of
            the headless launcher.
stub/       the three small files the IDE's menu scans.
cdsint/     the `cdsint` command. CPython 3.11+.
tools/      the maintainer's instruments; tools/README.md lists them.
profiles/   object-type GUIDs and per-kind sync policy, as JSON.
skills/     the manual an agent reads: skills/cdsint/SKILL.md.
docs/       SPEC.md is what it should be; WATCHER.md is how the listener works.
```
