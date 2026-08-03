// Export of the register in two registers:
//
//   1. Memorial documents (print / PDF) — a single graduate, a whole year's
//      necrology, or the entire record, typeset as dignified memorial pages.
//   2. Data (CSV / JSON) of the current search results, for archival/data use.
//
// Everything is generated in the browser from records already loaded — no
// dependencies, so it works on the fully static site.

import { REPORT_DATES } from "./report-dates";

/** A full record as stored in data/years/{year}.json (the complete schema). */
export type Memorial = {
  id: string;
  last_name: string;
  first_name: string | null;
  middle_name: string | null;
  name_raw: string | null;
  class_year: number | null;
  class_label: string | null;
  cullum_number: string | null;
  date_of_death: string | null;
  date_of_death_raw: string | null;
  location_of_death: string | null;
  age_at_death: number | null;
  date_of_birth_raw: string | null;
  interment_location: string | null;
  obit_text: string;
  author: string | null;
  entry_type: string;
  source_report_year: number;
  page_number: number | null;
  page_end: number | null;
  page_printed: number | null;
  page_printed_end: number | null;
  obit_link: string | null;
  confidence: string;
  needs_vision: boolean;
};

/* ---------- shared helpers ---------- */

/** The pages as printed (for citations); PDF indices are the fallback. */
function printedPages(m: Memorial): { start: number | null; end: number | null } {
  const start = m.page_printed ?? m.page_number;
  const end = m.page_printed_end ?? m.page_end;
  return { start, end: end != null && end !== start ? end : null };
}

/** "p. 33" / "pp. 18–24" (AOG style: p./pp., en dash). */
function pageCitation(m: Memorial): string {
  const { start, end } = printedPages(m);
  if (start == null) return "";
  return end != null ? `pp. ${start}–${end}` : `p. ${start}`;
}

/** "June 14, 1872" when the reunion date is known, else the bare year. */
function reportDate(m: Memorial): string {
  return REPORT_DATES[m.source_report_year] ?? String(m.source_report_year);
}

/** Death-line copy edits per the AOG: no ordinals ("July 28th," -> "July
 * 28,"), no spaces inside two-letter state abbreviations ("R. I." -> "R.I."). */
function stripDateOrdinals(s: string): string {
  return s.replace(/(\d{1,2})(?:st|nd|rd|th|d)\b/g, "$1");
}
function tightenAbbrevs(s: string): string {
  return s.replace(/\b([NS])\. ([YJCHM])\.|\b([RPD])\. ([IC])\./g, (full, a, b, c, d) =>
    a ? `${a}.${b}.` : `${c}.${d}.`,
  );
}

function naturalName(m: {
  first_name?: string | null;
  middle_name?: string | null;
  last_name?: string;
  name_raw?: string | null;
}): string {
  const given = [m.first_name, m.middle_name].filter(Boolean).join(" ");
  if (m.last_name && given) return `${given} ${m.last_name}`;
  if (m.last_name) return m.last_name;
  return m.name_raw || "";
}

function classText(m: { class_year: number | null; class_label: string | null }): string {
  if (m.class_label) return m.class_label;
  if (m.class_year != null) return `Class of ${m.class_year}`;
  return "";
}

