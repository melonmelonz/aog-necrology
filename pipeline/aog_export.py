"""Build dist/aog-import.csv - the AOG's database-import spreadsheet.

Same columns as necrology.csv, with the two changes the AOG asked for
(Desrae, July 2026) plus their nice-to-haves:

- cullum_number in their key format: "1605-1853" (cullum-hyphen-classyear);
  blank when no Cullum number is known (class_year column still carries the
  class), bare cullum when the class is unknown.
- a final `note` column: the memorial as one line of HTML, ready to post -
  centered bold header (name / No. + Class / death line / interment),
  the article body in <p> tags with quoted passages as <blockquote>,
  the author right-aligned, and a centered source link (<a href>) to the
  scanned page with the reunion date and printed page numbers.

Run after build_db.py; site_data.py copies the file to the site downloads.
"""
import csv
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
REPORT_META = ROOT / "data" / "report_meta.json"

COLUMNS = [
    "id", "last_name", "first_name", "middle_name", "name_raw",
    "class_year", "class_label", "cullum_number",
    "date_of_death", "date_of_death_raw", "location_of_death", "age_at_death",
    "date_of_birth", "date_of_birth_raw", "interment_location",
    "entry_type", "obit_text", "author",
    "source_report_year", "page_number", "page_end",
    "page_printed", "page_printed_end", "obit_link",
    "source_item_id", "status", "confidence", "confidence_notes",
    "needs_vision", "note",
]

OPEN = ('"', "“")
CLOSE = ('"', "”")
CAP = 6  # multi-paragraph quote-run cap (mirrors site/src/app/exports.ts)

CENTER = '<p style="text-align:center">'


def paragraphs(text):
    return [re.sub(r"\s+", " ", p).strip()
            for p in re.split(r"\n\s*\n", text or "") if p.strip()]


def quote_blocks(paras):
    """Python mirror of quoteBlocks() in site/src/app/exports.ts - whole
    quoted paragraphs, colon-opened quote spans, multi-paragraph runs."""
    out = []
    i = 0
    while i < len(paras):
        t = paras[i].strip()
        if len(t) >= 80 and t.startswith(OPEN) and t.endswith(CLOSE):
            out.append((t, True))
            i += 1
            continue
        if len(t) >= 80 and t.startswith(OPEN) and not t.endswith(CLOSE):
            closed = -1
            for j in range(i + 1, min(i + CAP, len(paras))):
                tj = paras[j].strip()
                if tj.endswith(CLOSE):
                    if tj.startswith(OPEN) or not re.search(r'["“”]',
                                                            tj[:-1]):
                        closed = j
                    break
                if not tj.startswith(OPEN):
                    break
            if closed > i:
                for k in range(i, closed + 1):
                    out.append((paras[k].strip(), True))
                i = closed + 1
                continue
        if not t.startswith(OPEN) and t.endswith(CLOSE):
            ms = list(re.finditer(r'[:,]\s(["“])', t))
            if ms:
                q = t.index(ms[-1].group(1), ms[-1].start())
                if len(t) - q >= 90:
                    out.append((t[:q].rstrip(), False))
                    out.append((t[q:], True))
                    i += 1
                    continue
        out.append((t, False))
        i += 1
    return out


def strip_date_ordinals(s):
    return re.sub(r"(\d{1,2})(?:st|nd|rd|th|d)\b", r"\1", s)


def tighten_abbrevs(s):
    return re.sub(r"\b([NS])\. ([YJCHM])\.|\b([RPD])\. ([IC])\.",
                  lambda m: (f"{m.group(1)}.{m.group(2)}." if m.group(1)
                             else f"{m.group(3)}.{m.group(4)}."), s)


def heading_name(r):
    """Structured-fields header name (no ranks/titles; keep Jr./Sr./III;
    no trailing period) - mirrors docxHeadingName in exports.ts."""
    given = " ".join(x for x in (r.get("first_name"), r.get("middle_name")) if x)
    base = f"{given} {r['last_name']}".strip() if given else \
        (r.get("last_name") or r.get("name_raw") or "").strip()
    raw = r.get("name_raw") or ""
    m = re.search(r",?\s*(JR|SR)\.?$|,?\s+(II|III|IV)$", raw, re.IGNORECASE)
    if m and not re.search(r",?\s*(JR|SR)\.?$|,?\s+(II|III|IV)$", base,
                           re.IGNORECASE):
        s = (m.group(1) or m.group(2)).upper()
        base += f", {s}." if s in ("JR", "SR") else f" {s}"
    base = base.upper()
    # no period after the name - but Jr./Sr. keep theirs
    if not base.endswith(("JR.", "SR.")):
        base = base.rstrip(".")
    return base


