"""Offline tests for the pure logic.

Anki's `aqt` isn't installed in CI, so we stub it in sys.modules before importing
the add-on. This lets us exercise the matching / rendering logic with fake notes.

Run:  python tests/test_logic.py
"""

import importlib.util
import pathlib
import sys
import types

# --- stub `aqt` so the add-on module imports without a real Anki -------------
aqt = types.ModuleType("aqt")


class _Hook(list):
    def append(self, fn):  # gui_hooks.card_will_show.append(...)
        list.append(self, fn)


gui_hooks = types.SimpleNamespace(card_will_show=_Hook())


class _AddonManager:
    def getConfig(self, _name):
        return {}


mw = types.SimpleNamespace(
    addonManager=_AddonManager(),
    col=None,
    state="review",
    reviewer=types.SimpleNamespace(typedAnswer="", typeCorrect=None),
)

aqt.gui_hooks = gui_hooks
aqt.mw = mw
sys.modules["aqt"] = aqt

# --- import the add-on module by path ----------------------------------------
SRC = pathlib.Path(__file__).resolve().parent.parent / "src" / "wrong_answer_color_compare"
spec = importlib.util.spec_from_file_location("waccompare", SRC / "__init__.py")
addon = importlib.util.module_from_spec(spec)
spec.loader.exec_module(addon)


# --- fakes -------------------------------------------------------------------
class FakeNote:
    def __init__(self, nid, fields, ntid=1, ntname="Colors"):
        self.id = nid
        self._fields = dict(fields)
        self._nt = {"id": ntid, "name": ntname}

    def items(self):
        return list(self._fields.items())

    def note_type(self):
        return self._nt


class FakeCol:
    def __init__(self, notes):
        self._notes = {n.id: n for n in notes}

    def find_notes(self, _query):
        return list(self._notes.keys())

    def get_note(self, nid):
        return self._notes[nid]


class FakeCard:
    def __init__(self, note, qfmt="{{Front}}\n{{type:Name}}"):
        self._note = note
        self._qfmt = qfmt

    def note(self):
        return self._note

    def template(self):
        return {"qfmt": self._qfmt, "afmt": ""}


CFG = addon.get_config()
results = []


def check(name, cond):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name)


# --- unit checks -------------------------------------------------------------
check("strip_html", addon.strip_html("<b>wine</b> ") == "wine")
check("normalize casefold", addon.normalize("  Wine ", CFG) == "wine")
check("type_field_name basic", addon.type_field_name(FakeCard(None)) == "Name")
check(
    "type_field_name with modifier",
    addon.type_field_name(FakeCard(None, "{{type:nc:Name}}")) == "Name",
)

tan = FakeNote(1, {"Front": '<img src="tan.png">', "Name": "tan"})
wine = FakeNote(2, {"Front": '<img src="wine.png">', "Name": "wine"})
beige = FakeNote(3, {"Front": '<img src="beige.png">', "Name": "beige"})
col = FakeCol([tan, wine, beige])

check(
    "image_html_from_note",
    addon.image_html_from_note(wine, CFG) == '<img src="wine.png">',
)

addon._INDEX_CACHE.clear()
matches = addon.find_matches(col, tan.note_type(), "Name", "wine", CFG, exclude_nid=tan.id)
check("find_matches finds wine", len(matches) == 1 and matches[0].id == 2)

# case-insensitive match on typed "WINE"
addon._INDEX_CACHE.clear()
m2 = addon.find_matches(col, tan.note_type(), "Name", "WINE", CFG, exclude_nid=tan.id)
check("find_matches case-insensitive", len(m2) == 1 and m2[0].id == 2)

# no match for gibberish
addon._INDEX_CACHE.clear()
m3 = addon.find_matches(col, tan.note_type(), "Name", "zzzzz", CFG, exclude_nid=tan.id)
check("find_matches no-match", m3 == [])


# --- end-to-end: on_card_will_show ------------------------------------------
def run_answer(typed, correct, current_note):
    addon._INDEX_CACHE.clear()
    mw.col = col
    mw.state = "review"
    mw.reviewer = types.SimpleNamespace(typedAnswer=typed, typeCorrect=correct)
    return addon.on_card_will_show("ANSWER_HTML", FakeCard(current_note), "reviewAnswer")

# Wrong answer "wine" while correct is "tan": shows both swatches.
out = run_answer("wine", "tan", tan)
check("e2e shows wine image", "wine.png" in out)
check("e2e shows tan image (side by side)", "tan.png" in out)
check("e2e keeps original answer", out.startswith("ANSWER_HTML"))
check("e2e mentions typed word", "wine" in out)

# Correct answer: nothing appended.
out_ok = run_answer("tan", "tan", tan)
check("e2e correct -> unchanged", out_ok == "ANSWER_HTML")

# Wrong but no matching card: nothing appended.
out_nomatch = run_answer("zzzzz", "tan", tan)
check("e2e wrong+no-match -> unchanged", out_nomatch == "ANSWER_HTML")

# Not the answer side: unchanged.
mw.reviewer = types.SimpleNamespace(typedAnswer="wine", typeCorrect="tan")
out_q = addon.on_card_will_show("Q", FakeCard(tan), "reviewQuestion")
check("e2e question side -> unchanged", out_q == "Q")

# Not a type-in card (typeCorrect None): unchanged.
out_notype = run_answer("wine", None, tan)
check("e2e non-type card -> unchanged", out_notype == "ANSWER_HTML")

failed = [n for n, ok in results if not ok]
print("\n%d/%d passed" % (len(results) - len(failed), len(results)))
sys.exit(1 if failed else 0)
