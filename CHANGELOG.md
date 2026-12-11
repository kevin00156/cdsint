# Changelog

All notable changes to this project will be documented in this file.

---

### Unreleased — unit tests on the controller: `plc test`

- **`cdsint plc test` reads back the unit tests the program runs on the
  controller, and fails the run when one failed.** Nothing could run IEC
  tests in a pipeline: `build` says the code compiles, and nothing said it
  does what it should on the machine. The tests are IEC code in the project,
  written against the kit in `kit/cdstest/`, and the application runs them in
  its own task; `plc test` waits for `CdsTest.bDone`, reads the counts and
  each test by name, and exits 0 only when at least one ran and none failed.
  `--junit FILE` writes the results as JUnit XML, also when the run stops
  early. It asks what `plc trace` asks before logging in, because results
  from a program that is not this copy's say nothing about it; those checks
  now live in one place, `engine/plc_held.py`. The settings file needs the
  new word `test`. Not yet run against a real controller (SPEC 6.13).

### 0.7.3 (2026-12-04) — say when an open IDE kept the old toolbar dropdown

- **`cdsint link` and `cdsint update` say which IDEs still show the old Py
  dropdown because an IDE was open.** The swap to the three buttons waits
  until no CODESYS-family IDE runs, and 0.7.2 waited without a word: an
  update with nothing new to install does not ask for the IDEs to be closed,
  and an elevated `cdsint link` for Delta is usually run with one open, so the
  buttons simply did not appear. Each such IDE is now named, with what to do:
  close every IDE and run `cdsint link` again. Not under `--json`.

### 0.7.2 (2026-12-04) — toolbar buttons with their own icons, PDO import rebuilds channels