def death_line(r):
    date = strip_date_ordinals(r.get("date_of_death_raw")
                               or r.get("date_of_death") or "")
    line = f"Died {date}" if date else ""
    place = tighten_abbrevs(r.get("location_of_death") or "")
    if place:
        line += f", at {place}" if line else f"Died at {place}"
    if r.get("age_at_death") is not None:
        line += f"{'' if line else 'Died'}, aged {r['age_at_death']} years"
    if not line:
        return ""
    return line if line.endswith(".") else line + "."


def page_cite(r):
    start = r.get("page_printed") or r.get("page_number")
    end = r.get("page_printed_end") or r.get("page_end")
    if start is None:
        return ""
    return f"pp. {start}–{end}" if end and end != start else f"p. {start}"


def build_note(r, report_dates):
    e = html.escape
    parts = []
    parts.append(f"{CENTER}<strong>{e(heading_name(r))}</strong></p>")
    idbits = []
    if r.get("cullum_number"):
        idbits.append(f"No. {e(str(r['cullum_number']))}")
    if r.get("class_year") is not None:
        idbits.append(f"Class of {r['class_year']}")
    elif r.get("class_label"):
        idbits.append(e(r["class_label"]))
    if idbits:
        parts.append(f"{CENTER}<strong>{' &middot; '.join(idbits)}</strong></p>")
    dl = death_line(r)
    if dl:
        parts.append(f"{CENTER}<strong>{e(dl)}</strong></p>")
    if r.get("interment_location"):
        loc = tighten_abbrevs(r["interment_location"])
        dot = "" if loc.endswith(".") else "."
        parts.append(f"{CENTER}<strong>Interred at {e(loc)}{dot}</strong></p>")

    for text, quote in quote_blocks(paragraphs(r.get("obit_text"))):
        p = f"<p>{e(text)}</p>"
        parts.append(f"<blockquote>{p}</blockquote>" if quote else p)

    if r.get("author"):
        parts.append(f'<p style="text-align:right">— {e(r["author"])}</p>')

    if r.get("obit_link"):
        date = report_dates.get(str(r["source_report_year"]), {}).get("date") \
            or str(r["source_report_year"])
        cite = page_cite(r)
        label = f"Annual Report, {date}" + (f", {cite}" if cite else "")
        parts.append(f'{CENTER}<a href="{e(r["obit_link"])}">{e(label)} '
                     "&middot; U.S. Military Academy Library</a></p>")
    return "".join(parts)


def cullum_key(r):
    cul, cls = r.get("cullum_number"), r.get("class_year")
    if not cul:
        return ""
    return f"{cul}-{cls}" if cls is not None else str(cul)


def main():
    records = json.loads((DIST / "necrology.json").read_text(encoding="utf-8"))
    report_dates = (json.loads(REPORT_META.read_text(encoding="utf-8"))
                    if REPORT_META.exists() else {})

    out = DIST / "aog-import.csv"
    n_key = n_nocul = n_noclass = 0
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        w.writeheader()
        for r in records:
            row = dict(r)
            key = cullum_key(r)
            row["cullum_number"] = key
            if not key:
                n_nocul += 1
            elif "-" not in key:
                n_noclass += 1
            else:
                n_key += 1
            note = build_note(r, report_dates)
            row["note"] = note
            # every cell single-lined - Excel shatters newline-bearing
            # cells that pass its 32,767-character limit into extra rows
            for k, v in row.items():
                if isinstance(v, str) and ("\n" in v or "\r" in v):
                    row[k] = " ".join(v.split())
            assert not any(isinstance(v, str) and ("\n" in v or "\r" in v)
                           for v in row.values())
            w.writerow(row)

    print(f"wrote {out}: {len(records)} rows")
    print(f"  cullum-class keys: {n_key}; cullum only: {n_noclass}; "
          f"no cullum (blank): {n_nocul}")


if __name__ == "__main__":
    main()
