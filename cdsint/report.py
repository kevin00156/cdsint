# -*- coding: utf-8 -*-
"""Turning what came back into what a person, or an agent, reads.

Everything cdsint prints is printed here. One printer for both forms: a
`--target` round trip and a `--project` launch hand back the same result
record (SPEC 4.3), and printing them differently would make the two forms
feel like two tools. One place is also what lets `--json` hold everywhere,
with no prose on stderr that a caller reading JSON could not place.

--json prints the record untouched. Everything else is a summary, and the
rule for the summary is that anything a caller would have to go and look up
elsewhere gets printed here instead.
"""
from __future__ import print_function

import json
import sys

# A property or a count that was never set. Printing the word None would read
# as a value.
UNSET = "(not set)"


def as_json(record):
    print(json.dumps(record, indent=2, sort_keys=True, ensure_ascii=False))


def untrusted_exit(record):
    """Say when a headless run's exit code cannot be used as a gate, or None.

    Whether an exit code survives the trip out of a GUI-subsystem exe is a
    fact to measure, not to assume (SPEC 6.4): the IDE-side script writes
    down the code it meant to use and the launcher compares. When they
    disagree, a caller reading only `$?` would draw the wrong conclusion, so
    it is told where the answer actually is.
    """
    if record.get("exit_code_trusted") or record.get("intended_exit") is None:
        return None
    return ("%s meant to exit %s and the shell saw %s, so the exit code "
            "cannot be used as a gate here — read %s instead"
            % (record.get("install"), record["intended_exit"],
               record["exit_code_actual"], record.get("report_path")))


def show_sync_dir(path, want_json=False):
    """Say which folder the run treated as the truth (SPEC 4.2).

    Printed after the run rather than before it, because until the IDE has
    read the project's settings file nobody out here knows the answer:
    --sync-dir is an override that may not have been given. Nothing else of
    ours reaches stdout first, so this is still the first line.

    A --json caller reads it from the record and the report file instead: a
    line of prose in front of the JSON would break the parse it was meant to
    inform.
    """
    if path and not want_json:
        print("sync folder: %s" % path)


def show(result, want_json=False):
    """Print one command's result record.

    Indexed, not .get()-ed. Every producer builds these through
    cds/core/commands.py new_result, so all twelve fields are there; the
    defensive version could not tell a field that is legitimately null from
    one a producer forgot, which is how the refusal record went seven fields
    short for a year without anything noticing.

    The run's notes are not printed here. Every record of a run carries the
    same list, so a `verify` printing four of them would say the same warning
    four times; show_notes says it once, before any of this.
    """
    if want_json:
        return as_json(result)
    said = [message["text"] for message in result["messages"]]
    for message in result["messages"]:
        print("%s: %s" % (message["level"], message["text"]))
    _show_data(result["command"], result["data"] or {})
    question = _show_needs(result)
    # A needs_input record IS the error: cds/ide/outcome.py error_text()
    # returns the question when a dialog went unanswered. That one is
    # structural, so it is answered structurally. What is left is a body that
    # says the same sentence twice -- system.ui.error(msg) and then
    # result(False, msg) -- and that is a producer in engine/, not something
    # this can fix by comparing prose. It is compared here anyway, once, so
    # the reader does not see it twice while ENGINE_PLAN.md gets to it.
    if result["error"] and result["error"] != question \
            and result["error"] not in said:
        print("error: " + result["error"], file=sys.stderr)
    if not result["ok"] and result["stdout_tail"]:
        print("--- output from the IDE ---", file=sys.stderr)
        print(result["stdout_tail"], file=sys.stderr)


def show_steps(results, want_json=False):
    """Print several commands' results, saying which one each belongs to."""
    if want_json:
        return as_json(results)
    for result in results:
        print("--- %s (%.1fs) ---" % (result["command"], result["elapsed_s"]))
        show(result)


def show_verify(problems, describe, changes=None, want_json=False):
    """The verdict over a whole round trip, which no single step carries.

    compare can pass every step and still have found differences, so this is
    not a restatement of the records above it (cdsint/verify.py problems).
    Said in both modes for that reason: a --json caller could work it out
    from the records, but only by re-implementing what verify decided. With
    --json it goes to stderr, all of it: stdout is the JSON, and a line after
    it breaks the parse as surely as one in front (show_sync_dir).
    """
    for problem in problems:
        print("verify: " + problem, file=sys.stderr)
    if problems:
        return
    said = sys.stderr if want_json else sys.stdout
    print("verify: %s round-tripped and built cleanly" % describe, file=said)
    if changes:
        # The one value a following plc download --target has to hand back
        # (cds/core/turns.py ChangeCount); --json has it as the last
        # record's `changes`.
        print("verify: the IDE is at change count %s; plc download --target "
              "-y --after %s downloads it as verified here"
              % (changes, changes), file=said)


