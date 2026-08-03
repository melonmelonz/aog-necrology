# AOG house style — normalization rules for extracted records

These rules come from the Association of Graduates' review of the Word-document
memorials (Jay Joyce, "Corrections to be made to downloaded Memorials",
July 2026). They are applied to the dataset by `pipeline/normalize.py`
(idempotent; `--report` for a dry run, `--apply` to write). The linked page
scans remain the fidelity anchor for the as-printed text; `*_raw` fields are
never modified.

Run it after any new extraction batch, before `merge.py`.

## Scope

- `obit_text`: all rules below.
- `author`, `location_of_death`: abbreviation closing only.
- Files: `data/extracted/parts/*.json` + `data/extracted/1870.json`.

## Rules

### Abbreviations — close the spaces
- `U. S. A.` → `U.S.A.`, then `U. S.` → `U.S.` — but never before "Grant"
  (`U. S. Grant` is a person's initials).
- State/place pairs `N. Y.  N. J.  N. C.  S. C.  N. H.  N. M.  R. I.  D. C.
  P. I.` close only when followed by punctuation, a lowercase word, or a
  known follower (Volunteers, Cavalry, Infantry, Artillery, Engineers, City,
  State, Militia, Harbor, Legislature). Never before a capitalized token —
  that is a person's initials (`N. J. T. Dana`).
- Degree pairs `A. B.  A. M.  D. D.  M. D.  LL. D.` close only before
  punctuation or a lowercase word (same initials hazard).

### Dates
- OCR digit garble deglyphed (I/l/i/| → 1, o/O → 0), tightly guarded:
  standalone 4-character year tokens only when the result is a plausible
  year 1700–1941 (`I898` → `1898`, `19o5` → `1905`); day numbers directly
  after a month name and before a comma, only when the result is 1–31 and
  any ordinal suffix still fits (`October io,` → `October 10,`,
  `September ist,` → `September 1st,` — but `Ith` stays, since `1th` is
  not a word). Tokens containing any other letter never match; pure-I/i
  tokens (which collide with "May I," prose and roman numerals) are fixed
  only when a year follows the comma.
- Month-comma-year: `August, 1853` → `August 1853`.
- Ordinal contractions: `2d/3d/22d/23d/…` → `2nd/3rd/22nd/23rd/…` (never
  `12d/13d`, which would be `12th/13th`). Applies everywhere, including
  regiment designations (`2d Infantry` → `2nd Infantry`) — per Jay's own
  edits on the Bowman memorial.

### Spelling and hyphenation (modernized per AOG request)
despatch→dispatch · battle-field→battlefield · court-house→courthouse ·
`&c.`→etc. · criticise→criticize · sombre→somber · defence→defense ·
grand-daughter/-son/-child(ren)/-father/-mother→closed · `great grand`→
`great-grand` · any thing→anything · north-west/-east, south-west/-east→
closed · ` etat `→` état ` · manœuvre forms→maneuver forms ·
Fort(ress) Munroe→Monroe · Emmettsburg→Emmitsburg · Cherubusco→Churubusco.
NOT applied: insured→ensured (real-word collision; Jay's was a one-off edit).

### Capitalization
- `Mexican war` → `Mexican War`; `Civil war` → `Civil War` (either word
  lowercase — the reports print "the civil war" too).
- `battle(s) of ` → `Battle(s) of ` only when the next word is capitalized
  ("battle of Cerro Gordo" yes; "a battle of wits" untouched).
- ALL-CAPS openings ("MAJOR B. F. CHAMBERLAIN was born…") are title-cased,
  preserving initials, hyphenated ranks, Mc/Mac/O' surnames, and lowercasing
  of/the/and inside the run. Runs longer than 10 tokens are skipped and
  reported. The same applies at the start of every LATER paragraph — the
  print restarts the name in caps at each memorial section ("Lieut. HENELY
  was aided…") — but there the run must be followed by a lowercase word, so
  quoted letterheads ("HEADQUARTERS, DEPARTMENT OF THE MISSOURI,") stay
  exactly as printed.

### Punctuation
- Spaced ellipses `. . . .` → `....`, `. . .` → `...`.

### Structural deduplication (text that duplicates structured fields)
- A leading `Died <date>, at <place>, aged N.` line is removed when it
  matches that shape AND carries the record's death year AND prose follows —
  the same facts render from `date_of_death_raw` / `location_of_death` /
  `age_at_death`. Prose openings that merely start with "Died" are kept
  (Waggaman 1885, Watson 1892).
- 1870-format leading notice sentences (`<rank name>, …, class of YYYY, …
  <date>.`) are removed the same way; a prose tail on the same line is kept.
  1870 report only — similar-shaped opening sentences in later reports
  (Stith 1920, Barker 1930, Kephart 1930) carry narrative detail
  ("following a lingering illness") and are kept.
- A final line that repeats the `author` field (e.g. `(Classmate.)` with
  author "Classmate") is removed.

## What is still never done

No paraphrasing, no summarizing, no re-wording, no touching quotations or
period language beyond the exact rules above, and no edits to `*_raw` fields.
The register's value is the transcription; these rules are the AOG's
documented house style laid over it, reproducibly.
