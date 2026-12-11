# -*- coding: utf-8 -*-
"""plc test's arithmetic: what the controller's test kit says, and JUnit XML.

The tests run on the controller, in IEC code, against the kit in
kit/cdstest/: a global variable list CdsTest that a test program fills in
through CdsTest_Check and marks done. engine/plc_test.py reads that list
back through read_value() and hands the values here, as the IDE shows them:
IEC literals such as 'INT#3', TRUE, or a quoted STRING. Nothing here talks to
the IDE, so all of it runs under plain pytest.

JUnit XML because that is what CI systems already read: GitHub Actions,
GitLab and Jenkins each show a failed test by name from one file of it.
"""
from __future__ import print_function, unicode_literals

# The kit's global variable list, and the names read from it. The kit and
# this list change together: kit/cdstest/CdsTest.st declares them.
GVL = "CdsTest"
DONE = GVL + ".bDone"
COUNTS = (("tests", GVL + ".nTests"), ("failed", GVL + ".nFailed"),
          ("stored", GVL + ".nStored"))
CASE_FIELDS = (("name", "sName"), ("passed", "bPassed"),
               ("message", "sMessage"))

# How long plc test waits for bDone when --within does not say. A test
# program that needs longer is one that says so on the command line.
DEFAULT_WITHIN_S = 30

# The kit's CAPACITY: more tests than this are counted but not stored by
# name, and the run fails rather than report a pass it cannot show.
CAPACITY = 200

# IEC 61131-3 STRING escapes, after the '$' (2.2.2.3); '$xx' is a hex byte.
ESCAPES = {"$": "$", "'": "'", "L": "\n", "N": "\n", "P": "\f", "R": "\r",
           "T": "\t"}


def case_names(index):
    """(field, expression) for the index'th stored test, 1-based."""
    return [(field, "%s.aTests[%d].%s" % (GVL, index, member))
            for field, member in CASE_FIELDS]


def _value(shown):
    """The literal with any 'TYPE#' prefix taken off, stripped."""
    text = ("%s" % (shown,)).strip()
    if "#" in text and not text.startswith("'"):
        text = text.split("#", 1)[1].strip()
    return text


def as_int(shown):
    """(the integer, None), or (None, why the value is not one)."""
    text = _value(shown).replace("_", "")
    try:
        return int(text), None
    except ValueError:
        return None, "%r is not an integer" % (shown,)


def as_bool(shown):
    """(True or False, None), or (None, why the value is not a BOOL)."""
    text = _value(shown).upper()
    if text in ("TRUE", "1"):
        return True, None
    if text in ("FALSE", "0"):
        return False, None
    return None, "%r is not TRUE or FALSE" % (shown,)


def as_string(shown):
    """A STRING's text: its quotes off and its '$' escapes undone.

    A value that is not quoted is taken as it stands, because an IDE that
    shows a STRING bare still shows the text.
    """
    text = _value(shown)
    if len(text) < 2 or text[0] != "'" or text[-1] != "'":
        return text
    return _unescaped(text[1:-1])


def _unescaped(body):
    out = []
    at = 0
    while at < len(body):
        char = body[at]
        if char != "$" or at + 1 >= len(body):
            out.append(char)
            at += 1
            continue
        code = body[at + 1]
        if code.upper() in ESCAPES:
            out.append(ESCAPES[code.upper()])
            at += 2
        elif _is_hex(body[at + 1:at + 3]):
            out.append(chr(int(body[at + 1:at + 3], 16)))
            at += 3
        else:
            out.append(char)
            at += 1
    return "".join(out)


def _is_hex(text):
    return len(text) == 2 and all(c in "0123456789abcdefABCDEF" for c in text)


def problems(counts, cases):
    """Why this run fails, as a list; empty when every test passed.

    `counts` is {"tests", "failed", "stored"}, `cases` the stored ones. A
    count the cases do not bear out is a problem of its own: a pass that
    cannot be shown by name is not reported as one.
    """
    found = []
    failed = [case for case in cases if not case["passed"]]
    if failed:
        found.append("%d of %d test(s) failed: %s" % (
            counts["failed"], counts["tests"], "; ".join(
                _failure(case) for case in failed)))
    elif counts["failed"]:
        found.append("%d test(s) failed, none of them among the %d stored by "
                     "name" % (counts["failed"], len(cases)))
    if counts["stored"] < counts["tests"]:
        found.append("%d test(s) ran but only %d are stored by name: the kit "
                     "keeps %d (CdsTest.CAPACITY)" % (
                         counts["tests"], counts["stored"], CAPACITY))
    if counts["tests"] == 0:
        found.append("no test ran: CdsTest.nTests is 0, so nothing called "
                     "CdsTest_Check before CdsTest.bDone was set")
    return found


def _failure(case):
    if case["message"]:
        return "%s (%s)" % (case["name"], case["message"])
    return case["name"]


def junit(suite, cases, seconds, problem=None):
    """One JUnit XML document for `cases`, as text.

    `problem`, when the run never got as far as the cases, is one failed
    testcase named after the suite, so a CI system shows the run as red
    and says why rather than showing no tests at all.
    """
    rows = list(cases)
    if problem:
        rows.append({"name": suite, "passed": False, "message": problem})
    failures = len([case for case in rows if not case["passed"]])
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<testsuites tests="%d" failures="%d" time="%.3f">'
             % (len(rows), failures, seconds),
             '  <testsuite name="%s" tests="%d" failures="%d" time="%.3f">'
             % (_attr(suite), len(rows), failures, seconds)]
    for case in rows:
        lines.extend(_testcase(suite, case))
    lines.extend(["  </testsuite>", "</testsuites>", ""])
    return "\n".join(lines)


def _testcase(suite, case):
    opening = '    <testcase classname="%s" name="%s"' % (_attr(suite),
                                                          _attr(case["name"]))
    if case["passed"]:
        return [opening + "/>"]
    message = case["message"] or "failed"
    return [opening + ">",
            '      <failure message="%s">%s</failure>' % (_attr(message),
                                                         _text(message)),
            "    </testcase>"]


def _text(value):
    return (value.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


def _attr(value):
    return (_text(value).replace('"', "&quot;").replace("\n", "&#10;")
            .replace("\r", "&#13;").replace("\t", "&#9;"))
