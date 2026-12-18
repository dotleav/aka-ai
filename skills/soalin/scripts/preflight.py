#!/usr/bin/env python3
"""
preflight.py — gerbang wajib sebelum bank soal (.docx) diserahkan.

USAGE
  python preflight.py --docx bank.docx --cov cov.json [--catat LOG.md] [--izinkan-placeholder]

Pemeriksaan (semua harus lolos; satu saja gagal -> exit code 1):
  A. struktur      : tiap soal MCQ = baris "N. ..." lalu opsi A,B,C,D,E berurutan, tiap opsi berakhir {penjelasan}
                     soal benar-salah = opsi tepat "A. Benar" dan "B. Salah" (tanpa penjelasan per opsi)
  B. satu kunci    : tepat satu opsi per soal di-highlight kuning
  C. sumber        : tiap soal MCQ punya baris "Sumber:" yang tidak kosong dan tidak memakai nama lama terlarang
  D. distribusi    : huruf kunci tidak timpang (dinilai bila soal >= MIN_N_DISTRIBUSI)
  E. kunci panjang : kunci tidak terlalu sering menjadi opsi terpanjang (dinilai bila soal >= MIN_N_DISTRIBUSI)
  F. placeholder   : tidak ada paragraf "[GAMBAR ...]" yang tersisa (kecuali --izinkan-placeholder)
  G. cakupan       : setiap bagian di cov.json punya >= 1 soal, nomor soal ada di bank, dan
                     halaman di Sumber soal beririsan dengan rentang "hal" bagian itu
  H. bagian 2/3   : tabel non-MCQ wajib 3 kolom dan didahului Heading "Bagian 2"/"Bagian 3"
  I. gambar wajib : setiap nomor di "gambar_wajib" (cov.json) punya gambar TERTANAM di bawah teks soal
  J. penjelasan   : soal benar-salah wajib punya Gambar Penjelasan lengkap (>= MIN_KATA_GP_BS kata);
                     penjelasan opsi MCQ tidak boleh tautologi ("memang salah", "jawaban ini salah")
                     dan tidak boleh terlalu pendek; "tidak sesuai" saja diizinkan

cov.json (untuk soal tanpa halaman materi, pakai "hal": "" agar pemeriksaan halaman dilewati):
  {"bagian": [{"id": "stroke-iskemik", "hal": "12-14", "soal": [1, 4, 7]}, ...],
   "gambar_wajib": [2, 5]}          # soal yang pengguna minta bergambar

Setiap kegagalan dicetak. Dengan --catat, kegagalan juga ditambahkan sebagai baris ke LOG.md
(dipakai agar pelanggaran aturan tercatat dan dibaca ulang pada sesi berikutnya).
"""
import argparse, datetime, json, re, sys
from collections import Counter
from pathlib import Path

from docx import Document
from docx.enum.text import WD_COLOR_INDEX
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

MIN_N_DISTRIBUSI = 10          # di bawah ini, distribusi & kunci-panjang hanya dilaporkan
MAKS_SHARE_HURUF = 0.40        # satu huruf tidak boleh > 40% kunci
MAKS_SHARE_TERPANJANG = 0.50   # kunci tidak boleh jadi opsi terpanjang > 50% soal
NAMA_LAMA_TERLARANG = ["1J All in one"]
MIN_KATA_PENJ = 6              # penjelasan opsi MCQ minimal sekian kata (kecuali "tidak sesuai")
MIN_KATA_GP_BS = 25            # Gambar Penjelasan soal benar-salah minimal sekian kata

