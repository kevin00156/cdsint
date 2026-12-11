# -*- coding: utf-8 -*-
"""What you may type: one table, and the parser built from it.

Every fact about a subcommand is one row of COMMANDS: what it does, which of
the two forms it has (SPEC D2), what flags it carries, and what it is called
on the wire. Adding a command means adding a row. It used to mean editing
seven places — a help string here, a tuple of names there, an if/elif in the
flag builder, a branch in the argument packer — and the failure that came of
missing one was never "unknown command", it was a flag that parsed and then
quietly did not reach the IDE.

cdsint/refusals.py turns the table into the refusals argparse cannot make
on its own; cdsint/cli.py is what becomes of a command line that passed.
"""
from __future__ import print_function

import argparse

from cdsint.command_row import (  # noqa: F401  the table's vocabulary
    CONFIRM, CONFIRM_IMPORT, DEFAULT_TIMEOUT_S, DEFINITION, EITHER, HEADLESS,
    JOB, KINDS, METAVAR, METHOD, NAME, NO_IDE, NUMBER, PAIRS, PATH,
    PROMPT_RESULTS,
    PROJECT_FLAGS, PROJECT_ONLY, SWITCH, WATCHER, WORDS, Command, _dest,
    OTHERWISE, format_words, key_value)
from engine.codesys_constants import SCRIPT_VERSION


ONLY_ONLINE = ("Only plc download, plc login, plc run and plc stop change "
               "what the controller runs, so only they have anything to "
               "confirm.")
ONLY_CHANGES = ("Only trace apply and trace show change a trace object, so "
                "only they have anything to confirm.")
TRACE_NAMED = "Which trace object in the project is meant."
DATA_IN_THE_IDE = ("Recorded data lives only in the IDE that recorded it: an "
                   "IDE this command starts has none, and nobody would see "
                   "a trace loaded into it.")
CONTROLLER_LOGIN = ("It logs in to the controller through a connection of "
                    "its own, and the watcher runs inside an IDE somebody "
                    "is using: that would take their online session away "
                    "from them (SPEC D8).")
AFTER_VERIFY = ("It is the change count verify reported: without it the "
                "download would take whatever another caller made of that "
                "IDE's project since (cds/core/turns.py).")
OWN_IDE = ("An IDE this command starts has the project file open and "
           "nobody else changing it while it runs.")
SESSION_IN_THE_IDE = ("It logs this IDE's own application in or out, or "
                      "starts or stops it, so it runs in the watcher of the "
                      "IDE that holds the session.")
BY_DEVICE = ("The project's device node chooses the controller; cdsint does "
             "not aim it anywhere else.")
WATCHER_NAMES = ("In the watcher it records through the login already open "
                 "in that IDE, and CODESYS adds no object to an application "
                 "that is logged in, so the trace has to exist already: name "
                 "it, or make one with trace apply while logged out.")
THROUGH_THE_LOGIN = ("In the watcher it records through the login already "
                     "open in that IDE, which chose the controller; cdsint "
                     "does not aim it anywhere else.")
STOP_ALONE = ("--stop ends the recording a watcher is holding, and takes "
              "nothing else.")
STOP_IN_THE_WATCHER = ("--stop ends a recording a watcher is holding; a "
                       "--project run records within its own process and "
                       "ends by itself.")
PLC_COMMANDS = ("connect", "download", "trace", "test", "login", "logout",
                "run", "stop")
ONLINE_COMMANDS = ("login", "logout", "run", "stop")
TRACE_ACTIONS = ("list", "job", "apply", "save", "show")
# The flags that aim every plc action at its controller.
REACH = ("gateway", "port", "gateway_name")
LISTS_ONLY = "trace list names every trace and takes nothing else."
TESTS_WAIT = ("It holds the script until the controller's tests say they "
              "are done, and a watcher's timer may not wait (SPEC D5).")
WRONG_CONTROLLER = ("A controller found by the project's device name can be "
                    "the wrong one, and %s (SPEC 6.6).")

