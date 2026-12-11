# -*- coding: utf-8 -*-
"""plc test, end to end on the fake bench plc trace uses (SPEC 6.13).

The controller's tests are values read_value() shows, so a bench whose
session answers with the kit's variables is the whole controller as far as
this command can tell. What only a bench can confirm -- that the kit in
kit/cdstest/ compiles, and how a real IDE shows a STRING -- is not claimed.
"""
import io
import xml.etree.ElementTree as ElementTree

from engine import entry_plc
from engine.plc_test import TestTrip
from tests.plc_fakes import GATEWAY, PORT, TraceBench, press
from tests.plc_fakes import (   # noqa: F401  autouse fixtures
    fake_codesys_ui, keep_the_engine_loaded, workspace)


def kit(*cases, **counts):
    """What read_value() shows for a kit that ran these (name, ok, message)."""
    values = {"CdsTest.bDone": "TRUE",
              "CdsTest.nTests": "INT#%d" % counts.get("tests", len(cases)),
              "CdsTest.nFailed": "INT#%d" % counts.get(
                  "failed", len([c for c in cases if not c[1]])),
              "CdsTest.nStored": "INT#%d" % counts.get("stored", len(cases))}
    for index, (name, ok, message) in enumerate(cases, 1):
        base = "CdsTest.aTests[%d]." % index
        values[base + "sName"] = "'%s'" % name
        values[base + "bPassed"] = "TRUE" if ok else "FALSE"
        values[base + "sMessage"] = "'%s'" % message
    return values


PASSING = kit(("Adds", True, ""), ("Clamps", True, ""))


class Done(dict):
    """Values whose bDone reads TRUE only once the bench clock has moved."""

    def __init__(self, bench, after_s, values):
        dict.__init__(self, values)
        self.bench = bench
        self.after_s = after_s
        self.start = bench.clock.now

    def __getitem__(self, name):
        if name == "CdsTest.bDone":
            moved = self.bench.clock.now - self.start
            return "TRUE" if moved >= self.after_s else "FALSE"
        return dict.__getitem__(self, name)


def bench(values=PASSING, kit_in_project=True, **more):
    names = ("CdsTest",) if kit_in_project else ()
    made = TraceBench(names=names, settings_file={"plc": ["test"]}, **more)
    made.online.session.values = values
    return made


def run(made, **args):
    asked = {"gateway": GATEWAY, "port": PORT}
    asked.update(args)
    trip = TestTrip("test", asked, made.globals(), clock=made.clock)
    return entry_plc.tested(trip)


def test_a_passing_run_reads_every_test_and_passes():
    made = bench()
    result = run(made)
    assert result["ok"], result["summary"]
    data = result["data"]
    assert data["tests"] == 2 and data["failed"] == 0
    assert [case["name"] for case in data["cases"]] == ["Adds", "Clamps"]
    assert data["crc"] == "MATCH" and data["uptodate"] is True
    assert ("login", "keep", False) in made.log and made.log[-1] == ("logout",)


def test_it_never_downloads_starts_or_stops_anything():
    made = bench()
    run(made)
    assert made.calls("download", "start", "stop", "create") == []


def test_a_failed_test_fails_the_run_by_name_and_message():
    made = bench(kit(("Adds", True, ""), ("Clamps", False, "got 7, wanted 5")))
    result = run(made)
    assert not result["ok"]
    assert "1 of 2 test(s) failed: Clamps (got 7, wanted 5)" in result["summary"]


def test_it_waits_for_bdone_and_no_longer():
    made = bench()
    made.online.session.values = Done(made, 1.0, PASSING)
    result = run(made)
    assert result["ok"], result["summary"]
    assert len(made.calls("hold")) == 5     # 5 holds of 200 ms


def test_bdone_that_never_comes_fails_after_within():
    made = bench()
    made.online.session.values = Done(made, 999.0, PASSING)
    result = run(made, within=2)
    assert not result["ok"]
    assert "CdsTest.bDone was not TRUE within 2 s" in result["summary"]
    assert len(made.calls("hold")) == 10
    assert made.log[-1] == ("logout",)


def test_a_project_without_the_kit_is_refused_before_login():
    made = bench(kit_in_project=False)
    result = run(made)
    assert not result["ok"] and "no global variable list CdsTest" in \
        result["summary"]
    assert made.calls("login") == []


def test_a_controller_not_holding_this_download_is_refused_before_login():
    made = bench(record="99999999")
    result = run(made)
    assert not result["ok"]
    assert "its test results could not be said to be this copy's" in \
        result["summary"]
    assert made.calls("login") == []


def test_an_edited_program_is_refused_before_login():
    made = bench()
    made.application.is_uptodate = False
    result = run(made)
    assert not result["ok"] and "is_uptodate is false" in result["summary"]
    assert made.calls("login") == []


def test_a_stopped_application_runs_no_tests():
    made = bench(state="stop")
    result = run(made)
    assert not result["ok"]
    assert "A stopped application runs no tests" in result["summary"]


def test_tests_beyond_capacity_fail_the_run():
    made = bench(kit(("Adds", True, ""), tests=250, stored=1, failed=0))
    result = run(made)
    assert not result["ok"] and "only 1 are stored by name" in result["summary"]


def test_no_test_at_all_is_not_a_pass():
    made = bench(kit())
    result = run(made)
    assert not result["ok"] and "no test ran" in result["summary"]


def test_a_ui_run_cannot_wait():
    made = bench()
    trip = TestTrip("test", {"gateway": GATEWAY, "port": PORT},
                    made.globals(ui=True), clock=made.clock)
    result = entry_plc.tested(trip)
    assert not result["ok"] and "--noUI" in result["summary"]


def junit_of(path):
    with io.open(path, encoding="utf-8") as handle:
        return ElementTree.fromstring(handle.read().encode("utf-8"))


def test_junit_names_every_test_and_each_failure(tmp_path):
    made = bench(kit(("Adds", True, ""), ("Clamps <5>", False, "a & b")))
    path = str(tmp_path / "out" / "plc.xml")
    result = run(made, junit=path)
    assert result["data"]["junit"] == path
    suite = junit_of(path).find("testsuite")
    assert suite.get("tests") == "2" and suite.get("failures") == "1"
    cases = suite.findall("testcase")
    assert [case.get("name") for case in cases] == ["Adds", "Clamps <5>"]
    assert cases[1].find("failure").get("message") == "a & b"


def test_a_run_that_stops_early_still_writes_a_red_junit(tmp_path):
    made = bench(kit_in_project=False)
    path = str(tmp_path / "plc.xml")
    run(made, junit=path)
    suite = junit_of(path).find("testsuite")
    assert suite.get("failures") == "1"
    assert "CdsTest" in suite.find("testcase/failure").get("message")


def test_through_the_gate_it_needs_the_test_word():
    made = bench()
    outcome = press(made.globals(), "test", {"gateway": GATEWAY, "port": PORT})
    assert outcome.result["ok"], outcome.result["summary"]
    made.settings_file = {"plc": ["trace"]}
    refused = press(made.globals(), "test", {"gateway": GATEWAY, "port": PORT})
    assert refused.result is None and refused.denied["action"] == "test"
    assert made.calls("login").count(("login", "keep", False)) == 1
