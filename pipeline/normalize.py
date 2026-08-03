"""Normalize extracted records to AOG house style (see house-style.md).

Applies the correction rules requested by the Association of Graduates
(J. Joyce review, July 2026) to every part file in data/extracted/parts/
plus data/extracted/1870.json (the chunkless pilot year). obit_text gets
the full rule set; author and location_of_death get abbreviation closing
only. *_raw fields are never touched - they stay as printed.

Idempotent: running it twice changes nothing the second time.

Usage:
  python pipeline/normalize.py --report   # dry run, write report only
  python pipeline/normalize.py --apply    # write files + report
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARTS = ROOT / "data" / "extracted" / "parts"
PILOT = ROOT / "data" / "extracted" / "1870.json"
REPORT_DIR = ROOT / "data" / "extracted" / "normalize_report"

MONTHS = ("January|February|March|April|May|June|July|August|September|"
          "October|November|December")

# ---------------------------------------------------------------- rules --
# Each rule: (name, compiled regex, replacement str or fn). Order matters.

def _despatch(m):
    s = m.group(0)
    return s.replace("espatch", "ispatch").replace("ESPATCH", "ISPATCH")

def _deglyph_digits(s):
    """OCR letter-for-digit fixes: I/l/i/| -> 1, o/O -> 0."""
    return (s.replace("I", "1").replace("l", "1").replace("i", "1")
             .replace("|", "1").replace("o", "0").replace("O", "0"))

def _fix_year(m):
    """'I898'/'i873'/'19o5' -> digits, only when the result is a plausible
    year (1600-1941 - colonial ancestry passages reach the 1630s). The
    token is standalone and made only of digits and the confusable
    letters; anything else never matches. Tokens after 'No.' are street
    or Cullum numbers, not years."""
    tok = m.group(1)
    if re.search(r"No\.\s*$", m.string[:m.start()]):
        return tok
    digits = _deglyph_digits(tok)
    if digits != tok and digits.isdigit() and 1600 <= int(digits) <= 1941:
        return digits
    return tok

def _valid_ordinal(d, suffix):
    if not suffix:
        return True
    if d % 10 == 1 and d != 11:
        return suffix == "st"
    if d % 10 == 2 and d != 12:
        return suffix == "nd"
    if d % 10 == 3 and d != 13:
        return suffix == "rd"
    return suffix == "th"

def _fix_day(m):
    """'October io,' / 'July Io,' / 'September i8th,' -> real day numbers
    (1-31) after a month name; an ordinal suffix must still fit the fixed
    number ('Ith' would give the invalid '1th' and is left alone).

    Tokens that are only I/i (deglyphing to 1 or 11) collide with prose -
    'May I, then, be permitted' - and with roman numerals, so they are
    fixed only when a year follows the comma ('July I, 1898') or an
    ordinal suffix disambiguates ('May Ist,' can only be a date)."""
    tok, suffix = m.group(2), m.group(3) or ""
    digits = _deglyph_digits(tok)
    if not (digits != tok and digits.isdigit() and 1 <= int(digits) <= 31
            and _valid_ordinal(int(digits), suffix)):
        return m.group(0)
    if not suffix and re.fullmatch(r"[Iil]{1,2}", tok) and not re.match(
            r"\s*[Ii1|][789][\dIliOo|]{2}", m.string[m.end():]):
        return m.group(0)
    return f"{m.group(1)} {digits}{suffix}{m.group(4)}"

def _ordinal(m):
    n = m.group(1)
    return n + ("nd" if n.endswith("2") else "rd")

def _dots(m):
    return "." * m.group(0).count(".")

TEXT_RULES = [
    # -- abbreviations: close the spaces (U. S. A. before U. S.). State
    #    pairs collapse only before punctuation, lowercase, or a known
    #    follower word - never before a capitalized token, which would be
    #    a person's initials ("N. J. T. Dana" must survive). Degree pairs
    #    are guarded the same way.
    ("abbrev U. S. M. A.", re.compile(r"\bU\.\s?S\. M\. A\."), "U.S.M.A."),
    ("abbrev U. S. A.", re.compile(r"\bU\. S\. A\."), "U.S.A."),
    ("abbrev U. S.", re.compile(r"\bU\. S\.(?!\s+Grant\b)"), "U.S."),
    ("abbrev states", re.compile(
        r"\b(N\. Y|N\. J|N\. C|S\. C|N\. H|N\. M|R\. I|D\. C|P\. I)\."
        r"(?=[,;:.)\]—'\"]|\s*$|\s+[a-z0-9]|\s+(?:Volunteers?|Vols\.?|"
        r"Cavalry|Infantry|Artillery|Engineers|City|State|Militia|Harbor|"
        r"Legislature)\b)"),
        lambda m: m.group(1).replace(". ", ".") + "."),
    ("abbrev degrees", re.compile(
        r"\b(A\. B|A\. M|D\. D|M\. D|LL\. D)\.(?=[,;:)\]]|\s+[a-z])"),
        lambda m: m.group(1).replace(". ", ".") + "."),
    # -- OCR digit garble in dates: years ("I898", "19o5") and day numbers
    #    after a month name ("October io,", "September i8th,"). The
    #    lookaheads demand at least one confusable letter, so clean dates
    #    never match; the fix functions enforce plausible ranges.
    ("year deglyph", re.compile(
        r"(?<![A-Za-z0-9])(?=[\dIliOo|]{0,3}[IliOo|])"
        r"([Il1i|][\dIliOo|]{3})(?![A-Za-z0-9])"), _fix_year),
    ("day deglyph", re.compile(
        rf"\b({MONTHS})\s+(?=\d?[IliOo])([\dIliOo]{{1,2}})"
        rf"(st|nd|rd|th)?(\s*,)"), _fix_day),
    # -- month-comma-year: "August, 1853" -> "August 1853"
    ("month-comma", re.compile(rf"\b({MONTHS}),\s+(1[789]\d\d)\b"), r"\1 \2"),
    # -- ordinals: 2d/3d/22d/23d/... -> 2nd/3rd/22nd/23rd (never 12d/13d)
    ("ordinal d", re.compile(r"\b([2-9]?[23])d\b"), _ordinal),
    # -- misspellings / hyphenations / archaic forms
    ("despatch", re.compile(r"[Dd]espatch|DESPATCH"), _despatch),
    ("battle-field", re.compile(r"([Bb])attle-field"), r"\1attlefield"),
    ("court-house", re.compile(r"([Cc])ourt-house"), r"\1ourthouse"),
    ("&c.", re.compile(r"&c\.?"), "etc."),
    ("criticise", re.compile(r"([Cc])riticis(e|ing)"), r"\1riticiz\2"),
    ("sombre", re.compile(r"([Ss])ombre"), r"\1omber"),
    ("defence", re.compile(r"([Dd])efence"), r"\1efense"),
    ("grand-", re.compile(
        r"([Gg])rand-(daughter|son|child|children|father|mother)"),
        r"\1rand\2"),
    ("great grand", re.compile(
        r"([Gg])reat grand(?=daughter|son|child|father|mother|parent)"),
        r"\1reat-grand"),
    ("any thing", re.compile(r"([Aa])ny thing\b"), r"\1nything"),
    ("compass-", re.compile(r"([Nn])orth-(west|east)"), r"\1orth\2"),
    ("compass-s", re.compile(r"([Ss])outh-(west|east)"), r"\1outh\2"),
    ("etat", re.compile(r"(\s)etat(\s)"), r"\1état\2"),
    ("manoeuvre", re.compile(r"([Mm])anœuv(ring|red|res|re)"),
        lambda m: m.group(1) + "aneuve" + {"ring": "ring", "red": "red",
                                           "res": "rs", "re": "r"}[m.group(2)]),
    ("Fort Munroe", re.compile(r"\b(Fort(?:ress)?) Munroe\b"), r"\1 Monroe"),
    ("Emmettsburg", re.compile(r"\bEmmettsburg\b"), "Emmitsburg"),
    ("Cherubusco", re.compile(r"\bCherubusco\b"), "Churubusco"),
    # -- war/battle capitalization (battle only before a proper noun)
    ("Mexican War", re.compile(r"\b[Mm]exican war\b"), "Mexican War"),
    ("Civil War", re.compile(r"\b[Cc]ivil war\b"), "Civil War"),
    ("Battle of", re.compile(r"\bbattle(s)? of (?=[A-Z])"), r"Battle\1 of "),
    # -- spaced ellipsis: ". . . ." -> "....", ". . ." -> "..."
    ("ellipsis", re.compile(r"\.(?: \.){2,}"), _dots),
]

# abbreviation-only subset for author / location_of_death
FIELD_RULES = [r for r in TEXT_RULES if r[0].startswith("abbrev")]

# ------------------------------------------------- ALL-CAPS opening rule --

SMALL_WORDS = {"OF", "THE", "AND"}
KEEP_AS_IS = {"I", "A", "II", "III", "IV"}
# an abbreviated title/ordinal that may precede a caps name run
HONORIFIC = re.compile(r"\d{1,3}(?:st|nd|rd|th)|[A-Z][A-Za-z]{1,9}\.")
SUFFIX_MAP = {"JR": "Jr", "SR": "Sr"}
MAX_RUN = 10  # a rank + name never exceeds this; longer runs are reported

def _caps_token(tok):
    """True if the token reads as part of an ALL-CAPS run: all letters
    uppercase, or a Mc/Mac camel prefix followed by caps (McCLELLAN)."""
    letters = [c for c in tok if c.isalpha()]
    if not letters:
        return False
    if all(c.isupper() for c in letters):
        return True
    core = tok.strip(".,;:")
    return bool(re.fullmatch(r"(?:Mc|Mac)[A-Z][A-Z'-]*", core))

def _title_word(word):
    """SMITH -> Smith, McCLELLAN -> McClellan, O'BRIEN -> O'Brien."""
    if word[:2] in ("MC", "Mc") and len(word) > 2:
        return "Mc" + word[2].upper() + word[3:].lower()
    if word[:3] == "Mac" and len(word) > 3:  # MacARTHUR -> MacArthur
        return "Mac" + word[3].upper() + word[4:].lower()
    if "'" in word[:3]:  # O'BRIEN, D'ARCY
        head, _, tail = word.partition("'")
        return head.capitalize() + "'" + tail.capitalize()
    return word.capitalize()

def _convert_token(tok, first):
    core = tok.strip(".,;:")
    if core in KEEP_AS_IS:
        return tok
    if core in SUFFIX_MAP:
        return tok.replace(core, SUFFIX_MAP[core])
    if len(core) == 1:  # an initial like "B." - keep
        return tok
    if not first and core in SMALL_WORDS:
        return tok.lower()
    # convert letter spans, preserving punctuation and hyphens
    return re.sub(r"[A-Za-z']+", lambda m: _title_word(m.group(0)), tok)

def decap_opening(text, require_lower_follow=False):
    """Title-case a leading run of ALL-CAPS tokens ("MAJOR B. F. CHAMBERLAIN
    was born" -> "Major B. F. Chamberlain was born"). Returns (text, status)
    where status is None (no run), 'converted', or 'skipped-long-run'.

    With require_lower_follow (used for non-first paragraphs, where the
    print restarts the name in caps at each section: "Lieut. HENELY was
    aided..."), the run must be followed by a lowercase word - so quoted
    letterheads ("HEADQUARTERS, DEPARTMENT OF THE MISSOURI,") are left
    exactly as printed."""
    m = re.match(r"\s*", text)
    lead, rest = text[:m.end()], text[m.end():]
    tokens = rest.split(" ")
    # the caps run may follow short honorifics ("Lieut. HENELY was aided",
    # "Bvt. Maj. GEN. SMITH...") - skip up to 3 abbreviated-title tokens
    skip = 0
    while (skip < min(3, len(tokens))
           and HONORIFIC.fullmatch(tokens[skip] or "")
           and skip + 1 < len(tokens) and _caps_token(tokens[skip + 1])):
        skip += 1
    run = 0
    for tok in tokens[skip:]:
        if tok and _caps_token(tok):
            run += 1
        else:
            break
    body = tokens[skip:skip + run]
    # require at least one multi-letter caps word (skip bare "I did..." etc.)
    if run == 0 or not any(
            len(t.strip(".,;:")) > 1 and t.strip(".,;:") not in KEEP_AS_IS
            for t in body):
        return text, None
    if require_lower_follow and not (
            skip + run < len(tokens) and re.match(r"[a-z]", tokens[skip + run])):
        return text, None
    if run > MAX_RUN:
        return text, "skipped-long-run"
    conv = [_convert_token(t, skip == 0 and i == 0) for i, t in enumerate(body)]
    if conv == body:
        return text, None
    return (lead + " ".join(tokens[:skip] + conv + tokens[skip + run:]),
            "converted")

def decap_all_paragraphs(text):
    """Apply decap_opening to every paragraph: the first with the original
    rule, later ones with the lowercase-follower guard. Returns
    (text, n_converted, n_skipped, samples) where samples pair each
    conversion's before/after opening."""
    parts = re.split(r"(\n\s*\n)", text)
    converted, skipped, samples = 0, 0, []
    for idx in range(0, len(parts), 2):
        seg = parts[idx]
        if not seg.strip():
            continue
        new, status = decap_opening(seg, require_lower_follow=(idx > 0))
        if status == "converted":
            converted += 1
            samples.append((seg[:90], new[:90]))
            parts[idx] = new
        elif status == "skipped-long-run":
            skipped += 1
    return "".join(parts), converted, skipped, samples

# ------------------------------------- duplicated death-line strip rules --

# date-first: "Died(,) June 10, 1876, at/in <place>, aged 79."
# place-first: "Died at Oswego, N. Y., May 30, 1878, aged 67." (aged required
# here so prose openings like Waggaman 1885 can never match)
# verb-notice: "Killed in battle June 25, 1876, ..., aged 37." (aged required,
# and no prose pronouns/verbs - Freeman 1921 "..., he quietly passed away"
# is a real opening and must survive)
DIED_LINE = re.compile(
    rf"^Died,?\s+({MONTHS}|[A-Z][a-z]{{2,4}}\.)\s+\d{{1,2}}[a-z]{{0,2}},?\s+"
    rf"[I1][789]\d\d(,\s+(at|in|near)\s+[^\n]+?)?(,?\s+aged\s+\d+[^\n]*?)?\.?$"
    rf"|^Died,?\s+(at|in|near)\s+[^\n]{{2,80}},\s+({MONTHS}|[A-Z][a-z]{{2,4}}\.)"
    rf"\s+\d{{1,2}}[a-z]{{0,2}},?\s+[I1][789]\d\d,\s+aged\s+\d+[^\n]*?\.?$")
VERB_NOTICE = re.compile(
    r"^(?:Killed|Drowned|Instantly killed)\b[^\n]{0,150},?\s+aged\s+\d+"
    r"[^\n]{0,20}\.$")
PROSE_WORDS = re.compile(r"\b(?:he|He|she|She|his|her|was|were|who)\b")

def strip_died_line(rec):
    """Remove a leading 'Died/Killed/Drowned <date>, at <place>, aged N.'
    line when it duplicates the record's structured death fields and prose
    follows."""
    text = rec.get("obit_text") or ""
    if "\n" not in text:
        return text, False
    first, rest = text.split("\n", 1)
    rest = rest.lstrip("\n")
    first = first.strip()
    if not rest.strip():
        return text, False
    if not (DIED_LINE.match(first)
            or (VERB_NOTICE.match(first) and not PROSE_WORDS.search(first))):
        return text, False
    # cross-check: the line must carry the record's death year
    year = (rec.get("date_of_death") or rec.get("date_of_death_raw") or "")
    m = re.search(r"1[789]\d\d", str(year))
    if m and m.group(0) not in first.replace("I9", "19"):
        return text, False
    return rest, True

# The notice sentence: "...<name>..., class of YYYY, ... <death year>
# [, at <place>, aged N years]." - matched lazily so a same-line prose tail
# survives ("...Oct. 17, 1869. The following notice..." keeps its tail).
# 1870-only: that report prints every memorial this way. Similar-shaped
# openings in later reports (Stith 1920, Barker 1930, Kephart 1930) are real
# first sentences carrying narrative detail and are left alone.
NOTICE_LINE = re.compile(
    r"^(?P<notice>[^\n]*?,\s+class of \d{4},?[^\n]*?"
    r"1[789]\d\d[^.\n]{0,90}\.)\s*(?P<tail>[^\n]*)$")

def strip_notice_line(rec):
    """Remove a leading '<rank name>, ..., class of YYYY, ... <date>.'
    notice sentence when it names the graduate + class + death year and
    prose follows. 1870 report only."""
    text = rec.get("obit_text") or ""
    if rec.get("source_report_year") != 1870 or "\n" not in text:
        return text, False
    first, rest = text.split("\n", 1)
    rest = rest.lstrip("\n")
    if not rest.strip() or len(first) > 400:
        return text, False
    m = NOTICE_LINE.match(first.strip())
    if not m:
        return text, False
    notice, tail = m.group("notice"), m.group("tail").strip()
    last = (rec.get("last_name") or "").lower()
    cls = str(rec.get("class_year") or "")
    year = (rec.get("date_of_death") or rec.get("date_of_death_raw") or "")
    ym = re.search(r"1[789]\d\d", str(year))
    if not (last and last in notice.lower() and cls
            and f"class of {cls}" in notice
            and ym and ym.group(0) in notice.replace("I9", "19")):
        return text, False
    return (tail + "\n\n" + rest) if tail else rest, True

def strip_author_trail(rec):
    """Remove a final line that just repeats the author field
    ('(Classmate.)' with author = 'Classmate')."""
    text = rec.get("obit_text") or ""
    author = (rec.get("author") or "").strip()
    if not author or "\n" not in text:
        return text, False
    body, last = text.rstrip().rsplit("\n", 1)
    norm = lambda s: re.sub(r"[\s().,—-]+", "", s).casefold()
    if norm(last) and norm(last) == norm(author):
        return body.rstrip(), True
    return text, False

# ---------------------------------------------------------------- driver --

def apply_rules(text, rules, occ_counter, rec_rules):
    for name, rx, repl in rules:
        if callable(repl):
            # count only real changes - guard-rejecting functions return the
            # match unchanged and must not register as occurrences (they
            # would report forever and fake non-idempotence)
            changed = [0]
            def wrapped(m, _repl=repl, _c=changed):
                out = _repl(m)
                if out != m.group(0):
                    _c[0] += 1
                return out
            text = rx.sub(wrapped, text)
            n = changed[0]
        else:
            text, n = rx.subn(repl, text)
        if n:
            occ_counter[name] += n
            rec_rules.add(name)
    return text

def process_file(path, occ, rec_hits, logs):
    recs = json.loads(path.read_text(encoding="utf-8"))
    changed = False
    for rec in recs:
        key = (f"{rec.get('source_report_year')} {rec.get('last_name')} "
               f"p{rec.get('page_number')}")
        touched = set()

        text = rec.get("obit_text") or ""
        if text:
            new, did = strip_died_line(rec)
            if did:
                touched.add("strip died-line")
                logs["died"].append(f"{key}: {text.splitlines()[0][:100]}")
                text = new
            rec["obit_text"] = text
            new, did = strip_notice_line(rec)
            if did:
                touched.add("strip notice-line")
                logs["died"].append(
                    f"{key} [notice]: {text.splitlines()[0][:100]}")
                text = new
                rec["obit_text"] = text
            new, did = strip_author_trail(rec)
            if did:
                touched.add("strip author-trail")
                logs["author"].append(f"{key}: {text.rstrip().splitlines()[-1][:80]}")
                text = new

            new, n_conv, n_skip, samples = decap_all_paragraphs(text)
            if n_conv:
                touched.add("decap opening")
                for before, after in samples:
                    logs["decap"].append(f"{key}\n  - {before!r}\n  + {after!r}")
                text = new
            if n_skip:
                logs["skipped"].append(
                    f"{key}: {n_skip} caps run(s) > {MAX_RUN} tokens")

            text = apply_rules(text, TEXT_RULES, occ, touched)
            if text != rec["obit_text"]:
                rec["obit_text"] = text

        for field in ("author", "location_of_death"):
            val = rec.get(field)
            if val:
                new = apply_rules(val, FIELD_RULES, occ, touched)
                if new != val:
                    rec[field] = new
                    touched.add(f"field {field}")

        if touched:
            changed = True
            for t in touched:
                rec_hits[t] += 1
            logs["records"] += 1
    return recs, changed

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "--report"
    if mode not in ("--report", "--apply"):
        sys.exit("usage: normalize.py [--report|--apply]")

    files = sorted(PARTS.glob("*.json")) + [PILOT]
    occ, rec_hits = Counter(), Counter()
    logs = {"died": [], "author": [], "decap": [], "skipped": [], "records": 0}
    changed_files = 0

    for path in files:
        recs, changed = process_file(path, occ, rec_hits, logs)
        if changed:
            changed_files += 1
            if mode == "--apply":
                path.write_text(
                    json.dumps(recs, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")

    REPORT_DIR.mkdir(exist_ok=True)
    (REPORT_DIR / "decap_openings.txt").write_text(
        "\n".join(logs["decap"]), encoding="utf-8")
    (REPORT_DIR / "stripped_lines.txt").write_text(
        "\n".join(["# died/notice lines removed:"] + logs["died"] +
                  ["", "# author-trail lines removed:"] + logs["author"] +
                  ["", "# skipped (manual look):"] + logs["skipped"]),
        encoding="utf-8")

    print(f"mode: {mode}   files touched: {changed_files}/{len(files)}   "
          f"records touched: {logs['records']}")
    print(f"\n{'rule':<22}{'occurrences':>12}")
    for name, n in occ.most_common():
        print(f"{name:<22}{n:>12}")
    print(f"\n{'structural change':<22}{'records':>12}")
    for name in ("strip died-line", "strip notice-line", "strip author-trail",
                 "decap opening"):
        print(f"{name:<22}{rec_hits.get(name, 0):>12}")
    print(f"\nreports written to {REPORT_DIR}")
    if logs["skipped"]:
        print(f"ATTN: {len(logs['skipped'])} record(s) skipped, see report")

if __name__ == "__main__":
    main()