def show_instances(regs, want_json=False):
    """Print what `cdsint list` found: who is listening, and on what."""
    if want_json:
        return as_json(regs)
    if not regs:
        # An empty list is the answer to "who is listening", not a failure,
        # so the caller still gets exit 0 (SPEC 4.3).
        print("no IDE is listening; start Project_watch.py in one")
        return
    for reg in regs:
        print("%-28s %-6s %s" % (reg["instance_id"], reg.get("state", "?"),
                                 reg.get("project_path") or "(no project)"))


def show_installs(found, want_json=False):
    """Print what `cdsint installs` found."""
    if want_json:
        return as_json(found)
    if not found:
        print("no CODESYS-family IDE found on this machine")
        return
    for install in found:
        print(install["name"])
        print("  exe        %s" % install["exe"])
        for profile in install["profiles"] or ["(none found — pass --profile)"]:
            print("  profile    %s" % profile)
        note = ("  (needs an elevated shell)"
                if install["script_dir_needs_admin"] else "")
        print("  ScriptDir  %s%s" % (install["script_dir"], note))
        if install["run_as_admin"]:
            # The launch failure this causes says only "requires elevation",
            # never who asked for it.
            print("  ADMIN      RUNASADMIN is set in %s, so starting this "
                  "from an ordinary shell will fail"
                  % install["run_as_admin"])


def show_version(about, want_json=False):
    """Print what `cdsint version` found. The first line is `--version`'s."""
    if want_json:
        return as_json(about)
    how = ("installed by irm/setup.ps1" if about["downloaded"] else
           "not installed by irm/setup.ps1: a clone runs what is checked "
           "out, which can be ahead of this number")
    print("cdsint %s" % about["version"])
    print("body    %s (%s)" % (about["body"], how))
    print("python  %s" % about["python"])
    print("os      %s" % about["os"])


# What each state of `cdsint link` and `cdsint unlink` means to the person
# reading it, whichever of an IDE's junctions the row's path is.
_LINK_SAYS = {
    "linked": "linked to this cdsint now; restart the IDE",
    "already": "already linked to this cdsint",
    "needs_admin": "skipped: this directory needs an elevated shell; run "
                   "this again as administrator",
    "occupied": "skipped: a directory that is not a cdsint junction is in "
                "the way; move it and run `cdsint link` again",
    "failed": "failed",
    "removed": "taken out; restart the IDE",
    "none": "nothing of cdsint's here",
    "other": "left alone: this is another cdsint install's junction, or a "
             "directory that is not a cdsint junction",
}


def show_links(rows, want_json=False):
    """Print what `cdsint link` did, one ScriptDir at a time."""
    if want_json:
        return as_json(rows)
    if not rows:
        print("no CODESYS-family IDE found on this machine; pass "
              "--script-dir to link one anyway")
    _link_rows(rows)


def show_unlinks(rows, want_json=False):
    """Print what `cdsint unlink` did, one ScriptDir at a time."""
    if want_json:
        return as_json(rows)
    if not rows:
        print("no CODESYS-family IDE found on this machine, so no menu to "
              "take cdsint out of; pass --script-dir for one it did not find")
    _link_rows(rows)


def _link_rows(rows):
    for row in rows:
        print("%s\n  %s\n  %s" % (row["ide"], _LINK_SAYS[row["state"]],
                                  row["detail"]))


_TOOLBAR_SAYS = {
    "button_added": "on the toolbar at its next start",
    "button_already": "already on the toolbar",
    "button_no_command": "skipped: this IDE has no scripting plug-in, so it "
                         "cannot show the buttons; nothing to do",
    "button_not_linked": "skipped: the buttons' commands are not linked; "
                         "run `cdsint link`, then `cdsint toolbar` again",
    "button_no_file": "skipped: this IDE has no toolbar settings until it has "
                      "been opened; start it once, close it, and run `cdsint "
                      "toolbar` again",
    "button_ide_open": "skipped: close every CODESYS-family IDE and run "
                       "`cdsint toolbar` again; running:",
    "button_waiting": "still the old Py dropdown: close every CODESYS-family "
                      "IDE and run `cdsint link` again; running:",
    "button_unrecognised": "left alone: not the toolbar file shape cdsint "
                           "knows; add the buttons in Tools > Customize",
    "button_failed": "failed",
}


def show_toolbars(rows, want_json=False):
    """Print what `cdsint toolbar` did, one file at a time."""
    if want_json:
        return as_json(rows)
    if not rows:
        print("no CODESYS-family IDE found on this machine")
    for row in rows:
        print("%s\n  %s\n  %s" % (row["ide"], _TOOLBAR_SAYS[row["state"]],
                                  row["detail"]))