COMMANDS = {
    "installs": Command(
        "list the IDEs on this machine, and what to call each one", NO_IDE),
    "list": Command("show the IDEs that are listening", NO_IDE),
    "version": Command(
        "show which cdsint this is, where it runs from, and on what Python "
        "and Windows", NO_IDE),
    "update": Command(
        "replace this install with the newest release and put it in the "
        "menu of any IDE added since; only one irm/setup.ps1 downloaded",
        NO_IDE),
    "link": Command(
        "put this install in the Scripts menu of every IDE on this machine",
        NO_IDE,
        flags=[("--script-dir", NAME,
                "link this ScriptDir only, instead of every one found")]),
    "unlink": Command(
        "take this install out of the Scripts menu of every IDE; "
        "irm/setup.ps1 -Uninstall runs it before removing the rest",
        NO_IDE,
        flags=[("--script-dir", NAME,
                "unlink this ScriptDir only, instead of every one found")]),
    "toolbar": Command(
        "put export, import and watch buttons on every IDE's toolbar; "
        "irm/setup.ps1 runs it once, and every IDE must be closed",
        NO_IDE),
    "ping": Command("check that an IDE is answering", WATCHER),
    "status": Command("show what an IDE has open right now", WATCHER),
    "stop": Command("tell a watcher to shut down", WATCHER),
    "export": Command(
        "write the project out to the sync folder", EITHER,
        flags=[("--delete-orphans", SWITCH,
                "delete the sync files with no object behind them")]),
    "import": Command(
        "read the sync folder back into the project", EITHER,
        flags=[CONFIRM_IMPORT]),
    "compare": Command(
        "report how the project and the sync folder differ", EITHER),
    "discover": Command(
        "name every object and the kind it counted as; use it when a command "
        "reports failed_objects", EITHER),
    "build": Command(
        "build the application and report the error count", EITHER,
        flags=[("--app", NAME,
                "which application to build, when there are several")]),
    "verify": Command(
        "import (-y), export, compare and build, and pass only if all agree",
        EITHER,
        flags=[("-y/--yes", CONFIRM,
                "confirm the import step; without it verify only looks and "
                "says what the import would have done")]),
    "plc": Command(
        "talk to the controller: read what it runs, download to it, log the "
        "IDE's application in or out, run or stop it, record a trace from "
        "it, or read back the unit tests it runs",
        EITHER,
        # Commands, not the settings file's permission words: the two lists
        # overlap but are not the same (cds/core/settings.py PLC_WORDS).
        action=PLC_COMMANDS,
        action_help="connect reads what the controller holds; download "
                    "writes this project to it; trace records a trace "
                    "(--stop ends one a watcher is recording); test reads "
                    "back the unit tests the program runs on it; login, "
                    "logout, run and stop work on the application of the "
                    "IDE a watcher is in (--target only)",
        flags=[("-y/--yes", CONFIRM,
                "confirm what changes the controller; only plc download, "
                "login, run and stop take it"),
               ("--method", METHOD,
                "plc login: how to apply a changed project, download or "
                "online_change; left out, it logs in only when nothing has "
                "to change and says which methods would apply the "
                "difference"),
               ("--no-boot-app", SWITCH,
                "plc login --method: skip writing the boot application"),
               ("--gateway", NAME,
                "reach the controller through this address; every --project "
                "plc action needs it, and so does plc download --target",
                "IP"),
               ("--port", NUMBER,
                "device port behind --gateway; left out, the standard "
                "CODESYS device port is used"),
               ("--gateway-name", NAME,
                "which of the IDE profile's gateways reaches --gateway; "
                "needed when the profile has more than one"),
               ("--after", NAME,
                "plc download --target: the change count verify reported; "
                "refused if the IDE has been changed since", "COUNT"),
               ("--job", JOB, "the trace job file; only plc trace takes it"),
               ("--name", NAME,
                "plc trace: record this trace object as it is configured; "
                "the job then holds only duration_s, out, formats and the "
                "judging fields"),
               ("--stop", SWITCH,
                "plc trace --target: end the recording the watcher is "
                "holding"),
               ("--within", NUMBER,
                "plc test: seconds to wait for CdsTest.bDone (default 30)"),
               ("--junit", PATH,
                "plc test: also write the results as JUnit XML to this file")],
        needs={
            "connect": {"gateway": WRONG_CONTROLLER
                        % "the wrong controller can answer MATCH for a "
                          "download that went to it"},
            "download": {"gateway": WRONG_CONTROLLER
                         % "a download to the wrong controller passes its "
                           "own read-back"},
            "trace": {"job": "The job file says how long to record and "
                             "where to write (SPEC 6.8)."},
            "test": {"gateway": WRONG_CONTROLLER
                     % "tests that passed on the wrong controller look "
                       "exactly like tests that passed on the right one"}},
        takes={
            "connect": REACH,
            "download": REACH + ("yes", "after"),
            "trace": REACH + ("job", "name", "stop"),
            "trace --stop": ("stop",),
            "test": REACH + ("within", "junit"),
            "login": ("method", "no_boot_app", "yes"),
            "logout": (),
            "run": ("yes",),
            "stop": ("yes",)},
        refuses=dict(
            [("connect", {"yes": ONLY_ONLINE}),
             ("trace", {"yes": ONLY_ONLINE}),
             ("test", {"yes": ONLY_ONLINE}),
             ("trace --stop", {OTHERWISE: STOP_ALONE})]
            + [(action, dict((dest, BY_DEVICE) for dest in REACH))
               for action in ONLINE_COMMANDS]),
        form_needs={
            WATCHER: {"trace": {"name": WATCHER_NAMES},
                      "download": {"after": AFTER_VERIFY}},
            HEADLESS: {"trace": {"gateway": WRONG_CONTROLLER
                                 % "a trace recorded from the wrong "
                                   "controller looks exactly like a right "
                                   "one"}}},
        form_refuses={
            WATCHER: {"trace": dict((dest, THROUGH_THE_LOGIN) for dest in
                                    ("gateway", "port", "gateway_name"))},
            HEADLESS: {"trace --stop": {"stop": STOP_IN_THE_WATCHER},
                       "download": {"after": OWN_IDE}}},
        action_forms=dict(
            [("connect", (HEADLESS, CONTROLLER_LOGIN)),
             ("test", (HEADLESS, TESTS_WAIT))]
            + [(action, (WATCHER, SESSION_IN_THE_IDE))
               for action in ONLINE_COMMANDS]),
        variant=("stop", "--stop")),
    "trace": Command(
        "list the project's traces, or move a trace's definition or its "
        "recorded data between the project and files; touches no PLC",
        EITHER,
        action=TRACE_ACTIONS,
        action_help="list names every trace, where it is and what it "
                    "records; job writes a trace's definition to a job file; "
                    "apply "
                    "makes a trace from one; save writes what a trace "
                    "recorded; show loads a saved trace into one for a person "
                    "to see",
        flags=[("-y/--yes", CONFIRM,
                "confirm trace apply or trace show; both change a trace "
                "object"),
               ("--name", NAME, "the trace object in the project"),
               ("--out", PATH,
                "trace job: the job file to write; trace save: the output "
                "path without extension"),
               ("--job", DEFINITION,
                "trace apply: the job file to take the definition from"),
               ("--file", PATH, "trace show: the saved .trace file to load"),
               ("--formats", WORDS,
                "trace save: comma-separated from trace, csv, txt; default "
                "trace,csv"),
               ("--folder", NAME,
                "trace apply: the name, not the path, of the existing folder "
                "a new trace goes in; a trace that exists elsewhere is "
                "refused, never moved")],
        needs={
            "job": {"name": TRACE_NAMED},
            "apply": {"name": TRACE_NAMED,
                      "job": "The job file says what the trace records."},
            "save": {"name": TRACE_NAMED,
                     "out": "Where the files go, without extension."},
            "show": {"file": "The .trace file a trace save or plc trace "
                             "wrote.",
                     "name": TRACE_NAMED}},
        takes={
            "list": (),
            "job": ("name", "out"),
            "apply": ("yes", "name", "job", "folder"),
            "save": ("name", "out", "formats"),
            "show": ("yes", "name", "file")},
        refuses={
            "list": {OTHERWISE: LISTS_ONLY},
            "job": {"yes": ONLY_CHANGES},
            "save": {"yes": ONLY_CHANGES}},
        action_forms={"save": (WATCHER, DATA_IN_THE_IDE),
                      "show": (WATCHER, DATA_IN_THE_IDE)}),
}

