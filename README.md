# Wrong Answer Color Compare

An Anki add-on for type-in cards. When you answer wrong and the text you typed is
the answer of *another* card, it shows that card's image right under the answer —
next to the correct one — so you can compare them.

Built for visual decks (e.g. learning colors: you're shown a swatch and type its
name), but it works with any type-in deck where the answer is text and the card
also has an image.

> **Desktop only.** Like all Python add-ons, this runs on Anki for
> Windows / macOS / Linux. It does not run on AnkiMobile or AnkiDroid.

## Example

You're shown a swatch whose answer is **tan**, but you type **wine**. Anki marks
it wrong as usual, and the add-on appends:

```
Comparison — you typed "wine":

   Correct answer          You typed
   [ tan swatch ]        [ wine swatch ]
        tan                   wine
```

No pop-up — the comparison is added inline to the answer you already see, so
there's nothing to close.

## Install

### From AnkiWeb (recommended)

In Anki: **Tools → Add-ons → Get Add-ons…**, then paste the add-on code:

```
1780207484
```

Listing: <https://ankiweb.net/shared/info/1780207484>

### Manually

Build the package (see [Development](#development)) or grab
`wrong_answer_color_compare.ankiaddon`, then in Anki use
**Tools → Add-ons → Install from file…**

## Requirements

It works with cards where:

- the card uses `{{type:...}}` (you type the answer),
- the answer text is in one field (e.g. `Name` = `wine`), and
- the image is in another field (e.g. `Front` = `<img src="wine.png">`).

By default it auto-detects the answer field (from `{{type:Field}}` in the
template) and the image field (the first field containing an `<img>` tag), so a
typical color deck needs no setup.

## Configuration

**Tools → Add-ons → Wrong Answer Color Compare → Config.** You can set explicit
field names, restrict it to certain note types, match case-sensitively, show more
than one match, and more. Each option is documented in
[config.md](src/wrong_answer_color_compare/config.md).

## How it works

- Hooks Anki's `card_will_show` on the answer side.
- Reads what you typed and the correct answer, and does nothing if they match.
- Otherwise it finds a note of the same note type whose answer field equals what
  you typed, and appends that note's image (beside the correct one) to the answer.
- All of this is wrapped in a `try`/`except`, so a problem can never block your
  reviews.

## Development

Build the distributable package:

```
python build.py        # -> dist/wrong_answer_color_compare.ankiaddon
```

Run the offline tests (they stub Anki, so no Anki install is needed):

```
python tests/test_logic.py
```
