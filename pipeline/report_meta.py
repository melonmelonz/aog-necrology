"""Derive per-report metadata from the harvested page OCR.

Two facts the reports carry but our records don't:

1. The reunion date ("JUNE 17, 1870") - printed on the title page and in the
   running header of most pages. Majority vote across every header
   occurrence beats any single garbled read.
2. The printed page number of each PDF page - `page_number` in the dataset
   is the PDF page index (per extraction-spec.md); the number PRINTED on
   the page differs by front matter and, in 1895-1927, by unnumbered
   portrait plates inserted THROUGHOUT the volume, so the offset drifts
   within a year (1917 runs +0 to +18). We therefore keep per-page ANCHORS
   (pdf_index, printed_number) read from the running headers, smoothed for
   OCR outliers; `printed_page()` maps any pdf index via nearest anchor.

Writes data/report_meta.json and site/src/app/report-dates.ts (both
committed; regenerate with `python pipeline/report_meta.py`).
"""
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ROOT / "data" / "pages"
OUT_JSON = ROOT / "data" / "report_meta.json"
OUT_TS = ROOT / "site" / "src" / "app" / "report-dates.ts"

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
MONTH_RX = "|".join(m.upper() for m in MONTHS)

def deglyph(s):
    """OCR digit fixes inside numeric tokens: I/l/i->1, O/o/Q->0."""
    return (s.replace("I", "1").replace("l", "1").replace("i", "1")
             .replace("|", "1").replace("O", "0").replace("o", "0")
             .replace("Q", "0"))

DATE_RX = re.compile(
    rf"(?:ANNUAL\s+RE\s?-?\s?(?:UN[Il1]ON|PORT)|REUN[Il1]ON)[,.]?\s+"
    rf"({MONTH_RX})\s+([\dIlOoi]{{1,2}})\s*(?:st|nd|rd|th)?\s*[,.]?\s*"
    rf"([\dIlOQ]{{4}})",
    re.IGNORECASE)
# a printed folio: a 1-3 digit number at either edge of a running-header
# line ("38 ANNUAL REUNION, JUNE..." / "...JUNE 13, 1905. 39"), possibly
# OCR-glued ("78Ana eot..."), or a line that is nothing but the number
HEADERISH = re.compile(r"ANNUAL|REUN|REPOR", re.IGNORECASE)
FOLIO_EDGE = re.compile(r"^(\d{1,3})(?=[ A-Za-z])|(?<=[ .,])(\d{1,3})\s*$")
FOLIO_ALONE = re.compile(r"^(\d{1,3})$")

def derive(year, pages):
    date_votes = Counter()
    anchors = []  # (pdf_index, printed_number)
    for p in pages:
        text = p.get("text") or ""
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if not lines:
            continue
        head = " ".join(lines[:2])
        for m in DATE_RX.finditer(text if p["page_num"] <= 3 else head):
            month = m.group(1).capitalize()
            day, yr = deglyph(m.group(2)), deglyph(m.group(3))
            if day.isdigit() and yr.isdigit() and 1 <= int(day) <= 31 \
                    and int(yr) == year:
                date_votes[f"{month} {int(day)}, {year}"] += 1
        if p["page_num"] <= 4:
            continue
        for ln in lines[:3]:
            m = None
            if FOLIO_ALONE.match(ln):
                m = FOLIO_ALONE.match(ln)
            elif HEADERISH.search(ln):
                m = FOLIO_EDGE.search(ln)
            if not m:
                continue
            n = int(m.group(1) or m.group(m.lastindex or 1))
            if 1 <= n <= 900 and abs(p["page_num"] - n) <= 40:
                anchors.append((p["page_num"], n))
                break
    # drop OCR-outlier anchors: a genuine offset persists across neighboring
    # header pages; an isolated offset within +-6 pdf pages is a misread
    kept = []
    for i, (pdf, n) in enumerate(anchors):
        off = pdf - n
        neighbors = [a for a in anchors[max(0, i - 3):i + 4]
                     if a != (pdf, n) and abs(a[0] - pdf) <= 6]
        if not neighbors or any(a[0] - a[1] == off for a in neighbors):
            kept.append((pdf, n))
    offsets = [pdf - n for pdf, n in kept]
    date = date_votes.most_common(1)
    return {
        "date": date[0][0] if date else None,
        "date_votes": date[0][1] if date else 0,
        "anchors": kept,
        "offset_min": min(offsets) if offsets else 0,
        "offset_max": max(offsets) if offsets else 0,
        "anchor_count": len(kept),
        "anchor_dropped": len(anchors) - len(kept),
    }

def printed_page(meta_for_year, pdf_index):
    """Map a PDF page index to the printed page number via nearest anchor.
    meta_for_year is one year's entry from report_meta.json."""
    if pdf_index is None:
        return None
    anchors = meta_for_year.get("anchors") or []
    if not anchors:
        return pdf_index
    best = min(anchors, key=lambda a: (abs(a[0] - pdf_index), a[0]))
    return pdf_index - (best[0] - best[1])

def main():
    meta = {}
    for f in sorted(PAGES.glob("*.jsonl")):
        year = int(f.stem)
        pages = [json.loads(ln) for ln in
                 f.read_text(encoding="utf-8").splitlines() if ln.strip()]
        meta[year] = derive(year, pages)
        m = meta[year]
        flag = "  NO-DATE" if not m["date"] else ""
        rng = (f"{m['offset_min']:+d}" if m["offset_min"] == m["offset_max"]
               else f"{m['offset_min']:+d}..{m['offset_max']:+d}")
        print(f"{year}: {str(m['date']):<22} ({m['date_votes']:>3} votes)  "
              f"offset {rng:<9} anchors {m['anchor_count']:>3} "
              f"(-{m['anchor_dropped']} outliers){flag}")

    OUT_JSON.write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")

    lines = [
        "// GENERATED by pipeline/report_meta.py - do not hand-edit.",
        "// Reunion date of each annual report, majority-voted from the",
        "// running headers of the scanned pages.",
        "export const REPORT_DATES: Record<number, string> = {",
    ]
    for year, m in sorted(meta.items()):
        if m["date"]:
            lines.append(f'  {year}: "{m["date"]}",')
    lines.append("};")
    OUT_TS.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {OUT_JSON} and {OUT_TS}")

if __name__ == "__main__":
    main()