# Every attribute a parsed command line can carry, worked out from the rows
# above rather than listed again. Each subparser is given the ones it does
# NOT define, as defaults, after its own arguments are added -- and only
# those, because set_defaults overwrites the default of a matching action
# rather than filling a gap. That is what lets cdsint/cli.py read ns.project
# the same way whichever subcommand ran, instead of asking with getattr
# whether the attribute is there at all.
EVERY_ATTRIBUTE = tuple(sorted(
    set(["target", "project", "action"]) | set(PROJECT_ONLY)
    | set(dest for row in COMMANDS.values() for dest in row.dests())))


class Parser(argparse.ArgumentParser):
    """argparse, minus the abbreviations.

    There was a flag spelled like the first half of `--force-lock` until the
    version and computer stamps went (SPEC 6.7). With abbreviations on, a
    script that still passes it does not get an error: argparse reads it as
    `--force-lock` and the run goes ahead against a project another IDE may
    have open. A flag that was deleted has to be refused by name.
    """

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        argparse.ArgumentParser.__init__(self, *args, **kwargs)


def build_parser():
    parser = Parser(prog="cdsint", description="Drive a CODESYS-family IDE.")
    # The spelling people and agents try first. `cdsint version` says more;
    # this is its first line.
    parser.add_argument("--version", action="version",
                        version="%(prog)s " + SCRIPT_VERSION)
    sub = parser.add_subparsers(dest="command", required=True,
                                parser_class=Parser)
    # In the table's order, not sorted: the table reads life-cycle first,
    # then the commands that do work, and `cdsint --help` should too.
    for name, row in COMMANDS.items():
        _build_one(sub, name, row)
    return parser


