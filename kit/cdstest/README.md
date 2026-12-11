# cdstest: unit tests that run on the controller

`cdsint plc test` reads back unit tests that the program runs on the
controller itself, in its own task, with its own types and timing. These four
files are the kit those tests report through. Copy them into the
application's folder in the sync folder and run `cdsint import -y`, or add
them in the IDE by hand.

| File | What it is |
|---|---|
| `CdsTest.st` | the global variable list `plc test` reads: `bDone`, the counts, and up to `CAPACITY` (200) tests by name |
| `CdsTestCase.st` | one stored test: `sName`, `bPassed`, `sMessage` |
| `CdsTest_Check.st` | records one test: `CdsTest_Check(sName, bOk, sMessage)` |
| `CdsTest_EqualDint.st` | the same for two whole numbers, with both in the message |

The names are what `plc test` reads (`cds/core/plc_tests.py`); renaming one
breaks it.

## A test program

Run the tests once, from any task, and set `CdsTest.bDone` when they have all
run. A test that needs several cycles (a timer, a state machine) can set
`bDone` later; `plc test --within` says how long to wait for it.

```
PROGRAM PRG_Tests
VAR
    bRan : BOOL;
END_VAR
IF NOT bRan THEN
    bRan := TRUE;
    CdsTest_EqualDint('Scale clamps at the top', Scale(1200), 1000);
    CdsTest_Check('Alarm latches', fbAlarm.bLatched, 'not latched after a trip');
    CdsTest.bDone := TRUE;
END_IF
```

Call `PRG_Tests` from a task of a test build only, or from a separate
application, so the production program never runs it.

## In CI

```
cdsint plc download -y --project Line.project --install <ide> --gateway <ip>
cdsint plc test --project Line.project --install <ide> --gateway <ip> --junit out/plc.xml
```

The settings file beside the project has to allow both: `"plc": ["download", "test"]`.
`plc test` exits 0 only when every test ran, was kept by name, and passed;
`--junit` writes the same results as JUnit XML, which GitHub Actions, GitLab
and Jenkins can show by test name. A run that stops before the results (the
wrong controller, a changed program, `bDone` never set) still writes the file,
with one failed test that says why.