function esc(v: string | number | null | undefined): string {
  return (v == null ? "" : String(v))
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

/* ---------- memorial documents (print / PDF) ---------- */

function factsLine(m: Memorial): string {
  const parts: string[] = [];
  const cls = classText(m);
  if (cls) parts.push(cls);
  if (m.cullum_number) parts.push(`Cullum No.&nbsp;${esc(m.cullum_number)}`);
  return parts.join("&nbsp;&nbsp;·&nbsp;&nbsp;");
}

function deathLine(m: Memorial): string {
  const bits: string[] = [];
  if (m.date_of_death_raw) bits.push(`Died ${esc(stripDateOrdinals(m.date_of_death_raw))}`);
  if (m.location_of_death) bits.push(`at ${esc(tightenAbbrevs(m.location_of_death))}`);
  let line = bits.join(", ");
  if (m.age_at_death != null) line += `${line ? "" : "Died"}, aged ${m.age_at_death} years`;
  return line ? line + "." : "";
}

function memorialHTML(m: Memorial): string {
  const blocks = quoteBlocks(obitParagraphs(m.obit_text || ""));

  const body = blocks.length
    ? `<div class="mem-body">${blocks
        .map((b) => `<p${b.quote ? ' class="mem-quote"' : ""}>${esc(b.text)}</p>`)
        .join("")}</div>`
    : `<p class="mem-none">A death notice recorded in the annual report; no memorial was printed.</p>`;

  const source: string[] = [
    `Annual Report of the Association of Graduates, ${esc(reportDate(m))}`,
  ];
  const cite = pageCitation(m);
  if (cite) source[0] += `, ${cite.replace(" ", "&nbsp;")}`;
  source[0] += ".";
  source.push("U.S. Military Academy Library, Digital Collections.");

  const interred = m.interment_location
    ? `Interred at ${esc(tightenAbbrevs(m.interment_location))}${/[.]$/.test(m.interment_location) ? "" : "."}`
    : "";

  return `
  <article class="mem">
    <h2 class="mem-name">${esc(naturalName(m))}</h2>
    ${factsLine(m) ? `<p class="mem-facts">${factsLine(m)}</p>` : ""}
    ${deathLine(m) ? `<p class="mem-death">${deathLine(m)}</p>` : ""}
    ${interred ? `<p class="mem-death">${interred}</p>` : ""}
    <div class="mem-rule"></div>
    ${body}
    ${m.author ? `<p class="mem-author">— ${esc(m.author)}</p>` : ""}
    <p class="mem-source">${source.join(" ")}</p>
  </article>`;
}

function printDocument(memorials: Memorial[], heading: string, sub: string): string {
  const dated = new Date().toLocaleDateString("en-US", {
    year: "numeric",
    month: "long",
    day: "numeric",
  });
  return `<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>${esc(heading)}${sub ? " — " + esc(sub) : ""}</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;1,400&family=EB+Garamond:ital,wght@0,400;0,500;1,400&display=swap');
  @page { margin: 1in 1in 0.9in; }
  * { box-sizing: border-box; }
  body {
    font-family: 'EB Garamond', Garamond, 'Times New Roman', serif;
    color: #20242a; line-height: 1.7; margin: 0;
    -webkit-print-color-adjust: exact; print-color-adjust: exact;
  }
  .doc-head { text-align: center; margin: 0 0 2.4rem; }
  .doc-eyebrow {
    font-variant: small-caps; letter-spacing: 0.24em; font-size: 0.8rem;
    color: #697079; margin: 0;
  }
  .doc-title {
    font-family: 'Cormorant Garamond', Garamond, serif; font-weight: 500;
    font-size: 2.1rem; letter-spacing: 0.16em; text-transform: uppercase;
    margin: 0.5rem 0 0.2rem; color: #20242a;
  }
  .doc-sub { font-style: italic; color: #4a5058; margin: 0; }
  .doc-headrule { width: 3rem; height: 0; border-top: 1.5px solid #8a6f2e; margin: 1rem auto 0; }

  .mem { max-width: 34rem; margin: 0 auto; padding: 0.2in 0 0.4in; page-break-inside: avoid; }
  .mem + .mem { border-top: 1px solid #cbccc6; padding-top: 0.55in; }
  .mem-name {
    font-family: 'Cormorant Garamond', Garamond, serif; font-weight: 500;
    text-align: center; text-transform: uppercase; letter-spacing: 0.14em;
    font-size: 1.7rem; margin: 0 0 0.35rem; color: #20242a;
  }
  .mem-facts { text-align: center; font-variant: small-caps; letter-spacing: 0.08em; color: #697079; margin: 0 0 0.15rem; font-size: 0.95rem; }
  .mem-death { text-align: center; font-style: italic; color: #4a5058; margin: 0.1rem 0 0; }
  .mem-rule { width: 2.2rem; border-top: 1px solid #b4b5ae; margin: 1rem auto 1.3rem; }
  .mem-body p { text-indent: 1.5em; margin: 0 0 0.35rem; text-align: justify; }
  .mem-body p:first-child { text-indent: 0; }
  .mem-body p.mem-quote { margin: 0.3rem 1.5em 0.55rem; text-indent: 0; }
  .mem-none { text-align: center; font-style: italic; color: #697079; }
  .mem-author { text-align: right; font-variant: small-caps; letter-spacing: 0.1em; margin: 1.1rem 0 0; color: #20242a; }
  .mem-source { margin: 1.4rem 0 0; padding-top: 0.6rem; border-top: 1px solid #cbccc6; font-size: 0.8rem; color: #697079; text-align: center; }

  .doc-foot { text-align: center; color: #8b9099; font-size: 0.72rem; letter-spacing: 0.04em; margin: 2.4rem 0 0; }
  @media screen { body { background: #f1f1ec; padding: 2rem 1rem; } .sheet { background: #fff; max-width: 46rem; margin: 0 auto; padding: 3rem 2.5rem; box-shadow: 0 24px 60px -40px rgba(20,23,26,.5); } }
  @media print { .sheet { padding: 0; } }
</style></head><body>
<div class="sheet">
  <header class="doc-head">
    <p class="doc-eyebrow">Association of Graduates · United States Military Academy</p>
    <h1 class="doc-title">${esc(heading)}</h1>
    ${sub ? `<p class="doc-sub">${esc(sub)}</p>` : ""}
    <div class="doc-headrule"></div>
  </header>
  ${memorials.map(memorialHTML).join("\n")}
  <p class="doc-foot">${memorials.length.toLocaleString()} memorial${memorials.length === 1 ? "" : "s"} · prepared ${dated} · text transcribed from the original reports, lightly corrected.</p>
</div>
<script>window.onload=function(){setTimeout(function(){window.print()},400)}</script>
</body></html>`;
}

/** Open a print/PDF window of one or more memorials, typeset as documents. */
export function printMemorials(memorials: Memorial[], heading: string, sub = "") {
  if (!memorials.length) return;
  const w = window.open("", "_blank");
  if (!w) return;
  w.document.write(printDocument(memorials, heading, sub));
  w.document.close();
}

/* ---------- data export of search results (CSV / JSON) ---------- */

export type ResultRow = {
  ln: string;
  fn: string;
  mn: string;
  raw: string;
  cls: number | null;
  clsl: string | null;
  cul: string | null;
  dod: string | null;
  dodr: string | null;
  loc: string | null;
  type: string;
  year: number;
  page: number | null;
};

const HEADERS = [
  "last_name",
  "first_name",
  "middle_name",
  "name_as_printed",
  "class",
  "cullum_number",
  "date_of_death",
  "date_of_death_printed",
  "place_of_death",
  "entry_type",
  "report_year",
  "page",
];

function classOf(r: ResultRow): string {
  return r.clsl || (r.cls != null ? String(r.cls) : "");
}

function csvCell(v: string): string {
  return /[",\n]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v;
}

export function toCSV(rows: ResultRow[]): string {
  const lines = [HEADERS.join(",")];
  for (const r of rows) {
    lines.push(
      [
        r.ln,
        r.fn,
        r.mn,
        r.raw,
        classOf(r),
        r.cul ?? "",
        r.dod ?? "",
        r.dodr ?? "",
        r.loc ?? "",
        r.type,
        String(r.year),
        r.page != null ? String(r.page) : "",
      ]
        .map((v) => csvCell(v == null ? "" : String(v)))
        .join(","),
    );
  }
  return "﻿" + lines.join("\r\n"); // BOM so Excel reads UTF-8
}

export function toJSON(rows: ResultRow[]): string {
  return JSON.stringify(
    rows.map((r) => ({
      last_name: r.ln,
      first_name: r.fn || null,
      middle_name: r.mn || null,
      name_as_printed: r.raw || null,
      class: classOf(r) || null,
      cullum_number: r.cul,
      date_of_death: r.dod,
      date_of_death_printed: r.dodr,
      place_of_death: r.loc,
      entry_type: r.type,
      report_year: r.year,
      page: r.page,
    })),
    null,
    2,
  );
}

/** Trigger a browser download of an in-memory Blob — the shared download mechanism. */
export function downloadBlob(filename: string, blob: Blob) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function downloadText(filename: string, mime: string, text: string) {
  downloadBlob(filename, new Blob([text], { type: `${mime};charset=utf-8` }));
}

export function exportData(rows: ResultRow[], format: "csv" | "json", label: string) {
  const base = label.replace(/[^\w.-]+/g, "-").replace(/^-+|-+$/g, "") || "aog-necrology";
  if (format === "csv") downloadText(`${base}.csv`, "text/csv", toCSV(rows));
  else downloadText(`${base}.json`, "application/json", toJSON(rows));
}

/* ---------- single memorial as a Word document (.docx) ---------- */
//
// Reconstructs the Association of Graduates memorial-article layout (see the
// specimen the format was decoded from): a source hyperlink, the "Annual Report
// {year} — Pg {n}" citation, a bold centred name / Cullum+class / death line,
// the justified obituary body (with quoted passages indented as block quotes),
// and the author's initials right-aligned. Aptos 12pt, US-Letter, ~0.9" margins.
//
// Built entirely in the browser: `docx` is loaded on demand (dynamic import →
// its own JS chunk, so it costs nothing until someone clicks) and packed to a
// Blob, which works on the fully static site — no server, no API route.

/** Split obituary text into paragraphs, mirroring the register + print output. */
function obitParagraphs(text: string): string[] {
  return (text || "")
    .split(/\n\s*\n/)
    .map((p) => p.replace(/\s+/g, " ").trim())
    .filter(Boolean);
}

// Quoted passages are typeset as indented blocks, the way the reports set
// them. Three shapes (sized against the corpus):
//   1. a wholly quoted paragraph — opens AND closes with a quote (1,148);
//   2. a multi-paragraph quote — opens with a quote, and the closing quote
//      arrives at the end of a later paragraph. Continuation paragraphs must
//      re-open with a quote (the period convention), and the closer must
//      re-open or be a clean bare continuation (no quote characters other
//      than its final close) — otherwise narration that merely ends in a
//      short inline quote ("Reveille.") would be swallowed into the block.
//      A 6-paragraph cap protects against OCR-lost closing quotes;
//   3. a quote opening mid-paragraph after ":" or "," and running to the
//      paragraph's end ("...issued the following order: \"...\"") — split
//      into flat narration + an indented quote block (941).
// Length guards keep short inline quips flat.
const OPEN_QUOTES = ['"', "“"]; //  "  “
const CLOSE_QUOTES = ['"', "”"]; //  "  ”
const QUOTE_RUN_CAP = 6;
const startsQuote = (t: string) => OPEN_QUOTES.some((q) => t.startsWith(q));
const endsQuote = (t: string) => CLOSE_QUOTES.some((q) => t.endsWith(q));

type BodyPara = { text: string; quote: boolean };

function quoteBlocks(paras: string[]): BodyPara[] {
  const out: BodyPara[] = [];
  let i = 0;
  while (i < paras.length) {
    const t = paras[i].trim();
    // 1. wholly quoted paragraph
    if (t.length >= 80 && startsQuote(t) && endsQuote(t)) {
      out.push({ text: t, quote: true });
      i++;
      continue;
    }
    // 2. multi-paragraph quote run
    if (t.length >= 80 && startsQuote(t) && !endsQuote(t)) {
      let closed = -1;
      for (let j = i + 1; j < Math.min(i + QUOTE_RUN_CAP, paras.length); j++) {
        const tj = paras[j].trim();
        if (endsQuote(tj)) {
          // the closer must re-open the quote, or carry no quote characters
          // besides its final close (a clean bare continuation)
          if (startsQuote(tj) || !/["“”]/.test(tj.slice(0, -1))) closed = j;
          break;
        }
        // continuation paragraphs must re-open the quote
        if (!startsQuote(tj)) break;
      }
      if (closed > i) {
        for (let k = i; k <= closed; k++) out.push({ text: paras[k].trim(), quote: true });
        i = closed + 1;
        continue;
      }
    }
    // 3. quote opening mid-paragraph after ":" or "," and running to the end
    if (!startsQuote(t) && endsQuote(t)) {
      const openers = [...t.matchAll(/[:,]\s+(["“])/g)];
      const m = openers.pop();
      if (m && m.index !== undefined) {
        const qStart = t.indexOf(m[1], m.index);
        if (t.length - qStart >= 90) {
          out.push({ text: t.slice(0, qStart).trimEnd(), quote: false });
          out.push({ text: t.slice(qStart), quote: true });
          i++;
          continue;
        }
      }
    }
    out.push({ text: t, quote: false });
    i++;
  }
  return out;
}

/** The centred all-caps name heading, built from the structured name fields
 * (no titles, ranks, or titular suffixes — AOG rule), keeping a generational
 * suffix (Jr./Sr./III) when the as-printed name carries one, and never ending
 * in a period. */
function docxHeadingName(m: Memorial): string {
  let base = naturalName(m) || (m.name_raw || "").trim();
  const suffix = (m.name_raw || "").match(/,?\s*(JR|SR)\.?$|,?\s+(II|III|IV)$/i);
  if (suffix && !/,?\s*(JR|SR)\.?$|,?\s+(II|III|IV)$/i.test(base)) {
    const s = (suffix[1] || suffix[2]).toUpperCase();
    base += s === "JR" || s === "SR" ? `, ${s}.` : ` ${s}`;
  }
  const up = base.toUpperCase();
  // no period after the name — but Jr./Sr. keep theirs
  return /(?:JR|SR)\.$/.test(up) ? up : up.replace(/\.+$/, "");
}

/** "Died {date}, at {place}, aged {age} years." — omitting whatever is
 * missing; date ordinals dropped and state abbreviations tightened (AOG). */
function docxDeathLine(m: Memorial): string {
  const date = stripDateOrdinals(m.date_of_death_raw || m.date_of_death || "");
  let line = "";
  if (date) line = `Died ${date}`;
  const place = m.location_of_death ? tightenAbbrevs(m.location_of_death) : "";
  if (place) line += line ? `, at ${place}` : `Died at ${place}`;
  if (m.age_at_death != null) line += `${line ? "" : "Died"}, aged ${m.age_at_death} years`;
  if (!line) return "";
  return line.endsWith(".") ? line : line + "."; // avoid "Miss.." when a place ends in a period
}

/** `Lastname_ClassYear_memorial.docx`, filesystem-safe. */
export function memorialFilename(m: Memorial): string {
  const last =
    (m.last_name || m.name_raw || "memorial").replace(/[^\w.-]+/g, "-").replace(/^-+|-+$/g, "") ||
    "memorial";
  const year = m.class_year != null ? String(m.class_year) : "n.d.";
  return `${last}_${year}_memorial.docx`;
}

/** Build and download a single memorial as a formatted Word (.docx) document. */
export async function downloadMemorialDocx(record: Memorial): Promise<void> {
  const {
    Document,
    Packer,
    Paragraph,
    TextRun,
    ExternalHyperlink,
    AlignmentType,
    LineRuleType,
  } = await import("docx");

  type Para = InstanceType<typeof Paragraph>;
  type Run = InstanceType<typeof TextRun>;
  const children: Para[] = [];

  // 1. Source URL as a live hyperlink.
  if (record.obit_link) {
    children.push(
      new Paragraph({
        children: [
          new ExternalHyperlink({
            link: record.obit_link,
            children: [new TextRun({ text: record.obit_link, style: "Hyperlink" })],
          }),
        ],
      }),
    );
  }

  // 2. "Annual Report, June 14, 1872, p. 33." — "Annual Report" italic only;
  //    full reunion date, printed page numbers, p./pp. (AOG bibliography style).
  const citation: Run[] = [
    new TextRun({ text: "Annual Report", italics: true }),
    new TextRun({ text: `, ${reportDate(record)}` }),
  ];
  const cite = pageCitation(record);
  citation.push(new TextRun({ text: cite ? `, ${cite}.` : "." }));
  children.push(new Paragraph({ children: citation }));

  // 3. NAME — bold, centred, all-caps; no indent so centring is true.
  children.push(
    new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [new TextRun({ text: docxHeadingName(record), bold: true })],
    }),
  );

  // 4. "No. {cullum}  ⇥  Class of {year}" — bold, centred; degrade if either absent.
  const idRuns: Run[] = [];
  if (record.cullum_number) {
    idRuns.push(new TextRun({ text: `No. ${record.cullum_number} `, bold: true }));
    if (record.class_year != null) idRuns.push(new TextRun({ text: "\t", bold: true }));
  }
  if (record.class_year != null) {
    idRuns.push(new TextRun({ text: `Class of ${record.class_year}`, bold: true }));
  }
  if (idRuns.length) {
    children.push(
      new Paragraph({ alignment: AlignmentType.CENTER, children: idRuns }),
    );
  }

  // 5. "Died …, at …, aged … years." — bold, centred.
  const death = docxDeathLine(record);
  if (death) {
    children.push(
      new Paragraph({
        alignment: AlignmentType.CENTER,
        children: [new TextRun({ text: death, bold: true })],
      }),
    );
  }

  // 5b. "Interred at …." — bold, centred, when interment is known.
  if (record.interment_location) {
    const loc = tightenAbbrevs(record.interment_location);
    children.push(
      new Paragraph({
        alignment: AlignmentType.CENTER,
        children: [
          new TextRun({ text: `Interred at ${loc}${loc.endsWith(".") ? "" : "."}`, bold: true }),
        ],
      }),
    );
  }

  // 6+. Obituary body — justified; quoted passages indented as block quotes.
  for (const bp of quoteBlocks(obitParagraphs(record.obit_text))) {
    children.push(
      new Paragraph({
        alignment: AlignmentType.BOTH,
        indent: bp.quote ? { left: 720, right: 720 } : undefined,
        children: [new TextRun({ text: bp.text })],
      }),
    );
  }

  // last. Author (initials / signature) — right-aligned.
  if (record.author) {
    children.push(
      new Paragraph({
        alignment: AlignmentType.RIGHT,
        children: [new TextRun({ text: record.author })],
      }),
    );
  }

  const doc = new Document({
    styles: {
      default: {
        document: {
          run: { font: "Aptos", size: 24 }, // 24 half-points = 12pt
          paragraph: { spacing: { after: 160, line: 278, lineRule: LineRuleType.AUTO } },
        },
      },
    },
    sections: [
      {
        properties: {
          page: {
            size: { width: 12240, height: 15840 }, // US Letter, twips
            margin: { top: 1296, right: 1296, bottom: 1296, left: 1296 }, // ~0.9"
          },
        },
        children,
      },
    ],
  });

  downloadBlob(memorialFilename(record), await Packer.toBlob(doc));
}
