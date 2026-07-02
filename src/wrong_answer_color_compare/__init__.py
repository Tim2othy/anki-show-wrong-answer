"""Wrong Answer Color Compare — an Anki add-on.

On a type-in card, when you answer wrong and the text you typed happens to be the
answer of *another* card in the same note type, this add-on shows that other
card's image right underneath the answer, side by side with the correct one, so
you can compare them (e.g. "oh, beige is lighter than tan").

Nothing pops up: the comparison is appended inline to the answer that Anki
already shows.
"""

from __future__ import annotations

import html
import re

from aqt import gui_hooks, mw

ADDON_NAME = "Wrong Answer Color Compare"

TAG_RE = re.compile(r"<[^>]+>")
# Matches {{type:Field}}, {{type:nc:Field}}, {{type:cloze:Field}}, etc.
TYPE_FIELD_RE = re.compile(r"\{\{\s*type:([^}]+?)\s*\}\}")
IMG_RE = re.compile(r"<img\b[^>]*>", re.IGNORECASE)

# note-type id -> (signature, {normalized_name: [note_ids]})
_INDEX_CACHE: dict = {}


def get_config() -> dict:
    cfg = mw.addonManager.getConfig(__name__) or {}
    cfg.setdefault("case_sensitive", False)
    cfg.setdefault("ignore_whitespace", True)
    cfg.setdefault("name_field", "")            # "" = auto-detect from {{type:...}}
    cfg.setdefault("image_field", "")           # "" = auto-detect first field with <img>
    cfg.setdefault("restrict_to_note_types", [])  # [] = all note types
    cfg.setdefault("max_matches", 1)
    cfg.setdefault("show_correct_side_by_side", True)
    return cfg


def strip_html(s: str) -> str:
    return html.unescape(TAG_RE.sub("", s or "")).strip()


def normalize(s: str, cfg: dict) -> str:
    s = strip_html(s)
    if not cfg["case_sensitive"]:
        s = s.casefold()
    if cfg["ignore_whitespace"]:
        s = re.sub(r"\s+", " ", s).strip()
    return s


def type_field_name(card) -> str | None:
    """Return the field name referenced by {{type:...}} in the question template."""
    try:
        qfmt = card.template().get("qfmt", "")
    except Exception:
        return None
    m = TYPE_FIELD_RE.search(qfmt or "")
    if not m:
        return None
    # Strip modifiers like "nc:" / "cloze:"; field names can't contain ":".
    return m.group(1).split(":")[-1].strip()


def image_html_from_note(note, cfg: dict) -> str | None:
    fields = dict(note.items())
    if cfg["image_field"] and cfg["image_field"] in fields:
        val = fields[cfg["image_field"]] or ""
        m = IMG_RE.search(val)
        return m.group(0) if m else (val or None)
    for _name, val in note.items():
        m = IMG_RE.search(val or "")
        if m:
            return m.group(0)
    return None


def search_term_for_notetype(name: str) -> str:
    escaped = name.replace("\\", "\\\\").replace('"', '\\"')
    return f'"note:{escaped}"'


def build_index(col, notetype, name_field: str, cfg: dict) -> dict:
    """Map normalized answer text -> [note ids] for one note type (cached)."""
    mid = notetype["id"]
    nids = col.find_notes(search_term_for_notetype(notetype["name"]))
    signature = (len(nids), name_field, cfg["case_sensitive"], cfg["ignore_whitespace"])
    cached = _INDEX_CACHE.get(mid)
    if cached and cached[0] == signature:
        return cached[1]
    index: dict = {}
    for nid in nids:
        note = col.get_note(nid)
        fields = dict(note.items())
        if name_field not in fields:
            continue
        key = normalize(fields[name_field], cfg)
        if key:
            index.setdefault(key, []).append(nid)
    _INDEX_CACHE[mid] = (signature, index)
    return index


def find_matches(col, notetype, name_field: str, typed: str, cfg: dict, exclude_nid):
    index = build_index(col, notetype, name_field, cfg)
    target = normalize(typed, cfg)
    matches = []
    for nid in index.get(target, []):
        if nid == exclude_nid:
            continue
        note = col.get_note(nid)
        fields = dict(note.items())
        # Re-verify against the live note in case the cache is stale.
        if name_field in fields and normalize(fields[name_field], cfg) == target:
            matches.append(note)
            if len(matches) >= max(1, int(cfg["max_matches"])):
                break
    return matches


def swatch_html(img_html: str | None, label: str, kind: str) -> str:
    color = "#2e7d32" if kind == "correct" else "#c62828"
    tag = "Correct answer" if kind == "correct" else "You typed"
    body = img_html or '<div style="opacity:.6;">(no image)</div>'
    return (
        '<div style="display:flex;flex-direction:column;align-items:center;'
        'margin:6px 12px;">'
        f'<div style="font-size:12px;font-weight:bold;color:{color};'
        f'margin-bottom:6px;">{html.escape(tag)}</div>'
        f'<div>{body}</div>'
        f'<div style="font-size:14px;margin-top:6px;">{html.escape(label)}</div>'
        '</div>'
    )


def comparison_block(swatches: list[str], typed: str) -> str:
    inner = "".join(swatches)
    return (
        '<div class="wrong-answer-compare" style="margin-top:18px;'
        'padding-top:12px;border-top:1px dashed #999;">'
        '<div style="font-size:13px;opacity:.75;margin-bottom:6px;">'
        f'Comparison &mdash; you typed &ldquo;{html.escape(typed)}&rdquo;:</div>'
        '<div style="display:flex;flex-wrap:wrap;justify-content:center;'
        f'align-items:flex-start;">{inner}</div></div>'
    )


def on_card_will_show(text: str, card, kind: str) -> str:
    if kind != "reviewAnswer":
        return text
    reviewer = getattr(mw, "reviewer", None)
    if reviewer is None or mw.state != "review":
        return text
    typed = (getattr(reviewer, "typedAnswer", "") or "").strip()
    if not typed:
        return text
    correct = getattr(reviewer, "typeCorrect", None)
    if not correct:
        return text  # not a type-in card

    try:
        cfg = get_config()
        note = card.note()
        notetype = note.note_type()

        restrict = cfg["restrict_to_note_types"]
        if restrict and notetype["name"] not in restrict:
            return text

        # Answered correctly -> nothing to compare.
        if normalize(typed, cfg) == normalize(correct, cfg):
            return text

        name_field = cfg["name_field"] or type_field_name(card)
        if not name_field:
            return text

        matches = find_matches(mw.col, notetype, name_field, typed, cfg, note.id)
        if not matches:
            return text

        swatches: list[str] = []
        fields = dict(note.items())
        if cfg["show_correct_side_by_side"]:
            correct_name = strip_html(fields.get(name_field, "")) or strip_html(correct)
            swatches.append(
                swatch_html(image_html_from_note(note, cfg), correct_name, "correct")
            )
        for m in matches:
            mfields = dict(m.items())
            swatches.append(
                swatch_html(
                    image_html_from_note(m, cfg),
                    strip_html(mfields.get(name_field, typed)),
                    "typed",
                )
            )
        return text + comparison_block(swatches, typed)
    except Exception as e:  # never break reviewing because of this add-on
        print(f"{ADDON_NAME}: {e!r}")
        return text


gui_hooks.card_will_show.append(on_card_will_show)
