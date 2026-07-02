# Wrong Answer Color Compare — configuration

When you answer a **type-in** card wrong and the text you typed is the answer of
another card (same note type), that other card's image is shown under the answer,
next to the correct one, so you can compare them.

- **case_sensitive** (default `false`): match typed text against card answers
  case-insensitively when `false`.
- **ignore_whitespace** (default `true`): collapse/ignore surrounding whitespace
  when matching.
- **name_field** (default `""`): the field that holds the answer text you type
  (e.g. the color name). Leave empty to auto-detect it from the `{{type:...}}`
  field in the card template.
- **image_field** (default `""`): the field that holds the image/color swatch.
  Leave empty to auto-detect the first field that contains an `<img>` tag.
- **restrict_to_note_types** (default `[]`): list of note-type names this add-on
  should act on, e.g. `["Colors"]`. Empty means every note type.
- **max_matches** (default `1`): how many matching cards to show if several cards
  share the same answer text.
- **show_correct_side_by_side** (default `true`): also re-show the correct card's
  image beside the one you typed, for direct comparison.

After changing settings, restart Anki (or close and reopen the collection).