def _build_one(sub, name, row):
    """One subparser, from one row. Nothing about a command is added later."""
    command = sub.add_parser(name, help=row.summary)
    if row.action is not None:
        command.add_argument("action", choices=row.action,
                             help=row.action_help)
    command.add_argument("--timeout", type=float,
                         default=DEFAULT_TIMEOUT_S,
                         help="seconds one command step may take (default "
                              "%(default)g); also how long a busy IDE counts "
                              "as alive. With --project the process deadline "
                              "is derived from it, so a four-step verify "
                              "waits longer than this number, and a plc trace "
                              "adds its job's duration_s")
    command.add_argument("--json", action="store_true",
                         help="print the raw record instead of a summary")
    if row.form != NO_IDE:
        _forms(command, row)
    _add_flags(command, row.flags)
    command.set_defaults(**dict((name, None) for name in EVERY_ATTRIBUTE
                                if name not in row.carries()))


def _forms(command, row):
    """--target, --project, and the flags that only fit the second one.

    --target is described once, whichever form the command has. It used to be
    added twice with two help texts, and two help texts for one flag is two
    places to say what it means.
    """
    form = command.add_mutually_exclusive_group()
    form.add_argument("--target", help="instance id, or a project name of a "
                                       "watcher that is already listening")
    if row.form == WATCHER:
        return
    form.add_argument("--project", help="a .project to open in an IDE of our "
                                        "own; needs --install")
    _add_flags(command, PROJECT_FLAGS)


def _add_flags(command, flags):
    """Add one row's flags. A fourth element names the value in the help."""
    for flag in flags:
        keywords = dict(KINDS[flag[1]], help=flag[2])
        if len(flag) > METAVAR:
            keywords["metavar"] = flag[METAVAR]
        command.add_argument(*flag[0].split("/"), **keywords)


def command_args(ns):
    """Turn the parsed flags back into the args the IDE side reads.

    Indexed, not getattr-with-a-default: every subparser carries every
    attribute (EVERY_ATTRIBUTE above), so a name that is not there is a row
    and a parser that disagree, and that should be a KeyError here rather
    than a None the IDE side reads as "not said".
    """
    given = vars(ns)
    return dict((dest, given[dest]) for dest in COMMANDS[ns.command].dests())


def blank_args(name):
    """Every arg this command takes, all unsaid. What a caller starts from."""
    return dict((dest, None) for dest in COMMANDS[name].dests())


def wire_name(ns):
    """What this invocation is called between the CLI and the IDE side."""
    if COMMANDS[ns.command].action is None:
        return ns.command
    return "%s %s" % (ns.command, ns.action)
