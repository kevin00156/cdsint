# -*- coding: utf-8 -*-
"""A trip that logs in with Keep and reads a running program: the gates.

plc trace and plc test both read variables from the controller through a
Keep login, and both are only worth anything when what the controller runs
is this working copy's program, unchanged, and running. The checks that
make that so were plc trace's; they moved here unchanged when plc test
needed the same ones, so that there is one copy of each (PRINCIPLES "one
way to do things"). Each command keeps its own words for what a failed
gate costs it, as class attributes.

Why each gate exists is in engine/plc_keep.py and docs/trace-research.md:
a Keep login applies whatever the working copy has that the controller
lacks, by online change or full download, without asking. So the CRC has
to MATCH, the IDE's download info has to agree, and the IDE has to find
the program unchanged since that download.
"""
from __future__ import print_function

import time

from cds.core import trace_run
from engine import entry, plc_crc, plc_keep, plc_link
from engine.plc_trip import RUNNING, Trip, first_problem, one_line
from engine.strings import safe_str


class HeldTrip(Trip):
    """A trip that holds the script, logs in with Keep and reads.

    `clock` is the seam a test replaces: the wall clock a wait measures
    against. The hold is the wait cds/ide/hold.py lends a --noUI run.
    """

    # What holding the script is for, in may_run's refusal.
    holds_for = "a recording holds the script for duration_s"
    # What a controller not running this copy's program costs the command.
    untrusted = "the variables could not be trusted to mean what the project says"
    # What a stopped application costs it.
    stopped_means = "A stopped application records nothing"
    # Ends application_runs' refusal.
    not_started_here = ("this command does not start it: that would change "
                        "the controller's state, which nobody asked for")

    def __init__(self, action, args, ide_globals, clock=time.time):
        Trip.__init__(self, action, args, ide_globals)
        self.clock = clock
        self.hold = entry.borrowed(ide_globals, trace_run.HOLD_GLOBAL)
        self.session = None         # the online application, while logged in
        self.found["uptodate"] = None

    def before_online(self):
        """Run right before each call that reaches the controller. None, or
        why the call must not be made. The --project form has nothing to do
        here: its credentials are handed over once, up front."""
        return None

    # -- before anything is touched ----------------------------------------

    def may_run(self):
        """A wait lent to this run. None if there is one.

        --gateway is reach_the_device's check, as for every plc command.
        """
        if self.hold is None:
            return ("this run cannot wait: %s, and that is only allowed in a "
                    "--noUI run, where there is no window to freeze (SPEC D5)"
                    % self.holds_for)
        return None

    def holds_our_download(self):
        """The controller's CRC MATCHes this copy's record. None if it does.

        MATCH says nobody else has downloaded to the controller since this
        copy did. Whether this copy has changed since is the_program_is_
        unchanged's question.
        """
        problem = self.connected(self._pull_the_crc)
        if problem:
            return problem
        answer = self.judge_crc()
        why, self.found["why"] = self.found["why"], None
        if answer != plc_crc.MATCH:
            return ("the controller's CRC is %s: %s. What it runs is not "
                    "known to be this working copy's program, so %s; run "
                    "plc download -y first" % (answer, why, self.untrusted))
        self.note("crc: %s, %s" % (answer, why))
        return None

    def the_ide_agrees(self):
        """The IDE's download info here names what the controller holds.

        MATCH alone does not stop a Keep login downloading: without these
        files beside the project it downloaded the whole application,
        unasked (engine/plc_keep.py). None when they agree.
        """
        return plc_keep.the_ide_agrees(self)

    def the_program_is_unchanged(self):
        """The working copy still compiles to what was last downloaded.

        is_uptodate answers without a build and was false for a program
        edited in memory, a remapped IO channel and a changed EtherCAT cycle,
        and true for an unchanged copy, cdsint_trace included (research
        12.1, as corrected), so it is asked before cdsint_trace exists.
        """
        uptodate, problem = plc_keep.uptodate(self.application)
        if problem:
            return problem
        if not uptodate:
            return ("the working copy's program differs from what was last "
                    "downloaded (the IDE's is_uptodate is false): code, IO "
                    "mapping, device settings or libraries were changed. A "
                    "Keep login would put that change on the controller, by "
                    "online change or a full download, without asking. Save "
                    "and run plc download -y first, or undo the change")
        self.found["uptodate"] = True
        return None

    # -- online -------------------------------------------------------------

    def through_a_keep_login(self, steps):
        """Log in with Keep, run steps, always log out. The first problem.

        Not logged_in(): the watcher's trace has a step of that name, which
        asks about a login someone else opened.
        """
        option = entry.borrowed(self.globals, "OnlineChangeOption")
        if option is None:
            return ("this IDE did not provide OnlineChangeOption, so a login "
                    "that neither downloads nor makes an online change cannot "
                    "be asked for explicitly")
        self.session = self.online.create_online_application(self.application)
        try:
            return self._log_in(option.Keep) or first_problem(steps)
        finally:
            plc_link.logout(self.session)

    def _log_in(self, keep):
        """Keep: log in, applying whatever the program has that the controller
        lacks. the_program_is_unchanged has already made that nothing."""
        try:
            self.session.login(keep, False)
        except Exception as exc:
            return plc_link.login_refusal(one_line(exc))
        self.note("logged in with OnlineChangeOption.Keep")
        return None

    def application_runs(self):
        """The application is running. This command does not start it."""
        state = safe_str(getattr(self.session, "application_state", None))
        if state != RUNNING:
            return ("the application on the controller is in state %s, not "
                    "%s. %s, and %s" % (state, RUNNING, self.stopped_means,
                                        self.not_started_here))
        return None