def show_update(record, want_json=False):
    """Print what `cdsint update` did."""
    if want_json:
        return as_json(record)
    if not record["updated"]:
        print("cdsint %s is the newest release" % record["from"])
    else:
        print("cdsint %s -> %s; restart any IDE to load it"
              % (record["from"], record["latest"]))
    for leftover in record.get("left_behind", ()):
        print("warning: could not delete %s; delete it by hand" % leftover,
              file=sys.stderr)
    if record.get("pip"):
        print("warning: the new release is in place, but pip's record of it "
              "is not; %s" % record["pip"], file=sys.stderr)
    changed = [row for row in record["menus"] if row["state"] != "already"]
    if changed:
        show_links(changed)


def show_notes(results, want_json=False):
    """What the launcher had to say about the run, not about the work.

    A lock it cleared, an IDE it had to kill, an exit code it cannot vouch
    for. Once per run, whatever the run was: every record carries the same
    list, so that a caller reading one record out of a verify's four still
    hears about the lock, and a person reading all four does not hear it four
    times.

    Only the --project form has any, so the field is only on the records that
    form hands back, next to `ide` and `report_path` — which is why this is
    the one .get() in this file. Under --json they are in the records already
    and stderr stays empty.
    """
    if want_json:
        return
    for note in notes_of(results):
        print("warning: " + note, file=sys.stderr)


def notes_of(results):
    """The run's notes, from whichever record got far enough to carry them."""
    for result in results:
        if result.get("notes"):
            return result["notes"]
    return []


def _show_data(command, data):
    for key, value in sorted(data.items()):
        # A list or a mapping gets a line each. Those are the ones the reader
        # has to go and look up: the objects a command could not handle, the
        # type GUIDs discover did not recognise, the objects compare found a
        # difference in.
        if isinstance(value, dict):
            lines = ["%s %s" % (name, value[name]) for name in sorted(value)]
        elif isinstance(value, list):
            lines = [ROWS.get((command, key), _one_line)(item)
                     for item in value]
        else:
            print("  %-16s %s" % (key, UNSET if value is None else value))
            continue
        print("  %-16s %d" % (key, len(lines)))
        for line in lines:
            print("  %-16s   %s" % ("", line))


def _one_line(item):
    """One row of a data list, as a line.

    An unrecognised object is a name and a GUID, a failed one is a name, a
    compare row is a name, a path and what happened to it. `moved_from` is
    the one field shown out of alphabetical order and with a word in front,
    because a move's row carries two paths and a reader has to be able to
    tell which end is which.
    """
    if not isinstance(item, dict):
        return item
    line = "  ".join("%s" % item[name] for name in sorted(item)
                     if name != "moved_from")
    if "moved_from" in item:
        line += "  (was %s)" % item["moved_from"]
    return line


def _traced(row):
    """One variable a trace recorded: how much of it came back, and the gaps.

    The row's own fields side by side would print the list of gaps whole,
    and a reader deciding whether the run can be trusted wants the count
    (SPEC 6.8 says what each field means). A row recorded under a
    condition has no count to hold its samples against, so it prints only
    what it has.
    """
    if row["complete"] is None:
        return "%s  %s samples  longest interval %s" % (
            row["name"], row["samples"], row["longest_interval"])
    return "%s  %s/%s samples  complete %.4g  gaps %d" % (
        row["name"], row["samples"], row["expected"], row["complete"],
        len(row["gaps"]))


def _listed(row):
    """One trace trace list found: where it is, its task, how much it records.

    Its variables are counted, not spelled out: --json has them, and a line
    per trace is what lets a reader find the one they mean.
    """
    if row["unread"] is not None:
        return "%s  (not read: %s)" % (row["path"], row["unread"] or "?")
    shown = "%s  %s  %d variable(s)" % (row["path"], row["task"],
                                         len(row["variables"]))
    if row["left_out"]:
        shown += ", %d switched off" % len(row["left_out"])
    return shown


# The data lists whose rows need their own words, by the command whose rows
# they were written for; every other list's rows go through _one_line. Keyed
# by the key alone, a printer met every command's list of that name: trace
# apply's variables are names, and _traced died on them after the IDE had
# done the work (docs/trace-research.md 15.11).
ROWS = {("plc trace", "variables"): _traced,
        ("trace save", "variables"): _traced,
        ("trace list", "traces"): _listed}


def _show_needs(result):
    """Print the question nobody could answer, and hand it back.

    Handed back rather than appended to a list the caller owns: show() needs
    to know it printed the question so it does not print the same sentence
    again as the error, and reaching into the caller's variable to say so was
    two functions sharing one thought.
    """
    needs = result["needs_input"]
    if not needs:
        return None
    # Some dialogs have no flag that answers them — the sync-folder setup is
    # one. The question already says what to do instead, so naming a "--None"
    # flag would only be noise.
    print("needs input: %s%s"
          % (needs["question"], " (answer with --%s)" % needs["arg"]
             if needs["arg"] else ""),
          file=sys.stderr)
    return needs["question"]