RE_SOAL = re.compile(r"^\s*(\d+)\.\s+\S")
RE_OPSI = re.compile(r"^\s*([A-E])\.\s+(.*)$", re.S)
RE_PENJ = re.compile(r"\{([^{}]*)\}\s*$", re.S)
RE_SUMBER = re.compile(r"^\s*Sumber\s*:\s*(.*)$", re.I)
RE_GAMBAR_SLOT = re.compile(r"^\s*\[GAMBAR\b", re.I)
RE_BAGIAN = re.compile(r"^\s*Bagian\s+([23])\b", re.I)
RE_HAL = re.compile(r"hal\.?\s*([\d\s,\-–]+)", re.I)
RE_GP = re.compile(r"^\s*(?:Gambar\s+)?Penjelasan\s*:\s*(.*)$", re.I | re.S)
RE_TAUTOLOGI = re.compile(
    r"memang\s+(salah|benar|keliru|tidak\s+benar|tidak\s+tepat)"
    r"|jawaban\s+ini\s+(salah|benar|keliru)"
    r"|karena\s+(memang\s+)?(salah|benar|keliru|tidak\s+benar|tidak\s+tepat)\s*[.!]?\s*$",
    re.I)


class Gagal:
    def __init__(self):
        self.items = []
    def tambah(self, aturan, detail):
        self.items.append((aturan, detail))


def urut_blok(doc):
    """Kembalikan daftar ('p', Paragraph) / ('t', Table) sesuai urutan di body."""
    out = []
    for child in doc.element.body.iterchildren():
        if child.tag == qn("w:p"):
            out.append(("p", Paragraph(child, doc)))
        elif child.tag == qn("w:tbl"):
            out.append(("t", Table(child, doc)))
    return out


def ada_gambar(p):
    return bool(p._p.findall('.//' + qn('w:drawing')))


def ada_highlight(p):
    return any(r.font.highlight_color == WD_COLOR_INDEX.YELLOW for r in p.runs)


RE_SUMBER_ITEM = re.compile(r"^[^;()]+\(\s*\d+(?:\s*[-–]\s*\d+)?(?:\s*,\s*\d+(?:\s*[-–]\s*\d+)?)*\s*\)$")

def halaman_dari_sumber(teks):
    """'Materi 1 (1, 2, 3) ; Materi 2 (4-6)' atau format lama 'hal. 614-616' -> set halaman"""
    hal = set()
    raw_groups = re.findall(r"\(([^)]+)\)", teks)
    if not raw_groups:
        m = RE_HAL.search(teks)
        if m:
            raw_groups = [m.group(1)]
    for grp in raw_groups:
        for bagian in re.split(r"[,\s]+", grp.strip()):
            if not bagian:
                continue
            rng = re.split(r"[-–]", bagian)
            try:
                if len(rng) == 2 and rng[0] and rng[1]:
                    a, b = int(rng[0]), int(rng[1])
                    hal.update(range(min(a, b), max(a, b) + 1))
                elif rng[0]:
                    hal.add(int(rng[0]))
            except ValueError:
                pass
    return hal


def parse_mcq(blok, g):
    """Kumpulkan soal MCQ dari paragraf. Mengembalikan list dict."""
    soal, cur, state = [], None, None
    tutup = lambda: soal.append(cur) if cur else None

    for kind, obj in blok:
        if kind != "p":
            continue
        t = obj.text
        if cur is not None and ada_gambar(obj):
            if state == "soal":
                cur["img_soal"] = True
            elif state in ("opsi", "penj"):
                cur["img_pen"] = True
        if not t.strip():
            continue
        mq = RE_SOAL.match(t)
        mo = RE_OPSI.match(t)
        ms = RE_SUMBER.match(t)
        if RE_BAGIAN.match(t):
            tutup(); cur = None; state = "bagian"
            continue
        if state == "bagian":
            continue
        if mq and not mo:
            tutup()
            cur = {"no": int(mq.group(1)), "opsi": [], "hl": [], "sumber": None, "baris": t}
            state = "soal"
            continue
        if mo and cur is not None:
            huruf, isi = mo.group(1), mo.group(2)
            pj = RE_PENJ.search(isi)
            teks = RE_PENJ.sub("", isi).strip()
            cur["opsi"].append({"huruf": huruf, "teks": teks, "penj": pj.group(1).strip() if pj else None})
            if ada_highlight(obj):
                cur["hl"].append(huruf)
            state = "opsi"
            continue
        if ms and cur is not None:
            cur["sumber"] = ms.group(1).strip()
            state = "sumber"
            continue
        mgp = RE_GP.match(t)
        if cur is not None and mgp:
            cur["gp"] = mgp.group(1).strip()
            state = "penj"
            continue
    tutup()
    return soal


