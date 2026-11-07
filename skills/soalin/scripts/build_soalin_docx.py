#!/usr/bin/env python3
"""Build a Soalin-format .docx from a questions JSON.

Usage:
  python build_soalin_docx.py --questions q.json --out bank.docx [--images-dir images/]

Question object (MCQ, default):
  {"no": 1, "soal": "...", "gambar_soal": ["deskripsi"], "opsi": [{"huruf": "A", "teks": "...", "penjelasan": "..."}, ...],
   "kunci": "D", "gambar_penjelasan": "...", "gambar_penjelasan_slot": ["deskripsi"], "sumber": "...", "broken": false,
   "catatan_broken": "..."}

Question object (benar-salah):
  {"no": 2, "tipe": "benar_salah", "soal": "...", "kunci": "Benar", "gambar_penjelasan": "penjelasan lengkap",
   "sumber": "..."}
  Opsi dibuat otomatis: "A. Benar" dan "B. Salah". Tidak ada penjelasan per opsi.
  "kunci" boleh "Benar", "Salah", "A", atau "B". gambar_penjelasan wajib (satu-satunya penjelasan).

Image files (--images-dir), by question number num:
  soal image i       -> q{num}_gambar.png   (i=1), q{num}_gambar_2.png (i=2), ...
  penjelasan image i -> q{num}_penjelasan.png, q{num}_penjelasan_2.png, ...
  If the file exists it is EMBEDDED as a centered picture at the slot position:
    soal image        : directly under the question text, above option A
    penjelasan image  : after "Gambar Penjelasan:", before "Sumber:"
  If the file is missing, a placeholder "[GAMBAR: <file> — <desc>]" is written and listed in
  ---CATATAN GAMBAR---. preflight.py fails on any remaining placeholder.

Rules enforced:
  - Numbering is kept exactly as given in "no" (no renumbering) unless --renumber is passed.
  - MCQ option line: "A. teks {penjelasan}". Missing penjelasan -> error (format requires it).
  - Benar-salah: only "A. Benar" and "B. Salah", no per-option penjelasan, gambar_penjelasan required.
  - The correct option ("kunci") is marked by YELLOW HIGHLIGHT on its whole option line.
    No "Kunci:" line is written by default. Pass --kunci-line to also write the old "Kunci: X" line.
  - Broken questions (broken=true, or missing kunci) go to "Bagian 2" as a real Heading 2 + 3-column table.
  - Output is plain paragraphs (no bold/heading inside the question body).
"""
import argparse, json, sys
from pathlib import Path
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.shared import Inches

KUNCI_BS = {"A": "Benar", "B": "Salah", "BENAR": "Benar", "SALAH": "Salah"}


def nama_file(num, jenis, idx):
    base = f"q{num}_{jenis}"
    return f"{base}.png" if idx == 0 else f"{base}_{idx + 1}.png"


def tampil_gambar(doc, images_dir, fname, desc, slots, missing, label):
    if images_dir and (images_dir / fname).exists():
        doc.add_picture(str(images_dir / fname), width=Inches(5))
        pic = doc.paragraphs[-1]
        pic.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pic.paragraph_format.keep_with_next = True
        return
    doc.add_paragraph(f"[GAMBAR: {fname} — {desc}]")
    slots.append(f"{label}: {desc} (file {fname} belum ada)")
    missing.append(fname)


def build(qs, out, renumber=False, kunci_line=False, images_dir=None):
    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    images_dir = Path(images_dir) if images_dir else None
    broken_rows, slots, missing = [], [], []
    n_out = n_bs = 0
    for q in qs:
        no = q["no"]
        bs = q.get("tipe") == "benar_salah"
        is_broken = q.get("broken") or not q.get("kunci")
        if is_broken:
            text = q["soal"] + " " + " ".join(f"{o['huruf']}. {o['teks']}" for o in q.get("opsi", []))
            if q.get("catatan_broken"):
                text += f" [{q['catatan_broken']}]"
            gcol = "[kosong — isi screenshot slide dosen]" if (q.get("gambar_soal") or q.get("gambar_penjelasan_slot")) else ""
            broken_rows.append((str(no), text, gcol))
            continue
        n_out += 1
        num = n_out if renumber else no
        doc.add_paragraph(f"{num}. {q['soal']}")
        for i, s in enumerate(q.get("gambar_soal", [])):
            tampil_gambar(doc, images_dir, nama_file(num, "gambar", i), s, slots, missing, f"q{num} gambar soal")
        if bs:
            n_bs += 1
            kunci_tampil = KUNCI_BS.get(str(q["kunci"]).strip().upper())
            if kunci_tampil is None:
                sys.exit(f"No {no}: kunci benar-salah harus Benar atau Salah (atau A/B)")
            if not q.get("gambar_penjelasan"):
                sys.exit(f"No {no}: gambar_penjelasan wajib untuk soal benar-salah (satu-satunya penjelasan)")
            for huruf, teks in (("A", "Benar"), ("B", "Salah")):
                p = doc.add_paragraph(f"{huruf}. {teks}")
                if teks == kunci_tampil:
                    for r in p.runs:
                        r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        else:
            kunci_tampil = q["kunci"]
            for o in q["opsi"]:
                pj = o.get("penjelasan")
                if not pj:
                    sys.exit(f"No {no} opsi {o['huruf']}: penjelasan opsi kosong (wajib)")
                p = doc.add_paragraph(f"{o['huruf']}. {o['teks']} {{{pj}}}")
                if o["huruf"] == kunci_tampil and not kunci_line:
                    for r in p.runs:
                        r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        if kunci_line:
            doc.add_paragraph(f"Kunci: {kunci_tampil}")
        if q.get("gambar_penjelasan"):
            doc.add_paragraph(f"Gambar Penjelasan: {q['gambar_penjelasan']}")
        for i, s in enumerate(q.get("gambar_penjelasan_slot", [])):
            tampil_gambar(doc, images_dir, nama_file(num, "penjelasan", i), s, slots, missing, f"q{num} gambar penjelasan")
        if not q.get("sumber"):
            sys.exit(f"No {no}: sumber kosong (wajib)")
        doc.add_paragraph(f"Sumber: {q['sumber']}")
        doc.add_paragraph("")
    if broken_rows:
        doc.add_heading("Bagian 2", level=2)
        t = doc.add_table(rows=1, cols=3); t.style = "Table Grid"
        for c, h in zip(t.rows[0].cells, ["No", "Soal Asli (dari rekapan)", "Gambar Penjelasan"]):
            c.text = h
        for no, text, g in broken_rows:
            r = t.add_row().cells; r[0].text = no; r[1].text = text; r[2].text = g
    if slots:
        doc.add_paragraph("---CATATAN GAMBAR---")
        for s in slots:
            doc.add_paragraph(s)
    doc.save(out)
    print(f"saved {out}: {n_out - n_bs} MCQ, {n_bs} benar-salah, {len(broken_rows)} broken, {len(missing)} gambar belum ada")
    if missing:
        print("  file gambar belum ada:", ", ".join(missing))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--images-dir", help="folder berisi q{N}_gambar.png / q{N}_penjelasan.png untuk ditanam")
    ap.add_argument("--renumber", action="store_true")
    ap.add_argument("--kunci-line", action="store_true", help="tulis baris 'Kunci: X' (format lama) selain highlight")
    a = ap.parse_args()
    build(json.load(open(a.questions, encoding="utf-8")), a.out, a.renumber, a.kunci_line, a.images_dir)