- **Importing a `.device` file that assigns or removes a PDO rebuilds the
  slave's channel list.** Import wrote the assignment and the sync manager
  lengths as plain values, the IDE kept the old channel list, and everything
  reported success: on a test bench every input behind the slave then read from
  the wrong address, the E-stop among them, and a later start crashed in the
  EtherCAT stack (#16). The assignment now goes through the EtherCAT plug-in's
  own save, with the same result as the Process Data page. Where that cannot be
  done, the file is refused and nothing of it is written. Verified on
  DIADesigner-AX 1.10 with `--project`; an IDE whose plug-in has no such save
  refuses.
- **Import fails a device whose channels do not add up to its assigned PDOs**,
  whatever the file changed, and also when an earlier version left it so: an
  import that used to pass on such a device now exits 1. The fix is the slave's
  Process Data page.
- **The toolbar gets export, import and watch buttons, each with its own
  icon, instead of one dropdown marked "Py".** The dropdown's icon is fixed
  inside the vendor's scripting plug-in, and it said nothing about cdsint. The
  plug-in also reads named script commands, with icons, from a `Script
  Commands` folder beside ScriptDir; `cdsint link` now makes that folder a
  junction onto `stub\`, which holds their `config.json` and icons, and
  `cdsint toolbar` puts the three commands on the toolbar. Watch is a
  terminal. Upgrading needs nothing more than `cdsint update` with the IDEs
  closed: the `cdsint link` it runs replaces the dropdown with the three
  buttons where it stands, whether the install or you put it there, and does
  nothing else, so a button you removed stays removed. An IDE open at the
  time is swapped by the next `cdsint link` or update. Delta keeps ScriptDir
  inside Program Files, so its buttons need `cdsint link` from an elevated
  shell, as its menu always has. A real `Script Commands` folder somebody
  already has is left alone and named.

### 0.7.0 (2026-11-24) — download through the open IDE, built-in IO in git

- **`cdsint plc download --target`.** A deployment ran `verify --project` and
  then `plc download --project`, each starting its own IDE and loading the
  project, about half a minute apiece, when the user already had that project
  open in an IDE with a watcher. Now `verify -y --target X` and `plc download -y
  --target X --gateway IP --after COUNT` do it in that IDE. `COUNT` is the new
  change count verify reports (the watcher counts every command that changes
  something, and every project opened there); a download whose count is stale
  is refused, so it cannot download what another caller imported after your
  verify. verify itself now fails when another caller's command landed between
  its steps. The download is also refused when the IDE is logged in (`plc
  logout` first; cdsint never ends a login it did not make). It aims the
  project's device node at `--gateway` as the `--project` download does, which
  marks the open project changed; nothing on the node could tell where a login
  goes. Otherwise it is the `--project` download, CRC record included, and it
  logs out again afterwards.
  This reverses the part of SPEC D8 that refused `plc download` in the
  watcher; `plc connect` is still refused there. `--project` downloads are
  unchanged.

- **A command that changes something is refused, not queued, while another
  caller's command is in that IDE.** Several agents can drive one IDE, and an
  import that waited its turn behind another agent's import ran on the project
  that agent had just changed, with nobody told. Now `import`, `export`,
  `build`, `verify`, `trace apply`, `trace show` and every `plc` command but
  `plc trace --stop` exit 6 at once when another caller's changing command is
  queued or running there, naming that command, since when, and the pid and folder it
  came from; nothing is run. `ping`, `status`, `compare`, `discover`, `trace
  list`, `trace job` and `trace save` still wait in line. Exit 6 is new.
- **A controller's built-in IO gets a `.device` file, so its mapping is
  in git.** Only an EtherCAT master and the devices below it had one, so a
  Delta AX-8's `BuiltIn_DIO` and `BuiltIn_Pulse_Encoder` were mapped by
  hand in the IDE after every rebuild. Outside a master, every device with
  an IO channel of its own now has a file, laid out like the tree
  (`Device/BuiltIn/BuiltIn_DIO.device`), and `import` applies it under the
  same `"devices": true`. An AX-8 controller itself has no channel, so its
  run mode, FTP and network settings stay out. Every `.device` file's first
  line now reads `# cdsint device settings.`, so the first export after
  updating rewrites that line in every device file.

### 0.6.2 (2026-11-16) — a .device file names every channel

- **A `.device` file names every channel, so an unmapped module can be
  mapped from the file.** Only channels with a variable had a line, so a
  freshly added IO module's file held no channel at all and mapping it meant
  clicking through the IDE. Export now writes each channel with no variable
  as a commented-out line with its name and address,
  `# map c1/33554434 =   # DI0, %IX206.0`; delete the `# `, type the
  variable, and import maps it. Being a comment, it is never read, so files
  written before mean the same. The first export after updating rewrites
  every device file that has an unmapped channel.

### 0.6.1 (2026-11-16) — sync fixes, and modular EtherCAT couplers

- **The watcher's status window no longer opens off the screen.** It
  reopens where it was last dragged, and that spot was trusted blindly: on a
  laptop that remembered x=1904 on a 1920-wide screen the watcher ran with
  its window out of sight and, having no taskbar button, nothing to find it
  by. A remembered spot is now used only while the whole window fits on a
  screen that is still there; otherwise it opens in the IDE's corner again.
  Takes effect when the watcher restarts.
- **The modules of a modular EtherCAT coupler get their `.device` files.**
  Under an ICP DAS EC4-EP21 on DIADesigner-AX 1.10 the modules hang under a
  `Port 1` node that is not a device, and the device pass stopped there, so
  `export` wrote the coupler's file and none of its modules', and `import`
  could not reach them either. The walk below a master now goes through
  such a node, which becomes a folder: `Slave_1/Port 1/Slave_2.device`.
  Paths of devices found before are unchanged. Takes effect on the next
  command; the watcher need not restart.
- **A command no longer lands in a project the IDE opened after you picked
  it.** An IDE's id keeps the name of the project open when its watcher
  started, so `--target Plant-1234` copied from `cdsint list` still reached
  that IDE after someone opened another project in it. An `import -y` sent
  there with the first project's sync folder would have deleted every object
  of the second that the folder lacks, because disk wins. Now an id given to
  `--target` is refused once its IDE holds another project, and the refusal
  names the project to target instead. Every command also carries the
  project the CLI saw, and the watcher refuses it, running nothing, when the
  IDE has another one open by the time it takes the command, which covers a
  project opened in the second between the two. `ping`, `status` and `stop`
  are not checked. The CLI's half works at once; the watcher's half needs
  the watcher restarted.
- **An export cut short no longer leaves half a `.st` in the sync folder.**
  A headless export killed by its timeout, or an IDE that crashed while
  writing, left the file it was on half-written, and since the disk is the
  truth the next import pushed half a POU into the project. The same held
  for `.libraries`, `.device` and native `.xml` files, and a native file
  being replaced was briefly not there at all. Now every one of them is
  written beside the target as `<name>.tmp` and swapped in with one
  rename, so the folder holds the old file or the new one; a `.tmp` left
  by a killed run is gitignored, never read as an object, and overwritten
  by the next export.
- **A project-level POU whose file moved into an application is made again
  there, not moved.** Import paired the file with the object by name and
  moved it with `obj.move`, and the IDE can keep compiling an object moved
  across applications where it was, so the build did not match the code.
  It now deletes the project-level object and creates one from the file
  inside the application, as it already did between two applications. The
  new object has a new GUID; nothing cdsint keeps is keyed on it. A move
  between project-level folders is still a move.
- **Importing a second persistent variable list fails by name instead of
  hanging.** CODESYS allows one per application and answers a request for a
  second with a modal dialog, which nobody presses in a headless run, so
  the import waited out its timeout. Import now looks in the application
  first, folders included, creates nothing, and lists the file in
  `failed_objects` with the name of the list already there. Another
  application's list, or a child application's, does not count.
- **Import refuses a file left mid-merge.** After a `git pull` that stopped on
  a conflict, import took the `<<<<<<<` and `>>>>>>>` lines as the POU's code,
  and the build errors pointed at the markers instead of at the unfinished
  merge. Now an import that would send any file still holding a conflict
  refuses the whole run before changing anything in the IDE, on every route,
  and names each such file (`data.conflicted`). A marker inside a line, in a
  string or a comment, is not a conflict.
- **Compare says when a file is not UTF-8.** A GVL saved from an ANSI editor
  on a Chinese-locale PC was listed as changed with no word of why, and import
  then refused it. Now compare's line for it ends with "not UTF-8 text; save
  it as UTF-8" and its row in `data.changes` carries the same text as
  `problem`; import's failure for that file uses the same words. What counts
  as changed is the same as before.
- **An object named like a Windows device gets a file a clone can have.** An
  FB called `AUX` was exported as `AUX.st`, which Windows 10 writes to the
  AUX device and git on Windows 11 refuses to index, so the POU was missing
  from every colleague's clone. The rule now: a name that, before its first
  dot and in any case, is `CON`, `PRN`, `AUX`, `NUL`, `COM1`–`COM9` or
  `LPT1`–`LPT9` gets `_` after it, for `.st` and `.xml` files, folders,
  applications, devices and `.device` files alike (`AUX` is `AUX_.st`, a
  folder `COM1` is `COM1_`); a new object made from such a file or folder is
  named without the `_`, and a name like `MAIN_` keeps its `_`. Every other
  name keeps the file it had. And a folder like `IO: Inputs`, whose file name
  is `IO_ Inputs`, is now found by that name: a new file inside it went into
  a second folder `IO_ Inputs` made beside it. Two objects that come out as
  one file name (`AUX` beside `AUX_`, `IO: A` beside `IO_ A`) are refused,
  both named, instead of one standing for the other.

### 0.6.0 (2026-11-09) — log in and out, run and stop, from the watcher

- **The install puts a script dropdown on each IDE's toolbar.** Reaching
  `Project_watch` took three menu levels unless someone added the button by hand
  in Customize, once per IDE version. `irm/setup.ps1` now runs the new `cdsint
  toolbar`, which adds it to the IDE's `.opt.tbar` and keeps the original beside
  it. With an IDE open, or one never opened, it says what to run later and the
  install still succeeds. `cdsint update` does not run it, so a button you removed
  stays removed; uninstalling leaves the button, which can't be told from one added
  by hand.
- **`cdsint plc login`, `logout`, `run` and `stop` with `--target`.** An agent
  that needed the application logged in (to record a trace) or out (to change
  what only an offline project can) used to stop and wait for a person to press
  Login or Logout in an IDE nobody was at. Now it can do both, and start and
  stop the application, with the state read back from the application after
  each. They take no `--project`, `--gateway`, `--port` or `--gateway-name`:
  the IDE logs in wherever the project's device node points, and the result
  names the address the device node points at. This reverses SPEC D8's "the
  watcher never logs in or out"; the reason is in D8, and `plc connect` and
  `plc download` are still refused in the watcher.
- **A plain `plc login` never changes the controller.** A `Keep` login applies
  any difference by itself, so it logs in only when the IDE finds the working
  copy unchanged since its last download and the controller's `Application.app`
  header agrees with it (a controller someone else downloaded to, or one
  holding no application, would otherwise be downloaded to without a prompt).
  When it does not, it does nothing and exits 1 with `data.methods`, the
  `--method` values that would apply the difference. That is a failure, not
  `needs_input`: choosing between a download and an online change decides
  whether the machine stops, and is a decision for a person, not a flag to add.
- **`plc login -y --method download` and `--method online_change`.** The first
  logs in with a full download and leaves the application stopped; the second
  applies the difference by online change, only when the IDE says one can
  carry it, never as a quiet download, and reports the state read back
  afterwards. Both write the boot application unless `--no-boot-app`, and both
  refuse an application already logged in. An online change with nothing
  different is a plain `Keep` login. The CRC record now loses only the
  entries recording the CRC the controller held before the change, or every
  entry if the controller answered but that CRC would not come (one that does
  not answer stops the command with nothing changed), so a later `plc connect` cannot say `MATCH`
  for a controller holding something else.
- **Four new words in the `plc` list**: `login`, `online_change`, `run` and
  `stop`. `logout` is allowed by any of `login`, `download` and
  `online_change`. **`download` now also allows `plc login --method
  download`**: one word for the same act, so a settings file that allowed
  `download` allows the watcher's download to whatever controller the device
  node points at.
- **The device login is forwarded from the CLI's environment.** For these
  commands and the watcher's `plc trace`, the CLI copies `CDS_DEV_USER` and
  `CDS_DEV_PASS` into the command it hands the watcher, and refuses the
  command before sending anything (exit 2) when either is unset or empty,
  a controller without user management included; the watcher hands them to the IDE, with the logon dialog switched off,
  immediately before every online call: a dialog nobody answers holds the IDE
  indefinitely, and credentials handed over earlier went stale. The
  password never appears in a result, note, stdout or log (the user name does,
  in the notes); the watcher rewrites its claimed
  command file without them as soon as it has it, and the CLI removes its file
  whenever it stops waiting. Three rare cases leave the password on disk: a
  watcher killed between the claim and the rewrite (it goes at a later
  watcher start-up's prune, no sooner than `ABANDONED_AFTER_S`, and stays if
  none starts), and a rewrite and release that both fail (it stays while that
  watcher lives, and goes when it stops cleanly or at a later start-up's prune
  if it dies), and under IronPython a set-aside `<id>.running.old` that will
  not delete (the command is not run, and its error names the file).
- **The watcher's `plc trace` refusals point at the new commands**: not logged
  in says to run `plc login`, not running says to run `plc run -y`.
- **A command that worked now says what came of it.** Its one-line summary
  ends `messages`, in `--json` and in the printed output, for every script
  command. Until now only a failure's summary reached the caller, so "already
  logged in; nothing was done" could not be told from a login that happened.
- **A result read while the watcher was still putting it in place is waited
  for.** On Windows that read was refused with `PermissionError`, and the CLI
  died with a traceback after a `plc login --method download -y` that had
  downloaded. The CLI now reads again until its timeout.
- **The credential note says `credentials for <user> handed over`**, in every
  form: it said "logging in as" on a run, a stop or a connect that logs in to
  nothing.
- **A controller file that could not be fetched is reported on one line**,
  without the line break inside the IDE's own words.
- **A task period in µs reads in DIADesigner-AX and older PLC Designer.**
  `plc trace` refused and `trace save` left completeness unjudged with "an
  interval cdsint cannot read: … Unit u'\xc2\xb5s'": the XML parser those IDEs
  ship reads UTF-8 bytes as Latin-1, and refuses a task named in Chinese
  outright. Inside an IDE the task configuration is now parsed by .NET's
  XmlDocument, checked in DIADesigner-AX 1.8 and 1.10, PLC Designer 3.24 and
  4.0.1, and CODESYS 3.5.21.40.
- **A trace of a direct address no longer stops the watcher in a dialog.**
  Saving a trace that records `%QD3` or any name the IDE's symbols do not
  hold ends in an OK-only box, "The csv export encountered some problems with
  unknown variables/parameters"; in the watcher it was modal, `plc trace`
  waited in it before and after the recording, and the caller timed out. Each
  save now logs that box instead, and the trace editor's warning for each
  such variable ("Unknown variable '%QD3' exported…") goes into `notes`
  (`plc trace`) or the printed output (`trace save`). The samples were and
  are recorded. The watcher has to be restarted to pick this up.

### 0.5.2 (2026-10-14) — the missing-Trace hint says how to download the package

- **The hint for a missing CODESYS Trace package now says how to download
  it.** The CODESYS Store has no download page for the package that we
  found. The refusal now prints the CODESYS Installer's `APInstaller.CLI.exe
  --downloadAddOn` line that fetches CODESYS Trace 4.2.0.0 into `C:\pkg`,
  then the install line pointed at that file. docs/REFERENCE.md names the
  two ways `--packageIds` fails without saying why.

### 0.5.1 (2026-10-14) — IDEs without the CODESYS Trace package are told how to get it

- **An IDE without the CODESYS Trace package is told so.** Every `trace`
  command and `plc trace` work through that package's script driver, which
  DIADesigner-AX and Lenze PLC Designer 3.24 ship without. There each of
  them used to die on "'NoneType' object has no attribute 'create'"; now
  each stops before it touches the project or a controller, and prints the
  `PackageManagerCLI.exe` command that installs the package into that IDE,
  with its profile filled in, and says to download the package from the
  CODESYS Store. cdsint does not run it. What was tested:
  docs/REFERENCE.md.

### 0.5.0 (2026-10-13) — trace objects in and out of an open IDE

- **`cdsint trace list`** names every trace object in the project with its
  whole path, its task and what it records, in either form, so a trace kept
  in a folder can be found by name.
- **`trace apply --folder F`** puts a trace it creates into the existing
  folder named `F` in the active application. An existing trace is never
  moved: one elsewhere is refused.

- **`cdsint trace job` and `trace apply`** move what a trace records between
  a trace object and a job file. Pick the variables in the IDE's trace, run
  `trace job`, add `duration_s` and `out`, and it is a `plc trace` job; or
  hand `trace apply -y` a job and the trace in the project records it. A
  variable switched off in the IDE is left out and listed. Both work in
  either form; apply saves the project, as import does, and creating a
  trace while the project is logged in is refused with the reason.
- **`cdsint plc trace --target X --name T --job run.json`** records trace `T`
  through the login already open in that IDE, and answers when the
  recording is done; it never logs in or out. `plc trace --target X --stop`
  ends it early, and the report says so in `stopped_early`. While it
  records, that IDE answers only `--stop`, `ping` and `status`, and `list`
  shows it as `recording`. The controller's CRC is reported as `UNKNOWN`
  there, and whether the working copy is up to date as `uptodate`.
- **`plc trace --name T`** in the `--project` form records a trace the
  project already has, as it is set; with `--name` the job holds only the
  run. The report names the trace that recorded in `trace`.
- **`cdsint trace save` and `trace show`**, with `--target` only: write what
  a trace recorded in the open IDE, with the same completeness report
  `plc trace` gives but without failing on it, or load a saved `.trace` into
  a trace the caller names (`-y --name T`) so the person at the IDE sees it.
- **Known issue:** a soft PLC in WSL2 records about 90% of `duration_s`,
  with every cycle present. WSL's own time sync can slow the Linux clock the
  runtime runs by (microsoft/WSL#12583); a controller on its own hardware
  records the full length. See docs/REFERENCE.md.

### 0.4.1 (2026-10-12) — the import pre-flight works in the watcher

- **An import from the watcher is refused while the project is logged in
  to a PLC.** The check that says so before anything is compared never
  worked there: CODESYS's online API refuses every call made from the
  watcher's timer, once the script that started the watcher has returned,
  and the check took that refusal for "nothing is logged in". The import
  went ahead and failed object by object with nothing saying why. The menu
  and the `--project` form were never affected.

### 0.4.0 (2026-10-06) — code is Structured Text only

- **An abstract method is a `.st`.** One added in the IDE as abstract has
  no implementation, and was taken for a graphical one and written as
  native XML. Importing that XML opened "Select Implementation Language for
  Pasted Objects": a headless run hung on it until killed, and in an open
  IDE, answering it turned the method into an ordinary empty one without
  `ABSTRACT`.
- **Graphical implementations are no longer synced (breaking).** A POU,
  method or action in LD, FBD, CFC or SFC is exported as its declaration
  only, and its body is left alone. Members of such a POU are no longer
  saved and put back around a native re-import.
- **An old `<Name>.method.xml` or `<Name>.pou_xml.xml` fails its import by
  name.** Run export, which writes the object as a `.st`, then delete the
  file.
- **Code on disk for an object that cannot take it fails by name.** It used
  to be skipped, and every later compare reported a difference.

### 0.3.0 (2026-09-29) — version, a way to take it out, and enumerations in a trace

- **`plc trace` records enumerations.** They used to refuse the whole run,
  because the value read back (`E_Mode.RUN`) names no size. The base type
  now comes from the trace configuration the IDE saves before the download,
  so a library's enumeration works too, and the variable is recorded and
  reported as that type. The files hold the numbers. An enumeration still
  cannot be the trigger or the record condition.
- **`cdsint version`** prints which cdsint this is, where it runs from and
  whether `setup.ps1` put it there, and the Python and Windows versions. The
  bug report template asks for that one paste instead of three commands.
  `cdsint --version` prints its first line.
- **`setup.ps1 -Uninstall`** undoes the install: every IDE's Scripts menu,
  the `cdsint` command, the downloaded body and the state beside it. It runs
  the body's own new `cdsint unlink` first and deletes nothing unless that
  worked, so a menu is never left pointing at a deleted body. A cdsint
  older than 0.3.0 has no `unlink`; `cdsint update` first.

### 0.2.1 (2026-09-29) — a relative sync folder outside the project

- **Every relative `sync_folder` is relative to the project file's
  directory.** Only `./...` used to be; `../export`, `..` or `sync` was
  resolved against the IDE's working directory, so it worked when the IDE was
  opened by double-clicking the `.project` and failed with "Access to the
  path is denied" when it was started from the Start menu. `cdsint status`
  reports the resolved folder instead of the path as written. What the
  first-run dialog writes is unchanged.
- **The skill had exit 2 for `plc` backwards.** It said passing
  `--gateway` was the mistake; leaving it out is.

### 0.2.0 (2026-09-28) — fixes from a review of the sync, update, PLC and watcher paths

**What changes for you**

- **Every `plc` command needs `--gateway`.** `connect` and `download` joined
  `trace`: a project that finds its controller by device name can reach the
  wrong one, and a download to the wrong controller passes its own
  read-back. Records are filed under `gateway/IP:port` only, so two rigs at
  one address behind two gateways keep a record each; an entry filed under
  "project" by an older version names no controller and is not read, so the
  first `connect` after upgrading answers UNKNOWN until one `plc download -y`.
  A profile with more than one gateway is refused rather than guessed at;
  `--gateway-name NAME` says which one reaches the controller.
- **Orphans are only files the last sync left untouched.** A file no object
  claims is deleted (by `--delete-orphans` or `auto_delete_orphans`) only when
  the sync cache knows it and it has not changed since. Anything else --
  a file written for import to create, an edit made after its object went
  away -- is kept and reported as waiting for import. A fresh clone, with no
  cache, has no orphans.
- **Install and update take only what CI tested, and check it.** A release
  now carries `cdsint-<tag>.zip`, its `.sha256` and `setup.ps1`; `cdsint
  update` and `setup.ps1` install that archive only when its SHA-256 matches.
  The one-line install moves to `releases/latest/download/setup.ps1`, which
  works from the first release made with this change. `-Version main` still
  installs the branch, unverified, and says so.
- **One headless run per project at a time.** The default report is named
  after the project's full path, the job file is private to the run, and a
  second run on the same project is refused with exit 4 while one runs.
- **`--answer` takes only the IDE's PromptResult names** (OK, Cancel, Abort,
  Retry, Ignore, Yes, No) and a typo exits 2 naming them.
- **A trace job's `duration_s` must be finite and at most a day.**

**Sync**

- **An import records what it applied in the sync cache.** An IDE edit made
  after an import used to be reported as "waiting to be imported", and
  importing then overwrote it.
- **An import moves an object whose file moved on disk.** It used to ignore
  the move, and the next export recreated the old file and deleted the moved,
  edited one. A delete in one application and a new file of the same name in
  another are no longer paired as a move.
- **Export no longer deletes the files of objects it skips on purpose**
  (import_only kinds, visualizations with `export_xml` off).
- **Two objects that resolve to one file are both named** instead of one
  silently writing over the other, and the pair no longer stops every other
  file being created on import or swept as an orphan on export.
- **A folder exported under a device renamed since keeps its objects on
  import**; they used to be deleted and created again from their files.
- **An orphan that could not be deleted is named in the result**, and the
  export is not ok.
- **A second `compare` still reports an IDE-side edit**, XML objects
  included.
- **A `.st` that cannot be read, or text the IDE refuses to take, fails its
  import by name**; both used to count as unchanged. So does a graphical POU member that could not be recreated,
  and a property's GET/SET bodies now survive a native re-import.
- **A file that differs from the IDE only in form** (CRLF, a trailing
  newline) is no longer Modified on every run.
- **Paths are compared ignoring case**, as Windows does, so a case-only
  rename no longer offers its own file for deletion.
- **The sync cache is written atomically**, and an alarm group or alarm
  configuration is hashed on what it says, not only its name. Inside the
  IDE the old cache is set aside rather than deleted while the new one goes
  in, so a save a virus scanner blocks or a crash cuts short keeps it.
- **An edit to the file of an object export could not read survives** the
  export after the object is readable again; it used to lose its cache
  entry and be written over.
- **`compare` on a project with nothing to sync no longer crashes**, and
  builds the folder hashes once instead of once per object.

**Controller**

- **A download refuses to run when it cannot read what the controller holds
  first** -- a listing that fails too is not "nothing loaded" -- fails
  when the record of what it left cannot be written, fails when the application is not running afterwards, and says
  the controller may be stopped when anything fails after the login -- or
  when a headless run with a download in it is killed.
- **Controller files are read under the active application's name**, and
  each working copy gets its own fetch workspace. A CRC that could not be
  read is said in the fetch's own words, not as "has no .crc".
- **`plc trace` only trusts an `is_uptodate` that is a real true or false**,
  and a dialog is only confirmed by a real `true`, never by a truthy string
  such as `"false"`. `-y` on `connect` or `trace`, which read none, is
  refused.
- **The first-run folder dialog keeps the rest of the settings file.** It
  used to replace it with the one key it chose, taking a `plc` list with it.
  A settings file saved with a BOM (Notepad) is read instead of refused.

**Watcher and headless**

- **A queued command carries a deadline** and is answered "not run" past it,
  so a command whose caller was killed cannot fire later.
- **A crashed IDE's registration is told from a live one** by its process,
  the CLI stops waiting on an IDE that died, and a busy one is named as busy.
- **Stop during a command waits for the command**, a lost busy heartbeat no
  longer lets another IDE clear a running command's directory, and a
  command file that cannot be read is set aside as `.bad`.
- **A headless IDE dies with the cdsint that started it** (a Windows job
  object), and after a kill the `.~u` lock is cleared only when that IDE
  opened the project.
- **The launch lock is the operating system's**, so a killed run takes it
  with it, and two runs that find it free can no longer both take it.
- **An IDE that went quiet but still runs is said to be not answering**,
  maybe busy with a build of its own, rather than stopped.

**Install and update**

- **`setup.ps1` never deletes the old install before the new one is in
  place**, checks for Python 3.11 before downloading anything, prints no
  success line when linking failed, and leaves the caller's shell settings
  as they were. Over an existing install it refuses while an IDE runs, as
  `cdsint update` does, and `-List` never downloads or replaces a body.
- **`cdsint update` says it could not list the running programs** instead
  of a traceback, and changes nothing.
- **`cdsint update` always relinks the menus**, from the new install rather
  than the old code in memory. A pip failure, or a staging folder that would
  not delete, used to stop it before `stub\body.path` was written. A cut
  download or a corrupt archive is said in words.
- **The daily release check can no longer fail a command**, and a check
  dated in the future no longer silences it until that date.

**CI**

- **The IDE side is compiled by a real Python 2.7**, a test reads it for
  Python-3-only APIs, the core tests also run on Python 3.11, and a release
  waits for all of it.

### 0.1.1 (2026-09-25) — one-line install, cdsint link

- **Install is one line and no clone.** `irm .../setup.ps1 | iex` downloads
  the newest release, links every IDE and now pip-installs the `cdsint`
  command itself; README leads with it. It no longer calls `exit` when run
  through `iex`, which closed the user's shell window.
- **`cdsint link` puts the install in every IDE's Scripts menu**, and is how
  an IDE installed after cdsint gets it: `setup.ps1` runs it, `cdsint update`
  runs it after every update and when there was nothing to update, and every
  command says once a day which IDE's menu does not reach this install. What
  used to be PowerShell with no tests is `cdsint/link.py`. A real directory
  at `ScriptDir\cdsint` is no longer deleted: it is named and left alone.

### 0.1.0 (2026-09-25) — plc trace, libraries and devices as text, self-update

- **`cdsint update` installs the newest release, and every command says when
  there is one.** Only for an install `irm/setup.ps1` downloaded; a clone
  updates with `git pull` and never checks. The check asks GitHub at most once
  a day, prints one line on stderr, and says nothing under `--json` or when
  GitHub cannot be reached. The update refuses while any CODESYS-family IDE is
  running, unpacks the new tree beside the old one and swaps it in by two
  renames, so a failed download leaves the old one as it was (SPEC D17).
- **`irm/setup.ps1` installs the newest release, not `main`.** `-Version
  main` still gets the branch. The body moves to `%LOCALAPPDATA%\cdsint\body`:
  the old layout put it straight into `%LOCALAPPDATA%\cdsint`, and replacing
  it deleted the registrations of the IDEs that were listening along with it.
  Run from a 0.0.1 install, the script removes what the old layout left there;
  run `pip install -e` on the new path afterwards, as it says.
- **A pushed `v*` tag publishes a GitHub release**, after the tests pass, with
  that version's section of this file as its notes. The job refuses a tag that
  is not `SCRIPT_VERSION` and a section still headed "Unreleased".

- **`cdsint plc trace` records named variables from a controller, with
  nobody at the IDE.** A job file names the task, the variables and how
  long; the command logs in without downloading, records, saves `.trace`
  and `.csv`, and judges from the timestamps whether any cycle is missing.
  A `trigger` (numeric variable, edge, level, samples after) or a
  `record_condition` (one BOOL variable) are optional. The trace object
  lives only in memory as `cdsint_trace` and the project is never saved.
  It needs the word `trace` in the settings file's `plc` list, and
  `--gateway`, because a controller found by name can be the wrong one.
  What it refuses, and why, is in SPEC 6.8; the measurements behind it are
  in `docs/trace-research.md`.
- **A login that changes nothing can still download, and `plc trace`
  checks for that first.** Measured on the bench: a login with
  `OnlineChangeOption.Keep` downloads the whole application, without
  asking, when the IDE's `.compileinfo` and `.bootinfo_guids` are missing
  beside the project, even while cdsint's own record says `MATCH`. The
  command now compares the code and data identities in `.bootinfo_guids`
  with the ones in the controller's `Application.app` before it logs in.
  With those files present, the same login applied a program edited in
  memory and a remapped IO channel by online change, and a changed EtherCAT
  cycle by a full download that left the application stopped; so the
  command also refuses a working copy whose application is not up to date
  with its last download (`docs/ethercat-research.md` 5.2).
- **Libraries are a text file an agent can edit.** Each application's Library
  Manager is exported as `Library Manager.libraries`, one line per library,
  placeholder or redirection, and `import` applies an edited file through the
  script API, reading every change back. It was `export_only` XML before,
  and importing that XML only ever merged. A library that is not installed
  is not added and is named in `failed_objects`; the devices' own libraries
  are listed as comments and never touched; a Library Manager is never
  created or deleted by import. An old `Library Manager.library_manager.xml`
  in the sync folder becomes an orphan. `build` now cleans first when an
  application's libraries changed since its last build, remembered in
  `<project>.cdsint-build.json`, because a plain build after a library change
  can report 0 errors without compiling (`docs/library-manager-research.md`,
  SPEC 6.9).
- **EtherCAT device settings are text files an agent can edit.** Every
  EtherCAT master and every device below it is exported as `<name>.device`:
  the ReadWrite parameters (cycle time, DC, station addresses, startup SDO
  values, PDO entries, axis scaling) and the variables mapped to its
  channels, keyed by connector and parameter identifier. `import` applies
  edits through the script API and reads them back, only when the settings
  file has the new key `devices: true`; the result carries
  `devices_changed` and `full_download`. Native XML stays out: importing it
  duplicated the whole tree (`docs/ethercat-research.md`, SPEC 6.10).
- **The controller holds the whole recording.** The IDE stops fetching
  samples while its main thread is held up, measured at 13 s on a busy
  machine, so the ring on the controller is sized for the whole recording.
  The controller allocates it at once and does not refuse one it cannot
  hold (a soft PLC was killed by the operating system), so the estimate is
  held to a new setting, `trace_memory_mb` (default 256).
- **`system.delay()` has a second registered place on the IDE side**,
  `cds/ide/hold.py`, for the recording's wait, and only under `--noUI`
  (SPEC D5).

- **An edited native-XML object imports headless.** A trace, a
  visualisation, a text list, a task configuration: any object stored as
  native XML that already existed in the project failed to import in the
  `--project` form, because the IDE asked which objects to overwrite
  (`PromptImportConflict`), and that multiple-choice prompt cannot be
  answered by `--answer`. The failure was named, never silent, but it was
  every time. Every native import now passes a handler that answers
  "replace", which is what `import -y` asked for. Checked on CODESYS
  3.5.21.40 and DIADesigner-AX 1.10 by editing a trace object's XML,
  importing it and exporting it back; the sample project's export listing
  and `discover` counts are unchanged.

### 0.0.1 (2026-09-22) — moved into cdsint

**The tool became a product with its own repo.** The code came out of
`kevin-cds-text-sync` (branch `fix/member-creation-parent-resolution`, commit
`9aa9886`) and moved here unchanged in behaviour; that repo keeps the history
up to that commit. Version numbering restarts at `0.0.1` — the `k1.x` line was
a fork of upstream `cds-text-sync` and does not carry over. Nothing compares
that number against a project any more — the version stamp went with the move
to a settings file, below — so the renumbering costs nobody a prompt.

- **No engine file does more than one job any more.** The three modules that
  came across at over a thousand lines each — the managers, the "utils", the
  compare engine — are twenty one-job modules now (`object_kind`,
  `object_paths`, `managers_*`, `st_text`, `ide_attrs`, `change_detect`,
  `object_create`, `device_remap` and so on), and the two oversized tools
  are split the same way. Every statement moved verbatim: on two real IDEs
  (CODESYS 3.5.21.40, DIADesigner-AX 1.10) the export listing's SHA-256s,
  `discover`'s counts and a full `verify` came out identical before and
  after each step. PRINCIPLES 2's exemption for moved files is gone with
  them: `tests/test_size_limits.py` fails on any file over 400 lines, refuses
  a module named `utils`, `helpers`, `common` or `misc`, and keeps the
  functions still over 60 lines as a debt table that may only shrink.
- **Every text file is opened with `io.open`, newline untouched.**
  `codecs.open` is deprecated on CPython 3.12+ and the test run printed the
  warning 157 times. Each call passes `newline=""` both ways, because
  `codecs.open` never translated newlines and `io.open` would — on Windows
  that would turn every `\n` written into `\r\n` and change the bytes of every
  `.st`. Verified by the same two-IDE listing comparison.
- **A `--project` run refuses before it starts an IDE when the install is not
  a clone.** `pip install .` without `-e`, or from a git URL, ships the
  packages and nothing else; the IDE side then died inside the IDE on the
  missing type profile, which read as an IDE bug. Exit 4, with the fix
  spelled out.
- **The performance probe's compare mode works again.** With the compare
  engine split, `entry_export` no longer pulled in the import-side modules
  the probe table names, so a compare run refused on a table that was right.
  Both entry bodies are imported before the probes go in, whatever the mode.
- **The repo is in English, and carries nothing that belongs to one machine.**
  The spec, the watcher doc and the Claude instructions are translated with
  their section numbers unchanged; the construction tickets, the duplicate
  agent-workflow doc, the machine-specific worker rules, the code of conduct
  template and the old repo's version history are gone; the tests no longer
  use a customer's name as their non-ASCII fixture; the README has its
  conventional name and the maintainer's instruments are in `tools/README.md`.

- **The engine's parallel paths came down to one each.** Export and compare
  had carried the same thirty lines twice, with a comment in one copy asking
  whoever edited it to remember the other. Every `.st` and `.xml` file this
  writes is byte for byte what it wrote before: two real IDEs, two real
  projects, 229 objects each, and the SHA-256 of the whole listing unchanged
  at every step.

  - **Classifying an object.** One `resolve_object()` answers "what kind is
    this, where does its file go, and is it written at all" for both
    directions (`engine/classify.py`). When the two disagreed, compare saw
    "no disk file" for something export never writes, called it an orphan,
    and the next import deleted it.
  - **Picking a manager.** One rule, not two. Export asked for a dedicated
    manager first; import saw a `.xml` suffix and went straight to native, so
    a device was handled by one manager on the way out and another on the way
    back. That cost nothing only because of which methods ConfigManager
    happened not to override.
  - **Walking the sync folder.** One walk and one set of skip rules
    (`engine/sync_dir.py`). The orphan sweep did not skip `__pycache__` and
    never consulted RESERVED_FILES, so it could offer to delete a file the
    new-file scan refuses to see.
  - **Reading an IDE object.** One `name_of`, `kind_of`, `parent_of`,
    `children_of`, `guid_of`, `child_named` (`engine/ide_read.py`) instead of
    a private version in each of four modules, with three different sentences
    for "it will not say its name".
  - **Writing a text file.** POU and property export ended in twenty-five
    identical lines; they now say only how the content is built.
  - **The native-XML round trip.** Three callers each named their own temp
    file for the same "export it, read it back, delete it".

- **Long functions became lists of steps.** `perform_import_items` was 256
  lines and nine levels deep; it is four named passes and an order
  (`engine/import_items.py`). `build_project` was 343 lines and seven deep;
  working out which line a build message points at is now pure text in, text
  out, with 26 tests and no IDE (`engine/build_log.py`). `ensure_folder_path`
  makes a folder once and says so when it cannot, instead of four attempts at
  one thing and a `None` the caller carried on with.

- **The engine stopped going looking for the IDE.** `projects`, `system`,
  `online` and `PouType` are handed in from the entry body's own namespace
  (`engine/entry.py`'s `borrowed()`). Four resolvers used to search the
  caller's globals, then `__main__`, then every loaded module until something
  looked close enough — a hunt for an object the caller was already holding,
  and a way to pick up a dead one from a previous run. `import __main__` and
  `sys.modules` no longer appear in `engine/` at all.

- **Three silent failures that had been costing real work.**
  - A property whose accessors could not be read was hashed as if GET and SET
    were empty. The previous run had computed it the same way, so the two
    matched, the cache said "identical", and the export skipped it.
  - `_hash_content` answered an error with `""`, and `NativeManager.export`
    tests `old_hash and old_hash == new_hash` — which `""` makes false
    forever, so that file was reported "updated" on every single export and
    nothing said why.
  - A fourth strategy for finding `PouType` scanned `sys.modules` in a module
    that never imported `sys`; the NameError went into a bare `except: pass`.
    Measured on both IDEs, the strategy that actually fires is the one that
    reads the script's own namespace.

- **`codesys_ui.py` says out loud that it needs WinForms.** The module-level
  `clr.AddReference` was wrapped in a bare `except: pass`, and every class in
  the file subclasses `Form` — so a "tolerated" failure raised NameError one
  line further down, with a message about nothing. It raises a sentence now,
  and the second dialog path that reached into `__main__` is gone.

- **Bare `except:` came down in every engine file that had any**, and
  `engine/entry_build.py` and `engine/codesys_ui.py` are at zero. The count is
  the `ALLOWED` table in `tests/test_bare_excepts.py` and nowhere else -- a
  number repeated here would be one more thing to keep in step, and this
  paragraph got it wrong the first time. `tests/test_names_resolve.py` is new
  and asks pyflakes which names do not resolve, with the IDE's globals listed
  by name — two NameErrors reached a real IDE during this work because a
  filter wide enough to hide `system` was wide enough to hide a typo.

- **Every kind of thing now happens in one place.** The two layers this repo
  wrote had grown a habit of answering the same question twice, and each copy
  was a place for the next change to be forgotten:

  - **Running a command.** The watcher and the headless launcher each held
    their own "run it, and turn what came back into a result record". A field
    added to one was a field missing from the other. It is
    `cds/ide/entries.py` `answer()` now, and both callers are one line.
  - **Building a result record.** Three producers wrote one by hand, and the
    shortest carried three of the twelve fields — so `cdsint/report.py` read
    every field defensively and could not tell a value that is legitimately
    null from a producer that forgot it. One constructor, and the printer
    indexes.
  - **The command line.** Twelve subcommands were described across seven
    tables and an `if/elif`; adding one meant finding all seven, and the
    failure that came of missing one was not "unknown command" but a flag
    that parsed and then quietly did not reach the IDE. One `COMMANDS` table
    in `cdsint/flags.py` now, one row per command.
  - **Which directory each IDE scans for menu scripts.** The installer
    carried a copy of `cdsint/installs.py`'s vendor table, and the two
    disagreed for months about whether the machine-wide ScriptDir needs an
    elevated shell — it does not, measured. `irm/setup.ps1` runs
    `cdsint installs --json` and keeps no paths of its own.
  - **Printing.** Five files printed, so `--json` could not be honoured
    anywhere: a caller parsing stdout got prose on stderr with nothing to
    attach it to. Everything goes through `cdsint/report.py`, and the
    launcher's warnings ride back on the record as `notes`.
  - **The exit codes.** `cds/core/exits.py` holds the table both sides read,
    and a test checks it against SPEC 4.3. The IDE side used to define two of
    them again, which is the one thing the launcher's exit-code comparison
    cannot notice: both halves can be equally wrong and still agree.

  Three things a caller can see changed with it. **`--install` naming no IDE**
  printed a traceback and exited 1; it prints one sentence, lists what is
  installed, and exits 4. **Flags that do not go together** are all exit 2 now
  — one of them (`--profile` without `--project`) was exit 1, which tells the
  caller the command ran. **`compare --json`** gains `data.changes`, one row
  per differing object with `name`, `path` and `state`; the per-object answer
  used to be readable only by parsing `stdout_tail`.

  Two real bugs came out with it. A body that asked a question while it loaded
  reached the real message box rather than the stand-in, because the dialogs
  were swapped in after the file was exec'd — under `--noUI` that is an IDE
  frozen on a window nobody can close. And a `verify` step refused by the
  project's `plc` list came back as exit 1, which tells the reader to fix a
  flag when the fix is a word in a file.

- **The settings moved out of the `.project` and into a text file beside it.**
  They lived in the project's own properties, which only a running IDE can
  open. That one fact meant changing a boolean needed an IDE, reading the
  settings needed an IDE, and every new project started from nothing — and it
  had grown four ways in (the Properties grid, a Settings window, a `config`
  command, the first export's dialog) and three mechanisms that existed only to
  hold it up. All of that is gone. `Line.project` now sits beside
  `Line.cdsint.json` — one text file, any editor:

  ```json
  { "plc": ["connect"], "sync_folder": "./sync" }
  ```

  Only the keys somebody decided appear in the file; the defaults live once, in
  the code. Reading it is the only validation and every path goes through it, so
  an unknown key, a wrong type, a word `plc` does not recognise or broken JSON
  stops the command and prints the whole table — a hand-edited file gets typos,
  and a setting that quietly does nothing is worse than one that says so.

  What went with it: `cdsint config`, the Settings window and the status
  window's button that opened it, the computer-name stamp and its mismatch
  dialog, the tool-version stamp and its mismatch dialog, `--force` (which only
  ever answered those two), and `tools/grant_plc.py`. `--sync-dir` is optional
  now: it overrides `sync_folder` for one run and is never written back, so
  pointing it at a copy is safe — it was compulsory only because a copied
  `.project` carried the original's folder inside it, and it no longer does.
  The old `cds-sync-*` properties are not read, not migrated and not removed;
  a project already set up is asked for its folder once more.

  Two things the move uncovered and fixed. `build` counted the project's
  applications from a flag the last export had written, so the first build
  after a second application appeared skipped the chooser, compiled the active
  one and reported success with `--app` doing nothing; it walks the tree every
  build now, and a `--app` naming an application that is not there is a
  failure rather than a different build. And the engine's logger read the sync
  folder through a `projects` name that does not exist in that module, so the
  `NameError` went into a bare `except` and debug logs quietly stayed in
  `%TEMP%`; the folder is passed in now.

- **Six hundred lines nobody could reach are gone.** The compare window, the
  side-by-side diff viewer and the `.diff/` folder they wrote to were only ever
  opened from a Scripts-menu entry that the move removed, so no user could get
  to any of it — while a SPEC rule and a test went on guarding that path.
  `compare` on the command line stays; `git diff` on the exported text is the
  side-by-side view now. `tools/Project_resources.py` and `img/` went the same
  way: nothing reached the first and nothing referenced the second.
- **`discover` is a command.** It was a script in `tools/` missing the three
  lines that put the install root on `sys.path`, so **Execute Script File**
  failed on its first import and there was no other way in. It is the one
  diagnostic for an object that never reached the disk and said nothing about
  it, so it now has both command forms like any other: it walks the tree, says
  what each object was recognised as, and reports every type GUID no kind in
  `profiles/default.json` claimed in `data.unknown`, with the run not ok. The
  fix for an unknown GUID is a JSON edit, and the output says so.
- **`Project_perf_probe.py` is `tools/perf_probe.py`.** The prefix is what puts
  a name in the IDE's Scripts menu, so a maintainer's profiler wearing it looked
  like a feature to click. Only the three stubs carry it now (PRINCIPLES 12).
- **The sync folder can be changed again.** It was set on the first export and
  then unreachable: `Project_directory.py` had gone and there was no other way
  in. Editing the settings file is that way now (above); the first export still
  asks when there is nothing to read.
- **The version number lives in one place.** `pyproject.toml` carried a copy of
  `SCRIPT_VERSION` kept honest by a test; it reads the constant directly through
  `[tool.setuptools.dynamic]` instead, and the readMe no longer prints a number
  at all. A release is one line and a tag.
- **The readMe says the things the move dropped**: the `//% cds-text-sync.*`
  pragmas and what each one does, `profiles/default.json` and its two tables,
  the `tools/` scripts and how to run each, how to install the skill, and what
  to unpick when upgrading from `kevin-cds-text-sync`. Two links in
  `docs/AI_WORKFLOW.md` had pointed at readMe sections that never came across;
  `tests/test_doc_links.py` now walks every in-repo link and anchor in the docs.

- **The IDE's Scripts menu listed eleven entries, and there was no way to hide
  them.** The menu is a recursive scan of ScriptDir for `.py`, so every module
  had to live at the top level, be named `.pyw` to stay out of the list, and be
  loaded through `imp.load_source`. The bodies now live in `engine/`, outside
  ScriptDir, and only three small stubs sit where the IDE scans. Ordinary imports
  replace the loader, which also removed the last `imp` call — a module CPython
  3.12 no longer ships.
- **The command is `cdsint`**, installed from `pyproject.toml`, replacing
  `python cli/cds_ide.py`. The instance directory moved to
  `%LOCALAPPDATA%\cdsint\instances`; a watcher started before the move is
  invisible to the new CLI, and restarting it is the whole migration.
- **An agent that could build could also download to the machine.** There was
  nothing between `cdsint` and a PLC but the absence of a command; the probe
  script that knew how to log in, write a boot application and start it was one
  copy away from being one. `plc connect` and `plc download` are now that
  command, and they are the only two with a permission layer in front of them:
  the `plc` list in the project's settings file says whether this project
  allows the action at all (exit 5 if not), and `-y` says the caller means
  this call. There is no `--target` form, because the watcher lives in an
  IDE somebody is using and a login would take their online session. Both
  commands end in the same check, which is the reason to have them: the CRC the
  controller holds now, against the one the last download from this project
  left there. Only `MATCH` exits 0 — `DIFFERENT` means something else has been
  downloaded to the machine since, and `UNKNOWN` means there was nothing to
  compare, which is not agreement. Credentials come from `CDS_DEV_USER` and
  `CDS_DEV_PASS` and reach no command line, file or report.

- **The check those two commands exist for compared two files that are not the
  same file.** It built a boot application offline and held its `.crc` against
  the controller's. On the bench that answered `DIFFERENT` every time, for two
  independent reasons. The artefacts differ: the controller's `.app` is 2118764
  bytes, the offline one 2098340, with 1.68 million bytes unalike. And the
  offline value is not a property of the source — a four-byte identity is
  stamped into every 64 KB block, and the compiler mints a new one whenever the
  project has been written to, which the `--project` form does on every run when
  it sets `cds-sync-folder`; two identical `plc connect` runs a minute apart
  built `128DBA21` and `59B20109`. The comparison is now the controller's own
  CRC against what the last download from this project left on that controller,
  recorded in `<project>.cdsint-plc.json` beside the project, one entry per
  controller. `MATCH` therefore says "this controller still holds what cdsint
  put on it from here" and not "the controller is running this source": an
  edited POU nobody downloaded leaves it at `MATCH`, and `compare` and `verify`
  are the commands that read every object to answer the wider question. Neither
  command compiles anything now, which took `connect` from about 105 seconds to
  about 65. In exchange `download` gained the self-check it had been missing:
  it reads the controller's CRC before and after, and a value that did not move
  means nothing was written, however quietly the login returned.

- **A compare between an edit and an export threw away the edit.** The
  dirty-file guard reads one thing: the sync-cache entry saying what the
  disk held at the last sync. `find_all_changes` rewrote the cache with
  only the objects it found unchanged, so every object it reported as
  *different* lost its entry — and it runs before the Confirm Import
  dialog, so `compare`, `verify`, and an `import` nobody confirmed all
  left the next export free to overwrite an unimported edit, reporting
  `ok` with nothing pending. Entries for objects this run could not
  rewrite are now kept. (The compare dialog's own export had the mirror
  problem, fixed the same way and then deleted with the dialog above.)
- **A headless run could answer with the previous run's report.** The
  report path is stable across runs by design, so an IDE that hung on a
  dialog and wrote nothing left the last run's file to be read: it
  carried `intended_exit`, the run counted as finished, and `verify`
  passed on numbers from a run that had already happened. `run()` now
  removes the report before launching, as it already truncated stdout
  and stderr. Two more on the same path: `--sync-dir` that would not
  stick was swallowed into a `False` and the commands ran against the
  folder the project file carried, and Ctrl-C left the `--noUI` process
  running with no window, holding the project's lock.
- **A killed IDE's lock file is only cleared when it is ours to clear.**
  `--force-lock` means "go ahead anyway", not "that lock is mine", so a run
  started with it and then killed on timeout used to remove a lock file that
  another IDE really did have the project open behind — and the next run
  opened the same project alongside it. The launcher now records whether a
  lock was there before it started: if it was, the lock is left alone and the
  reason says so in `notes`, and the next `--project` run needs
  `--force-lock` once more. Same when the killed process does not actually
  die.
- **CI runs on Windows and Linux, not one of them.** Windows is where the IDE
  lives; Linux is the only place a Windows path handled with `os.path` can
  fail, which is why every run before this was red. Both jobs green is now
  what an acceptance means.
- **An object the IDE will not describe no longer gets a duplicate.**
  Its `.st` looks like a file nobody owns, so import created a second
  object for it or moved an unrelated orphan onto it; export has refused
  to delete orphans under the same conditions since D13. The withheld
  filenames are reported in `data.not_created`.
- **The version stamp is gone, and so is the warning it produced.** It was
  written into the project after the save rather than before, so it never
  survived a headless run at all and every run therefore warned about a
  version mismatch — a warning that is always wrong is a warning nobody
  reads. The mismatch dialog went with the settings move above, and D15 says
  the disk format does not change without a major version, so there is
  nothing left for a stamp to guard.
- **A safety backup that could not be made no longer lets the import run.**
  `engine/backup.py` answered every kind of trouble with the same `None`: no
  project open, project never saved to disk, save refused, copy refused — and
  the caller read that `None` as "no backup was asked for" and went on to
  change the project, which is the one thing a safety backup exists to
  prevent. `create_safety_backup()` now hands back `(filename, error)` with
  exactly one of the two set, both `None` only when the settings genuinely
  asked for no backup, and import refuses with `ok: false` on an error.
  End-of-sync saving is the other half: saving and copying were an `if/elif`,
  so with `cds-sync-backup-binary` on the only save was the one buried inside
  the copy, and a save that failed still left the previous copy in place
  looking like a fresh backup. They are two calls now, and
  `finalize_sync_operation()` returns the reason either one did not happen —
  which both import and export report, export separating the export itself
  from the save so the reader does not go hunting for a bad export.
- **The performance probe could not start, and its table had gone stale.**
  `tools/perf_probe.py` called `resolve_projects()`, a function the engine
  deleted when `engine/entry.py`'s `borrowed()` replaced the four resolvers,
  so the probe stopped at a `NameError` before it measured anything. Three
  more rows named things that are not there: `resolve_projects` itself, and
  `ConfigManager.update` and `ConfigManager.create`, methods that class has
  never defined. A row that matches nothing does not fail — it measures
  nothing and prints nothing, and a cost ranking that does not mention a
  function reads as a function that cost nothing. `install_probes()` now
  names every unresolved row and installs no probes at all rather than
  producing a report with holes in it, and the tables live in
  `tools/perf_tables.py` where `tests/test_perf_probe.py` reads them against
  the real engine, so the next rename fails in CI instead of in a report.
- **The last three flag reads that behaved differently on the two runtimes.**
  `hasattr(obj, name) and obj.name` swallows every exception on IronPython 2.7
  and only `AttributeError` on CPython 3, so a property that raises reads as
  False inside the IDE and crashes the import outside it — and it costs two
  crossings into .NET where one would do (PRINCIPLES 3). The two in
  `update_object_code` are `ide_flag()` now, which is the function written for
  exactly this. The third was inside a branch that could never run:
  `find_object_by_name` took a `parent_name` to break a tie between objects
  sharing a name, and its one caller passed its own local `parent_name` as the
  *first* argument, so the tie-break never ran once. The parameter and the
  branch are gone, and `ALLOWED["engine/codesys_utils.py"]` in
  `tests/test_bare_excepts.py` drops from 11 to 10 with the bare `except:`
  that lived in it.
- **The size limits have a test now, and the hash has one at all.**
  PRINCIPLES 2 said what hard means — no new file starts over 400 lines, no
  file already over it gets longer — and nothing enforced it, so the sentence
  sat there while three engine files went past 1000 lines.
  `tests/test_size_limits.py` is the ratchet, in the shape
  `test_bare_excepts.py` proved: one table of the files over the limit and
  one of the functions over it, each at the length it is today, and an entry
  that goes either way fails. The tables are the count; no other file carries
  a copy. `tests/test_hash.py` covers `calculate_hash`, which decides whether
  a `.st` changed and had no direct test — the case it pins is a comment with
  Chinese in it, which is where the two runtimes could have parted company.

Behaviour that was in `main` but never released:

- **Export and compare each rejected every cache entry the other wrote.** Both
  read and write `sync_cache.json` under the same keys, but derived
  `disk_mtime` independently: `int(st.st_mtime)` on the export side, a float
  from `os.path.getmtime()` on the compare side. NTFS stamps almost always
  carry a fraction, so on a real 148-object project the export side accepted
  100% of its own entries and the compare side accepted 0%. Because the two
  alternate in normal use, whichever ran last left the cache in a format the
  next one could not read, and every run re-processed every object. One
  `file_signature()` helper now feeds both, reporting milliseconds as an int:
  whole seconds would miss an edit made inside the same second, and a float
  would make cache equality depend on `repr()` surviving a JSON round trip.
- **One operation saved and copied the project two or three times.** Import
  ended with `finalize_import()`, which saved and — with
  `cds-sync-backup-binary` on — copied the whole `.project`; then its caller
  called `finalize_sync_operation()`, which did it again. Export copied the
  binary before and after, to the same filename, so the second copy just
  overwrote an identical first. On a 9.7 MB project each copy is a CODESYS save
  plus a full file copy, and they ran *after* the completion popup, which is why
  the tool looked like it kept working long after it said it was done.
  `finalize_sync_operation()` is now the single owner of end-of-operation
  saving. Import keeps two saves on purpose: the safety backup has to capture
  the state before the import.
- **"Time elapsed" measured the operator, not the sync.** The timed region
  spanned blocking dialogs and ended before the final save, so an 83-second
  export was overstated at one end and understated at the other. Prompts go
  through `timed_prompt()` and their duration is subtracted; the final save
  moved inside the measured region.
- **Almost all of an unchanged export was spent proving nothing had changed.**
  461 objects, 99.6% cache hits, 13.4 seconds, one object actually exported —
  and 5.0 of those seconds went to four helpers reading the same property off a
  live CODESYS object two to six times per call. The cause is that
  `hasattr(o, n) and o.n` is two crossings into .NET, not one. Each property is
  now read once. `update_application_count_flag` was another 1.63 seconds
  fetching its own copy of the project tree for a flag export never reads; the
  count now falls out of the classification the export already does.
  Ancestor paths are memoised per ancestor, turning ~300 root walks into ~44 on
  a 150-object project, and `test_read_budget_per_object` pins the ceiling so
  the next regression fails a test instead of showing up as seconds.
- **New diagnostics.** `tools/cache_doctor.py` replays both cache-hit
  predicates against a sync directory offline, so "is the cache working at
  all?" no longer needs CODESYS open — it is what found the `disk_mtime`
  split. `tools/perf_probe.py` wraps the real engine functions in place
  and runs a real export, compare or import, ranking them by exclusive time.
- **A byte-order mark at the head of a `.st` file was imported as code.** The
  sync folder is read as plain UTF-8, so a BOM — which Windows editors add
  without being asked, PowerShell's `Out-File` and Notepad among them — arrived
  as a U+FEFF in front of `PROGRAM`, and import wrote it into the POU. On the
  bench the untouched `PLC_PRG.st` with a BOM in front of it imported with
  `updated: 1` and `ok`, and took the build from 0 errors to 6. The comparison
  had the matching half of the problem: such a file never equalled what the IDE
  held, so every compare reported it and every import rewrote the POU with the
  mark still there. `read_sync_text` now reads the sync folder — one reader,
  `utf-8-sig` — and the six places that opened those files themselves go
  through it. Nothing here writes a BOM, so this only ever drops somebody
  else's.

- **The documentation and the tests were gone through for things that had
  stopped being true.** No behaviour changed here, but a good deal of what a
  reader was being told did. The spec carried a "status" line per decision — a
  snapshot with no expiry date, and thirty-two of them had drifted into saying
  the opposite of the code, down to a test count that was off by six hundred;
  where the code stands is what this file and `git log` are for, and the spec
  says what the thing is. The construction order it also carried went to
  `docs/history/`. Three documents gave three different line counts for the
  stubs, none of them right, and two said `list` takes `--target`, which it
  has never done. The `tools/` section named three of the nine instruments.

  On the test side: one stand-in per thing the IDE hands the engine, in
  `tests/fakes.py`, replacing six copies of some of them that had begun to
  disagree with each other; the three files that had grown past the size
  limit are split; and two rules that stopped at a directory boundary —
  `print_function`, and the one concurrency model — now reach the instruments
  in `tools/` that run inside an IDE. `profiles/default.json`
  keyed its notes by list position, so inserting a GUID moved a note onto a
  different one without a word.

  Two things a user can feel, both of them the price of the above. **The
  first sync after this runs slowly once.** `sync_cache.json` is trusted only
  when it was built against the same type profile, and the check is a CRC of
  the whole of `profiles/default.json` — so the two explanatory keys added to
  that file invalidate every cache exactly once, and the next export or
  compare re-classifies every object before the speed comes back. **And
  `tools/call_tree.py` now has to be run from a checkout.** Its parser reads
  the `// === IMPLEMENTATION ===` separator from `engine/codesys_constants.py`
  instead of holding a second copy of it; copying the three call-tree files
  somewhere on their own no longer works.

- **A running IDE can be driven from a terminal at all.** This is the feature
  the rest of the list is built on. **Project_watch** (Tools > Scripting) arms
  a timer and returns immediately, leaving a listener in the IDE, and `cdsint`
  then runs export, import, compare and build in it from any shell without the
  project being closed. Run **Project_watch** a second time, or `cdsint stop`,
  to shut the listener down.

  **The script must end, or the IDE is unusable.** `system.delay()` pumps
  repaints and posted messages but not mouse and keyboard, so a script that
  loops leaves the window looking alive and refusing every click — measured
  with real clicks on CODESYS 3.5.21.40 and confirmed by hand on
  DIADesigner-AX 1.10. The listener therefore lives on a WinForms timer hung
  on the IDE's own message loop, which still ticks on the UI thread, so
  nothing about the object-model calls changes. Between commands the IDE is
  genuinely free; while a command runs it is busy, exactly as it is when you
  run the script from the menu yourself.

  **The dialogs are answered by flags, never guessed.** A question with no
  flag behind it comes back as `needs_input` naming the flag, exit 1, and
  nothing changed in the IDE. `compare` reports counts and the per-object
  differences instead of opening a picker. One directory per IDE holds the
  file protocol, so several IDEs can be driven at once: `list` shows them and
  `--target` picks one by instance id or project name. `Project_import.py`
  reports its two give-up paths through `system.ui` rather than `print`, so a
  cancelled import cannot look like a successful one.

---