def tipe_soal(q):
    """'benar_salah' bila hanya dua opsi A Benar dan B Salah; selain itu 'mcq'."""
    huruf = [o["huruf"] for o in q["opsi"]]
    teks = [o["teks"].strip().lower().rstrip(".") for o in q["opsi"]]
    if huruf == ["A", "B"] and teks == ["benar", "salah"]:
        return "benar_salah"
    return "mcq"


def jumlah_kata(s):
    return len(re.findall(r"\w+", s or ""))


def lint_penjelasan(penj):
    """Masalah pada penjelasan opsi MCQ; None bila lolos."""
    bersih = penj.strip().rstrip(".").strip().lower()
    if bersih == "tidak sesuai":
        return None  # diizinkan hanya bila opsi memang tidak berhubungan sama sekali
    if RE_TAUTOLOGI.search(penj):
        return "penjelasan tautologi (mis. 'memang salah', 'jawaban ini salah'); jelaskan kapan opsi ini benar dan mengapa tidak tepat di soal ini"
    if jumlah_kata(penj) < MIN_KATA_PENJ:
        return f"penjelasan terlalu pendek ({jumlah_kata(penj)} kata, minimal {MIN_KATA_PENJ})"
    return None


def cek_soal(soal, g):
    for q in soal:
        n = q["no"]
        q["tipe"] = tipe_soal(q)
        if q["tipe"] == "benar_salah":
            if len(q["hl"]) != 1:
                g.tambah("B satu kunci", f"soal {n}: {len(q['hl'])} opsi ter-highlight (harus tepat 1)")
            gp = q.get("gp") or ""
            if jumlah_kata(gp) < MIN_KATA_GP_BS:
                g.tambah("J penjelasan", f"soal {n} (benar-salah): Gambar Penjelasan kosong/terlalu singkat ({jumlah_kata(gp)} kata, minimal {MIN_KATA_GP_BS}); ini satu-satunya penjelasan")
        else:
            urutan = [o["huruf"] for o in q["opsi"]]
            if urutan != ["A", "B", "C", "D", "E"]:
                g.tambah("A struktur", f"soal {n}: opsi {''.join(urutan) or '(kosong)'}, harus ABCDE berurutan")
            for o in q["opsi"]:
                if not o["penj"]:
                    g.tambah("A struktur", f"soal {n} opsi {o['huruf']}: penjelasan {{...}} kosong/hilang")
                else:
                    masalah = lint_penjelasan(o["penj"])
                    if masalah:
                        g.tambah("J penjelasan", f"soal {n} opsi {o['huruf']}: {masalah}")
            if len(q["hl"]) != 1:
                g.tambah("B satu kunci", f"soal {n}: {len(q['hl'])} opsi ter-highlight (harus tepat 1)")
        if not q["sumber"]:
            gp = str(q.get("gambar_penjelasan", "") or "").strip()
            if not gp:
                g.tambah("C sumber", f"soal {n}: baris 'Sumber:' kosong dan 'Gambar Penjelasan:' tidak memuat catatan")
        else:
            for nama in NAMA_LAMA_TERLARANG:
                if nama.lower() in q["sumber"].lower():
                    g.tambah("C sumber", f"soal {n}: memakai nama sumber lama '{nama}'")
            items = [x.strip() for x in q["sumber"].split(";")]
            if not all(RE_SUMBER_ITEM.match(x) for x in items):
                g.tambah("C sumber", f"soal {n}: format Sumber harus 'Nama PDF (1, 2, 3) ; Nama 2 (4, 5)' tanpa teks tambahan")


def cek_gambar_wajib(soal, wajib, g):
    ada = {q["no"]: q for q in soal}
    for n in wajib:
        q = ada.get(n)
        if q is None:
            g.tambah("I gambar wajib", f"soal {n} diminta bergambar tetapi tidak ada di bank")
        elif not q.get("img_soal"):
            g.tambah("I gambar wajib", f"soal {n} diminta bergambar tetapi gambar tidak tertanam di bawah teks soal")


