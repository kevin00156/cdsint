# -*- coding: utf-8 -*-
"""plc test: run the controller's own unit tests and read back what they say.

SPEC 6.13. The tests are IEC code in the project, written against the kit in
kit/cdstest/, and they run where the program runs: on the controller, in its
task, with its types and its timing. This command does not run them; the
application does. It only waits for the kit's CdsTest.bDone, reads the
results back through read_value(), and turns them into a verdict, an exit
code, and, with --junit, a file a CI system can show by test name.

So it needs what plc trace needs and nothing more: a controller running
this working copy's program, unchanged, reached through a Keep login that
applies nothing. Those gates are engine/plc_held.py's. It never downloads,
starts, stops or saves anything: plc download -y is the step before it.
"""
from __future__ import print_function

import io
import os

from cds.core import plc_tests, trace_run
from engine import unhandled
from engine.plc_held import HeldTrip
from engine.plc_trip import one_line
from engine.strings import safe_str

NO_KIT = ("this project has no global variable list %s, so its tests have "
          "nowhere to report to. Add the kit in kit/cdstest/ to the "
          "application, call CdsTest_Check from a test program, and set "
          "CdsTest.bDone when it has finished (docs/REFERENCE.md, \"Testing "
          "on the controller\")" % plc_tests.GVL)


class TestTrip(HeldTrip):
    """One plc test run: the held trip, plus waiting for and reading results.

    __test__ = False is for pytest: a test module that imports this class
    would otherwise have it collected as a test class by its name.
    """

    __test__ = False

    holds_for = "a test run holds the script until the tests say they are done"
    untrusted = "its test results could not be said to be this copy's"
    stopped_means = "A stopped application runs no tests"

    def __init__(self, action, args, ide_globals, **kwargs):
        HeldTrip.__init__(self, action, args, ide_globals, **kwargs)
        self.started = None
        self.counts = None
        self.found.update({"tests": None, "failed": None, "cases": [],
                           "within_s": self.within(), "junit": None})

    def within(self):
        return float(self.args.get("within") or plc_tests.DEFAULT_WITHIN_S)

    # -- offline ------------------------------------------------------------

    def has_the_kit(self):
        """The project declares CdsTest. None if it does.

        Asked offline, so a project without the kit costs the controller
        nothing; the names it reads are the kit's, so nothing else would do.
        """
        if self.projects.primary.find(plc_tests.GVL, True):
            return None
        return NO_KIT

    # -- online -------------------------------------------------------------

    def run_on_controller(self):
        """Log in with Keep, wait for bDone, read the results; log out."""
        return self.through_a_keep_login([
            self.application_runs, self.tests_finish, self.read_the_results])

    def tests_finish(self):
        """Hold until CdsTest.bDone reads TRUE, or --within runs out."""
        self.started = self.clock()
        try:
            holds = trace_run.wait(self.hold, self.clock, self.within(),
                                   self._done)
            done = self._done()
        except Exception as exc:
            return ("%s could not be read: %s. Is the kit in kit/cdstest/ "
                    "part of the application that was downloaded?"
                    % (plc_tests.DONE, one_line(exc)))
        if not done:
            return ("%s was not TRUE within %s s. The test program sets it "
                    "when it has finished; either it has not finished, or it "
                    "never sets it (--within gives it longer)"
                    % (plc_tests.DONE, self._seconds(self.within())))
        self.note("the tests said they were done after %d holds of %d ms"
                  % (holds, trace_run.HOLD_MS))
        return None

    def _done(self):
        done, problem = plc_tests.as_bool(self.read(plc_tests.DONE))
        if problem:
            raise ValueError(problem)
        return done

    def read(self, name):
        """What read_value() shows for name, as text. Raises if it cannot."""
        problem = self.before_online()
        if problem:
            raise RuntimeError(problem)
        return safe_str(self.session.read_value(name))

    def read_the_results(self):
        """The counts, then every stored test by name. None, or why not."""
        try:
            self.counts = dict((key, self._int(name))
                               for key, name in plc_tests.COUNTS)
            stored = min(self.counts["stored"], plc_tests.CAPACITY)
            self.found["cases"] = [self._case(index)
                                   for index in range(1, stored + 1)]
        except Exception as exc:
            return "the test results could not be read: " + one_line(exc)
        self.found["tests"] = self.counts["tests"]
        self.found["failed"] = self.counts["failed"]
        return None

    def _int(self, name):
        value, problem = plc_tests.as_int(self.read(name))
        if problem:
            raise ValueError("%s: %s" % (name, problem))
        return value

    def _case(self, index):
        case = {}
        for field, name in plc_tests.case_names(index):
            shown = self.read(name)
            if field == "passed":
                case[field], problem = plc_tests.as_bool(shown)
                if problem:
                    raise ValueError("%s: %s" % (name, problem))
            else:
                case[field] = plc_tests.as_string(shown)
        return case

    # -- what came of it ----------------------------------------------------

    def verdict(self):
        """ok only when every test ran, was stored, and passed."""
        found = plc_tests.problems(self.counts, self.found["cases"])
        problem = self.write_junit()
        if problem:
            found.append(problem)
        if unhandled.any_so_far():
            found.append(unhandled.summary())
        if found:
            return self.result(False, "test: " + "; ".join(found))
        return self.result(True, "test: %d test(s) passed on %s" % (
            self.counts["tests"], self.found["controller"]))

    def failed(self, problem):
        """A run that stopped before the results: still a JUnit file, red."""
        written = self.write_junit(problem)
        if written:
            problem = "%s; %s" % (problem, written)
        return HeldTrip.failed(self, problem)

    def write_junit(self, problem=None):
        """--junit's file. None when written or not asked for, else why not."""
        path = self.args.get("junit")
        if not path:
            return None
        seconds = self.clock() - self.started if self.started else 0.0
        suite = os.path.splitext(os.path.basename(
            self.project_path() or "cdsint"))[0]
        text = plc_tests.junit(suite, self.found["cases"], seconds, problem)
        try:
            folder = os.path.dirname(path)
            if folder and not os.path.isdir(folder):
                os.makedirs(folder)
            with io.open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
        except (IOError, OSError) as exc:
            return "the JUnit file %s could not be written: %s" % (
                path, one_line(exc))
        self.found["junit"] = path
        return None

    def reported(self):
        keys = ("controller", "crc", "why", "uptodate", "tests", "failed",
                "cases", "within_s", "junit")
        return dict((key, self.found[key]) for key in keys)

    def _seconds(self, value):
        return ("%g" % value)
