# Response to the "Corrections" review — what's now live

*AOG Necrology register · July 29, 2026 · in response to Jay Joyce's
"Corrections to be made to downloaded Memorials" and the ten Track-Changes
revision documents.*

Every download from the register now reflects the changes below — they were
applied to the dataset and the document generator, not just to ten files, so
all 4,059 records benefit.

## Bibliography line — done, and better than asked

- `Annual Report, June 14, 1872, p. 33.` — comma after *Annual Report*, the
  **full reunion date**, `p.`/`pp.` with an en dash, closing period.
- The full dates for **all 72 reports (1870–1941)** were recovered from the
  running headers of the scans by majority vote (a single header is often
  garbled; a hundred of them agree).
- **Printed page numbers**: your instinct was right, and the problem was
  bigger than the 1870 issue. From 1895 to 1927 the reports interleave
  unnumbered portrait plates, so the gap between the PDF page and the
  printed page *drifts within a single volume* (1917 runs from +0 to +18).
  We now map every page individually from its printed folio. All eleven
  page numbers you corrected by hand come out exactly right — Park is
  `pp. 2–3`, Bowman `pp. 3–4`, Morris `p. 5`, Bowdoin `pp. 6–7`.

## Name and header — done

- No indent on the centred header lines; no period after the name.
- Titles, ranks, and titular suffixes (Rev., Lieut.-Colonel, D.D., …) are
  gone from the header name; Sr./Jr./III are kept.
- `Class of YYYY` (capitalization fixed).
- Date of death is never ordinal (`July 28,` not `July 28th,`), and
  two-letter state abbreviations are closed (`R.I.`).
- **New:** when interment is known, an `Interred at …` line now appears
  under the death line.

## Body text — applied as rules, to every memorial

All of your spelling/punctuation rules are now a documented, re-runnable
rule set applied to the whole corpus (occurrence counts in parentheses):

- Spaced abbreviations closed: U.S. (2,314), state pairs like N.Y./D.C.
  (3,185), U.S.A. (504), U.S.M.A. (158), degree pairs A.B./A.M./D.D./M.D.
  (144) — with guards so personal initials ("U. S. Grant", "N. J. T. Dana")
  are never touched.
- Month-comma removed: "August, 1853" → "August 1853" (9,493).
- Ordinals: 2d/3d/22d/23d → 2nd/3rd/22nd/23rd (755), including regiment
  designations, following your own edits on the Bowman memorial.
- Your misspelling list: despatch→dispatch (40), defence→defense (207),
  battle-field→battlefield (40), court-house→courthouse (8), &c.→etc. (43),
  criticise→criticize (22), sombre→somber (11), granddaughter/grandson (64),
  great-grand hyphenated (121), anything (7), northwest/southeast family
  (27), état (3), manœuvre→maneuver (2) — plus ones found in your tracked
  changes: Fort Munroe→Monroe (4), Emmettsburg→Emmitsburg (4),
  Cherubusco→Churubusco (47).
- Mexican War (121) and Civil War (156) capitalized; "battle(s) of" is
  capitalized **only before a proper noun** ("Battle of Cerro Gordo", 1,481)
  — your caution about unintended consequences was warranted, so "a battle
  of wits" stays lowercase.
- Spaced ellipses closed (131).
- Opening lines de-capitalized corpus-wide: "MAJOR B. F. CHAMBERLAIN was
  born" → "Major B. F. Chamberlain was born" (1,710 memorials), preserving
  rank capitalization and Mc/Mac names.

## The repeated "Died" line — root-caused and fixed

The Reynolds duplicate you spotted was not a one-off: **70 memorials**
(mostly 1877, 1878, and 1902, plus notice-style lines in every 1870
memorial and "Killed in battle…" variants for the Little Big Horn officers)
began with a line repeating the header. All removed — with care: four
memorials whose prose genuinely *begins* with "Died…" or "Mortally
wounded…" were identified and kept intact. 532 memorials also ended with a
line repeating the author's signature; those duplicates are gone too.

## Your ten memorials

Your hand edits are in the dataset (the mechanical ones landed corpus-wide
via the rules above), and your research is recorded with provenance:
interment for nine, full middle names (Bradford **Ripley** Alden, Andrew
**Washington** Bowman, George Russel **James** Bowdoin), corrected ages
(Chamberlain 41, Reynolds 29, Meade 56, Morris 69), and the four 1870
Cullum numbers (620, 578, 316, 1098). Two OCR name garbles fixed
(THOMrPSON, BOwDCIN). One note: for Chamberlain the report text says he was
buried at Newark — we've used your Green-Wood, Brooklyn with the
discrepancy noted on the record.

## The 1870 report

Per your caveat, every 1870 memorial got a dedicated proofreading pass. The
result is reassuring: beyond the items above (page numbers, notice lines,
missing Cullum numbers — all fixed), the transcriptions themselves came
back **clean**. Each 1870 record now carries a note that the AOG flagged
the volume and when it was proofed.

## Addendum — from the follow-up review (August 2026)

Responding to the three items your reviewer caught:

- **Quote indentation in the Word documents.** Nothing had regressed, but he
  was right that it was incomplete: the old logic only indented a quote that
  filled a whole paragraph. The generator now also sets off quotes that open
  mid-paragraph after a colon ("…issued the following order: '…'" — the
  common 1879 form, ~900 across the register) and quotations that run across
  several paragraphs (~175 memorials), while narration that merely ends in a
  short quoted phrase stays flat.
- **Rhett (1879) interment.** Restored — "Interred at Loudon Park Cemetery,
  Baltimore, Maryland." It was one of Jay's edits made before Track Changes
  was switched on, so our first pass missed it. All ten documents were
  re-swept for similar untracked data; Rhett's was the only one.
- **Henely (1879) mid-document HENELY.** The reports restart the name in
  capitals at each section of a memorial. That convention is now normalized
  register-wide — 109 further section openings across 40 report years
  ("Lieut. HENELY was aided…" → "Lieut. Henely was aided…"), while quoted
  military letterheads ("HEADQUARTERS, DEPARTMENT OF THE MISSOURI,") stay
  exactly as printed.
- **Bonus find:** the sweep surfaced 16 memorials (mostly the 1898 war dead
  in the 1899 report) whose text still carried a stray copy of the printed
  header block ("No. 3840. CLASS OF 1898. Killed…"); all cleaned.
- Jay's conflicting edits on two memorials: per your reviewer's call, our
  versions stand.

## Deliberately not done (for discussion)

- **Personal comma preferences** — per your note, left for individual
  final edits.
- **insured→ensured** — applied only where you marked it; as a blanket rule
  it would corrupt genuine insurance references.
- **Middle-name and cemetery research** beyond your ten — awaiting the
  policy decision with Desrae. The register has a field ready for interment
  on every record.
- **1870 Cullum numbers for the other 13 records** — we'd want them from
  the Register of Graduates rather than guesswork; happy to add them from
  any list you supply.