def cek_distribusi(soal, g, lapor):
    kunci = [q["hl"][0] for q in soal if len(q["hl"]) == 1]
    if not kunci:
        return
    n = len(kunci)
    hitung = Counter(kunci)
    huruf_pakai = sorted({o["huruf"] for q in soal for o in q["opsi"]})
    maks_share = max(MAKS_SHARE_HURUF, 1 / len(huruf_pakai) + 0.10)
    share_maks = max(hitung.values()) / n
    huruf_nol = [h for h in huruf_pakai if hitung[h] == 0]
    panjang_kunci = 0
    for q in soal:
        if len(q["hl"]) != 1 or len(q["opsi"]) != 5:
            continue
        panjang = {o["huruf"]: len(o["teks"]) for o in q["opsi"]}
        mx = max(panjang.values())
        terpanjang = [h for h, v in panjang.items() if v == mx]
        if terpanjang == q["hl"]:
            panjang_kunci += 1
    share_panjang = panjang_kunci / n

    info = f"distribusi {dict(sorted(hitung.items()))}, kunci terpanjang {panjang_kunci}/{n}"
    lapor.append(info)
    if n < MIN_N_DISTRIBUSI:
        lapor.append(f"D/E dilewati: {n} soal < {MIN_N_DISTRIBUSI}")
        return
    if share_maks > maks_share:
        g.tambah("D distribusi", f"satu huruf {max(hitung, key=hitung.get)} = {share_maks:.0%} kunci (maks {maks_share:.0%})")
    if huruf_nol:
        g.tambah("D distribusi", f"huruf {', '.join(huruf_nol)} tidak pernah jadi kunci")
    if share_panjang > MAKS_SHARE_TERPANJANG:
        g.tambah("E kunci panjang", f"kunci adalah opsi terpanjang di {panjang_kunci}/{n} soal (maks {MAKS_SHARE_TERPANJANG:.0%})")


def cek_placeholder(blok, g, izinkan):
    sisa = []
    for kind, obj in blok:
        if kind == "p" and RE_GAMBAR_SLOT.match(obj.text):
            sisa.append(obj.text.strip()[:70])
    if sisa and not izinkan:
        for s in sisa:
            g.tambah("F placeholder", f"belum ditanam: {s}")
    return sisa


def cek_bagian_tabel(blok, g):
    """Tabel non-MCQ harus didahului Heading Bagian 2/3 dan punya 3 kolom."""
    terakhir_heading = None
    for kind, obj in blok:
        if kind == "p":
            m = RE_BAGIAN.match(obj.text)
            if m and obj.style is not None and obj.style.name.lower().startswith("heading"):
                terakhir_heading = m.group(1)
            elif m:
                terakhir_heading = m.group(1)
                g.tambah("H bagian 2/3", f"'{obj.text.strip()}' bukan Heading asli (style {obj.style.name if obj.style else '?'})")
            elif obj.text.strip():
                terakhir_heading = None
        else:
            if terakhir_heading is None:
                g.tambah("H bagian 2/3", "tabel tanpa Heading 'Bagian 2' / 'Bagian 3' di atasnya")
            else:
                if len(obj.columns) != 3:
                    g.tambah("H bagian 2/3", f"tabel Bagian {terakhir_heading} punya {len(obj.columns)} kolom (harus 3)")
            terakhir_heading = None
    return


def soal_tabel(blok):
    """Ambil nomor dari baris tabel non-MCQ (kolom pertama) untuk cakupan."""
    nomor = set()
    for kind, obj in blok:
        if kind == "t":
            for row in obj.rows[1:]:
                teks = row.cells[0].text.strip()
                if teks.isdigit():
                    nomor.add(int(teks))
    return nomor


