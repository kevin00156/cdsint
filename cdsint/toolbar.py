# -*- coding: utf-8 -*-
"""`cdsint toolbar`: export, import and watch buttons on every IDE's toolbar.

No vendor puts any script on a toolbar, so reaching Project_watch takes three
menu levels until someone adds a button by hand in Customize, once per IDE
version. No IDE script API is known to do that, and none would help a closed
IDE, so this edits the file Customize writes:
<vendor options>\\...\\<anything> (<profile>).opt.tbar.

The buttons are the scripting plug-in's numbered script commands, which take
their name, icon and script from the config.json cdsint/link.py links in
beside ScriptDir. Command n is the config's entry n, counted from 0 in the
install's own directory and from 16 in the other place the plug-in looks; the
GUIDs are read off the plug-in, and 4.0, 4.1 and 4.2 all have the same ones.
The plug-in's ScriptDir dropdown, whose icon is fixed inside the DLL, is what
earlier releases put there; found first on the first toolbar, where they put
it, it is replaced, so an upgrade does not leave both.

That file is the IDE's and holds the user's layout, and its format is
undocumented. So the one thing changed is the items, the original is kept
beside it the first time, and a file that is not the expected shape is
reported and left alone. An IDE that is open may hold its own idea of the
toolbars, so nothing is written while any of them runs.

The buttons go first on the first toolbar. Measured on 2026-11-06: every
supported IDE has Standard there. Finding it by name would break if that name
is localised, and placing it beside another button would break for whoever
removed that button.

An IDE without the scripting plug-in drops the items without a word, and so
does one whose command has no config entry, so "it is in the file" does not
mean "it is on the toolbar". Measured on 2026-11-06: an SP19 install with no
such plug-in showed no button from a correct file, while all six installs with
it have the command. The plug-in's directory is what is checked, because the
DLLs do not all spell the GUID the same way. Such an IDE cannot get the
buttons however often this is run, so it is reported and is not a failure.

A closed IDE reads this at its next start, and an unchanged toolbar is not
written back when it closes. A first start writes the file before anything is
customised, so only an IDE that has never been opened has none, and this must
not invent one: the file holds every toolbar's whole layout.

irm/setup.ps1 runs this once, and `cdsint update` deliberately does not, or a
button somebody removed would come back with each release; so one already
there counts as all three. What `link`, and so every update, does run is
swap_everywhere: only where an earlier release's dropdown still sits first,
which happens once, so an upgrade needs no command of its own. Uninstalling
leaves them: unlink takes the commands away, and the IDE hides a button whose
command is gone.

CPython only: the CLI side never runs inside the IDE.
"""
from __future__ import print_function

import codecs
import os
import re
import xml.etree.ElementTree as ElementTree

from cds.core.exits import EXIT_FAILED, EXIT_OK
from cdsint import installs, link, report, update
from cdsint.exits import Failure

# ExecuteScript0..2 and ExecuteScript10..12: stub\config.json's three entries,
# in whichever of the plug-in's two places cdsint links them.
_OWN_DIR_GUIDS = ("d5d3f463-e55c-4c4e-b557-e56beb397207",
                  "747a61d0-23b7-4d36-86e8-d40be44756bd",
                  "133280df-960a-4ec7-b767-e4d562515ed0")
_USER_DIR_GUIDS = ("ea88ff69-1e93-446d-a4db-58718b3f507c",
                   "ac633e0f-4b35-4ba7-9397-c17dae2fab17",
                   "b0b9ca45-b3a2-43be-aaba-ffe94dbcb67f")
DROPDOWN_GUID = "a9b65152-0c1c-458c-bef7-655dc955aea8"
_SCRIPT_ENGINE_PLUGIN = "dc937c18-e9f0-434d-85b7-1b8f499e378a"
_ITEM_TYPE = "{d7c09fff-b12f-47d8-bd4f-3d60b8672b7f}"
BACKUP_SUFFIX = ".cdsint-backup"
_NEW_SUFFIX = ".cdsint-new"

ADDED = "button_added"
ALREADY = "button_already"
NO_COMMAND = "button_no_command"      # this IDE has no such command to show
NOT_LINKED = "button_not_linked"      # the commands have no config to read
NO_FILE = "button_no_file"            # this IDE has never been opened
IDE_OPEN = "button_ide_open"
UNRECOGNISED = "button_unrecognised"
FAILED = "button_failed"
_NO_DROPDOWN = "button_no_dropdown"   # swap_everywhere only; never shown

_NOTHING_LEFT_TO_DO = (ADDED, ALREADY, NO_COMMAND)

# The opening of the first toolbar's item list, up to its line end. It may not
# cross an earlier Items, and must not be self-closed: an empty first toolbar
# written as <List ... /> would otherwise send the buttons to the second one.
_FIRST_ITEMS = re.compile(
    r'<List Name="Toolbars"[^>]*>\s*<Single [^>]*>'
    r'(?:(?!<List Name="Items").)*'
    r'<List Name="Items"[^>]*(?<!/)>(\r?\n)', re.DOTALL)

# The dropdown as the item right after that opening. A hand-added item carries
# an InfoCache line too.
_DROPDOWN_ITEM = re.compile(
    r'[ \t]*<Single Type="[^"]*" Method="IArchivable">\s*'
    r'<Single Name="CommandGuid" Type="System.Guid">%s</Single>\s*'
    r'(?:<Single Name="InfoCache" Type="string">[^<]*</Single>\s*)?'
    r'</Single>\r?\n' % DROPDOWN_GUID, re.IGNORECASE)


def guids_for(install):
    """The three commands' GUIDs, by which of the plug-in's places is linked."""
    own_dir = os.path.dirname(install["plugins"])
    beside = os.path.dirname(install["script_dir"])
    same = os.path.normcase(own_dir) == os.path.normcase(beside)
    return _OWN_DIR_GUIDS if same else _USER_DIR_GUIDS


