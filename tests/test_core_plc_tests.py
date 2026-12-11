# -*- coding: utf-8 -*-
"""cds/core/plc_tests.py: the kit's values as the IDE shows them, and JUnit."""
import xml.etree.ElementTree as ElementTree

import pytest

from cds.core import plc_tests


@pytest.mark.parametrize("shown, value", [
    ("INT#3", 3), ("3", 3), ("UINT#1_000", 1000), (" DINT#-2 ", -2)])
def test_integers_read_with_or_without_their_type(shown, value):
    assert plc_tests.as_int(shown) == (value, None)


def test_a_non_integer_is_said_to_be_one():
    value, problem = plc_tests.as_int("'three'")
    assert value is None and "not an integer" in problem


@pytest.mark.parametrize("shown, value", [
    ("TRUE", True), ("FALSE", False), ("BOOL#TRUE", True), ("true", True)])
def test_bools_read_with_or_without_their_type(shown, value):
    assert plc_tests.as_bool(shown) == (value, None)


def test_a_non_bool_is_said_to_be_one():
    assert plc_tests.as_bool("INT#2")[0] is None


@pytest.mark.parametrize("shown, text", [
    ("'Adds'", "Adds"), ("''", ""), ("'it$'s'", "it's"),
    ("'100$$'", "100$"), ("'a$Nb'", "a\nb"), ("'$41'", "A"),
    ("STRING#'x'", "x"), ("bare", "bare"), ("'a#b'", "a#b")])
def test_strings_lose_their_quotes_and_escapes(shown, text):
    assert plc_tests.as_string(shown) == text


def test_the_kits_names_are_its_own():
    assert plc_tests.case_names(2) == [
        ("name", "CdsTest.aTests[2].sName"),
        ("passed", "CdsTest.aTests[2].bPassed"),
        ("message", "CdsTest.aTests[2].sMessage")]


def case(name, passed=True, message=""):
    return {"name": name, "passed": passed, "message": message}


def counts(tests, failed=0, stored=None):
    return {"tests": tests, "failed": failed,
            "stored": tests if stored is None else stored}


def test_every_test_passing_is_no_problem():
    assert plc_tests.problems(counts(2), [case("a"), case("b")]) == []


def test_a_failure_not_stored_by_name_still_fails():
    found = plc_tests.problems(counts(300, failed=1, stored=200),
                               [case("a")] * 200)
    assert any("none of them among the 200 stored" in f for f in found)
    assert any("only 200 are stored" in f for f in found)


def test_junit_counts_failures_and_escapes_what_it_quotes():
    text = plc_tests.junit('Line "A"', [case("ok"), case(
        "x<y", False, 'said "no" & <left>')], 1.5)
    root = ElementTree.fromstring(text.encode("utf-8"))
    suite = root.find("testsuite")
    assert suite.get("name") == 'Line "A"' and suite.get("time") == "1.500"
    failed = suite.findall("testcase")[1]
    assert failed.get("name") == "x<y"
    assert failed.find("failure").text == 'said "no" & <left>'


def test_a_run_that_never_got_to_the_cases_is_one_red_case():
    root = ElementTree.fromstring(
        plc_tests.junit("Line", [], 0.0, "no CdsTest").encode("utf-8"))
    assert root.get("failures") == "1"
    assert root.find("testsuite/testcase").get("name") == "Line"