def cek_cakupan(cov_path, soal, nomor_tabel, g):
    try:
        cov = json.loads(Path(cov_path).read_text(encoding="utf-8"))
    except Exception as e:
        g.tambah("G cakupan", f"cov.json tidak terbaca: {e}")
        return
    bagian = cov.get("bagian")
    if not isinstance(bagian, list) or not bagian:
        g.tambah("G cakupan", "cov.json harus punya daftar 'bagian' yang tidak kosong")
        return
    ada = {q["no"]: q for q in soal}
    semua_no = set(ada) | nomor_tabel
    id_pakai = set()
    for b in bagian:
        bid = b.get("id", "?")
        if bid in id_pakai:
            g.tambah("G cakupan", f"id bagian ganda: {bid}")
        id_pakai.add(bid)
        nos = b.get("soal") or []
        if not nos:
            g.tambah("G cakupan", f"bagian '{bid}' belum dipetakan ke soal mana pun")
            continue
        for n in nos:
            if n not in semua_no:
                g.tambah("G cakupan", f"bagian '{bid}' merujuk soal {n} yang tidak ada di bank")
        rentang = set()
        for bagian_hal in re.split(r"[,\s]+", str(b.get("hal", "")).strip()):
            if not bagian_hal:
                continue
            r = re.split(r"[-–]", bagian_hal)
            try:
                if len(r) == 2:
                    rentang.update(range(int(r[0]), int(r[1]) + 1))
                else:
                    rentang.add(int(r[0]))
            except ValueError:
                pass
        if rentang:
            for n in nos:
                q = ada.get(n)
                if q and q["sumber"]:
                    if not (halaman_dari_sumber(q["sumber"]) & rentang):
                        g.tambah("G cakupan", f"soal {n} (bagian '{bid}' hal {b.get('hal')}): Sumber '{q['sumber']}' tidak beririsan dengan halaman bagian")


def main():
    ap = argparse.ArgumentParser(description="Gerbang preflight bank soal Soalin (.docx).")
    ap.add_argument("--docx", required=True)
    ap.add_argument("--cov", required=True, help="cov.json pemetaan cakupan sumber -> soal")
    ap.add_argument("--catat", help="file log (.md) untuk menambahkan kegagalan sebagai pelanggaran")
    ap.add_argument("--izinkan-placeholder", action="store_true",
                    help="hanya untuk bank yang gambarnya memang belum ada dan dipasang pengguna sendiri")
    a = ap.parse_args()

    doc = Document(a.docx)
    blok = urut_blok(doc)
    g, lapor = Gagal(), []

    soal = parse_mcq(blok, g)
    if not soal:
        g.tambah("A struktur", "tidak ada soal MCQ yang terbaca (cek format 'N. ...' dan opsi 'A. ...')")
    cek_soal(soal, g)
    cek_distribusi(soal, g, lapor)
    cek_placeholder(blok, g, a.izinkan_placeholder)
    cek_bagian_tabel(blok, g)
    cek_cakupan(a.cov, soal, soal_tabel(blok), g)
    try:
        wajib = json.loads(Path(a.cov).read_text(encoding="utf-8")).get("gambar_wajib", [])
    except Exception:
        wajib = []
    cek_gambar_wajib(soal, wajib, g)

    n_bs = sum(1 for q in soal if q.get("tipe") == "benar_salah")
    print(f"Bank: {len(soal) - n_bs} MCQ, {n_bs} benar-salah, {len(soal_tabel(blok))} baris tabel non-MCQ")
    for x in lapor:
        print("  info:", x)
    if not g.items:
        print("PREFLIGHT LOLOS (A–J)")
        sys.exit(0)

    print(f"PREFLIGHT GAGAL: {len(g.items)} masalah")
    for aturan, detail in g.items:
        print(f"  [{aturan}] {detail}")

    if a.catat:
        stamp = datetime.date.today().isoformat()
        with open(a.catat, "a", encoding="utf-8") as f:
            for aturan, detail in g.items:
                f.write(f"- {stamp} | {Path(a.docx).name} | {aturan}: {detail}\n")
        print(f"  dicatat ke {a.catat}")
    sys.exit(1)


if __name__ == "__main__":
    main()