def with_buttons(raw, guids):
    """The file's bytes with the buttons first on the first toolbar.

    None when they are not the shape every supported IDE writes. The result is
    parsed back and checked, because a regex over XML is only trusted once the
    XML agrees with it.
    """
    if not raw.startswith(codecs.BOM_UTF16_LE):
        return None
    try:
        text = raw[len(codecs.BOM_UTF16_LE):].decode("utf-16-le")
    except UnicodeDecodeError:
        return None
    match = _FIRST_ITEMS.search(text)
    if match is None:
        return None
    rest = text[match.end():]
    dropdown = _DROPDOWN_ITEM.match(rest)
    if dropdown is not None:
        rest = rest[dropdown.end():]
    items = "".join(_item(guid, match.group(1)) for guid in guids)
    result = codecs.BOM_UTF16_LE + (text[:match.end()] + items + rest).encode(
        "utf-16-le")
    return result if _first_commands(result, len(guids)) == list(guids) else None


def _item(guid, newline):
    lines = ('        <Single Type="%s" Method="IArchivable">' % _ITEM_TYPE,
             '          <Single Name="CommandGuid" Type="System.Guid">%s'
             '</Single>' % guid,
             '        </Single>', '')
    return newline.join(lines)


def _first_commands(raw, count):
    """The commands of the first toolbar's first count items, or None."""
    try:
        root = ElementTree.fromstring(raw)
    except ElementTree.ParseError:
        return None
    first_bar = root.find("List[@Name='Toolbars']/Single")
    if first_bar is None:
        return None
    items = first_bar.findall("List[@Name='Items']/Single")[:count]
    found = [item.find("Single[@Name='CommandGuid']") for item in items]
    return [None if guid is None else guid.text for guid in found]


def _replace(path, original, patched):
    """Keep the first original beside it, then swap the new bytes in whole."""
    backup = path + BACKUP_SUFFIX
    if not os.path.exists(backup):
        with open(backup, "wb") as handle:
            handle.write(original)
    new = path + _NEW_SUFFIX
    with open(new, "wb") as handle:
        handle.write(patched)
    os.replace(new, path)


def starts_with_dropdown(raw):
    """Whether the first toolbar begins with the dropdown earlier releases put."""
    first = _first_commands(raw, 1)
    return bool(first and first[0] and first[0].lower() == DROPDOWN_GUID)


def add_to_file(path, guids, wanted=None):
    """Put the buttons in one .opt.tbar. Returns (state, detail).

    wanted, given the file's bytes, may say to leave it be.
    """
    try:
        with open(path, "rb") as handle:
            raw = handle.read()
        if any(guid.encode("utf-16-le") in raw for guid in guids):
            return ALREADY, path
        if wanted is not None and not wanted(raw):
            return _NO_DROPDOWN, path
        patched = with_buttons(raw, guids)
        if patched is None:
            return UNRECOGNISED, path
        _replace(path, raw, patched)
    except OSError as error:
        return FAILED, "%s: %s" % (path, error)
    return ADDED, path


def files_of(install):
    """Every .opt.tbar under this vendor's options that is this install's.

    The directory between them carries a hash nobody can compute, and an IDE
    upgraded across vendor layouts leaves one in each, so it is searched for.
    """
    wanted = tuple(" (%s).opt.tbar" % profile for profile in install["profiles"])
    return sorted(os.path.join(folder, name)
                  for root in install["user_options"]
                  for folder, _dirs, names in os.walk(root)
                  for name in names if name.endswith(wanted))


def has_command(install):
    return os.path.isdir(os.path.join(install["plugins"],
                                      _SCRIPT_ENGINE_PLUGIN))


def _rows_for(install, wanted=None):
    if not has_command(install):
        return [{"ide": install["name"], "state": NO_COMMAND,
                 "detail": install["plugins"]}]
    commands = link.commands_dir(install["script_dir"])
    if not link.points_here(commands):
        return [{"ide": install["name"], "state": NOT_LINKED,
                 "detail": commands}]
    files = files_of(install)
    if not files:
        return [{"ide": install["name"], "state": NO_FILE, "detail": ""}]
    guids = guids_for(install)
    rows = []
    for path in files:
        state, detail = add_to_file(path, guids, wanted)
        rows.append({"ide": install["name"], "state": state, "detail": detail})
    return rows


def add_everywhere():
    """One row per file changed or considered, or one saying why none were."""
    try:
        running = update.running_ides()
    except Failure as error:
        return [{"ide": "every IDE", "state": FAILED, "detail": str(error)}]
    if running:
        return [{"ide": "every IDE", "state": IDE_OPEN,
                 "detail": ", ".join(running)}]
    return [row for install in installs.find() for row in _rows_for(install)]


def swap_everywhere():
    """The files where an earlier release's dropdown became the buttons.

    Quiet about everything else: `link` runs this on the way, and an open IDE
    or a file left as it was is no news there; the next link tries again.
    """
    try:
        if update.running_ides():
            return []
    except Failure:
        return []
    return [row for install in installs.find()
            for row in _rows_for(install, starts_with_dropdown)
            if row["state"] == ADDED]


def run(ns):
    """Exit 1 when an IDE that could have the buttons is left without, or none
    was found.

    irm/setup.ps1 ignores this code, because a missing button is no reason to
    call an install failed. Asked for by name, it is the answer to the question.
    """
    rows = add_everywhere()
    report.show_toolbars(rows, ns.json)
    if rows and all(row["state"] in _NOTHING_LEFT_TO_DO for row in rows):
        return EXIT_OK
    return EXIT_FAILED
