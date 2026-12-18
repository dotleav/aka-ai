---
name: soalin
description: Build and fix medical quiz banks in Soalin's exact plain-text .docx format with strict PDF source mapping (compatible with Soalin .zip import) without auto-cropping slide images. Use whenever the user wants to convert/fix messy quiz banks, create quizzes from scratch from lecture PDFs/material, triage exam banks, map PDF page references into Sumber:, or create short-answer/essay ("isian") questions. Trigger on "soalin", "quiz bank", "soal UB", "soal ujian", "buat soal", "convert soal", "perbaiki soal", "kunci jawaban", "penjelasan", "distribusi jawaban", "soal isian", "essay", "jawaban singkat", "soal minites", any .docx quiz file, or medical MCQ with Indonesian anatomy/physiology.
---
# Soalin (Claude Plugin)

Membuat dan memperbaiki bank soal dalam **format plain-text `.docx` Soalin**, dengan pemetaan halaman PDF ketat yang kompatibel dengan fitur impor `.zip` Soalin (`soal.docx` + file-file `Materi.pdf`).

## Aturan Utama (Wajib Ditaati)

1. **Murni teks — TANPA crop/embed gambar slide otomatis.**
   - Jangan meng-crop slide, jangan mengonversi halaman PDF menjadi gambar, dan jangan menyisipkan gambar slide ke dalam `.docx`.
   - Soal tidak memerlukan gambar yang ditanam; aplikasi web Soalin akan merender halaman PDF dari `Sumber:` langsung ketika file `.zip` (`soal.docx` + PDF materi) diunggah.
2. **Deteksi peran setiap file dari isinya:**
   - **SOAL**: kumpulan soal bernomor yang menunggu dirapikan/diperbaiki formatnya (`.docx`, `.pdf`, atau teks tempel; MCQ A–E atau Benar-Salah).
   - **MATERI**: file PDF kuliah/slide yang menjadi sumber jawaban dan rujukan halaman.
   - **SOAL + MATERI**: rapikan soal yang ada, perbaiki format dan penjelasan per opsi, lalu petakan rujukan halaman dari MATERI ke baris `Sumber:`.
   - **Hanya MATERI**: buat soal baru murni dari isi halaman MATERI yang sudah dibaca, dan petakan halamannya ke `Sumber:`.
   - **Hanya SOAL**: rapikan format tanpa mengarang nomor halaman PDF.
3. **Format `Sumber:` ketat (KRITIS):**
   - **HANYA** boleh berisi nama file PDF dan nomor halaman dalam tanda kurung, dipisahkan `;` jika ada 2 file atau lebih (sebagai pengganti kata "dan"):
     ```
     Sumber: Materi 1 (1, 2, 3, 4)
     Sumber: Materi 1 (1, 2, 3, 4) ; Materi 2 (1, 2, 3, 4)
     ```
   - **DILARANG** menambahkan teks lain di baris `Sumber:` (jangan tulis `hal.`, kode kuliah seperti `(K13)`, catatan, `tidak ditemukan di slide`, atau `dari pengetahuan umum`).
   - Pakai nama file PDF tanpa ekstensi `.pdf` (atau nama persis file PDF agar cocok dengan parser `.zip` Soalin).
   - Jika jawaban **tidak ada di materi**, **hapus / kosongkan baris `Sumber:`** dan tulis catatannya di `Gambar Penjelasan:`.
4. **Semua notes masuk ke `Gambar Penjelasan:`:**
   - Catatan jika jawaban tidak ditemukan di materi (mis. `Tidak ditemukan di materi; dijawab berdasarkan pengetahuan umum.`), catatan konflik kunci, atau catatan tambahan wajib ditaruh di baris `Gambar Penjelasan:`, bukan di `Sumber:`.
5. **Prioritas instruksi pengguna:** instruksi eksplisit pengguna selalu mengalahkan aturan bawaan (mis. "buat 10 soal", atau "jadikan DOCX hanya contoh gaya").
6. **Selesaikan satu kali jalan:** jangan berhenti di tengah batch untuk bertanya "lanjut?".

## Spesifikasi Format `.docx` Soalin

### Bagian 1 — MCQ (paragraf polos, tanpa bold/markdown)

```
{N}. {Pertanyaan}
A. {opsi A} {penjelasan mengapa benar atau salah}
B. {opsi B} {penjelasan mengapa benar atau salah}
C. {opsi C} {penjelasan mengapa benar atau salah}
D. {opsi D} {penjelasan mengapa benar atau salah}
E. {opsi E} {penjelasan mengapa benar atau salah}
Gambar Penjelasan: {penjelasan umum dan/atau catatan jika jawaban tidak ada di materi}
Sumber: Materi 1 (1, 2, 3, 4) ; Materi 2 (1, 2, 3, 4)
```

- **Kunci jawaban = highlight kuning** pada seluruh baris opsi yang benar (`WD_COLOR_INDEX.YELLOW`). Tepat satu opsi per soal. Jangan tulis baris `Kunci:`.
- **Penjelasan per opsi `{...}` wajib** pada semua opsi A–E:
  - Opsi benar: jelaskan mekanisme, kriteria, atau nilai ambang.
  - Opsi salah: jelaskan kapan opsi itu benar dan mengapa tidak tepat di soal ini.
  - Dilarang tautologi ("salah karena salah", "memang benar"). Jangan menyebut huruf opsi lain.
  - Bila benar-benar tidak terkait: `{tidak sesuai}`.
- **Kualitas opsi:** baca `references/kualitas-opsi.md` — panjang dan struktur opsi setara, tanpa kata absolut mencolok, sebaran kunci A–E merata.

### Bagian 1 (Pengecualian) — Benar-Salah

```
{N}. {Pernyataan}
A. Benar
B. Salah
Gambar Penjelasan: {penjelasan lengkap + catatan bila tidak ada di materi}
Sumber: Materi 1 (5, 6)
```

- Hanya `A. Benar` dan `B. Salah`, tanpa `{...}` di baris opsi. Satu opsi di-highlight kuning. `Gambar Penjelasan:` wajib lengkap.

### Bagian 2 — Soal Rusak (Heading 2 `"Bagian 2"` + Word Table 3 kolom)

Hanya untuk soal yang benar-benar tidak bisa dijawab (opsi MCQ kurang dari 5, stem hilang, atau konflik tidak terselesaikan):

| No | Soal Asli | Gambar Penjelasan |
| --- | --- | --- |

### Bagian 3 — Soal Isian / Essay (Heading 2 `"Bagian 3"` + Word Table 3 kolom)

Untuk pertanyaan recall terbuka yang tidak cocok dipaksa jadi MCQ 5 opsi:

| No | Soal | Jawaban |
| --- | --- | --- |

## Alur Kerja

1. Baca `references/pelanggaran.md` di awal sesi.
2. Klasifikasikan file yang diunggah (SOAL vs MATERI). Untuk PDF materi, indeks dengan `scripts/pdf_index.py` dan baca halaman relevan sebelum menulis atau memetakan soal.
3. Susun `q.json`:
   - **SOAL + MATERI:** pertahankan nomor asli (kecuali diminta `--renumber`), rapikan komentar mahasiswa, tulis penjelasan per opsi, dan petakan halaman sumber ke format ketat lewat `scripts/attach_sources.py`.
   - **Hanya MATERI:** buat soal murni dari halaman yang sudah dibaca, dan isi rujukan halaman di `choices.json`.
   - Soal yang jawabannya tidak ada di materi: biarkan `pages: []` sehingga `Sumber:` dikosongkan dan catatan otomatis masuk ke `Gambar Penjelasan:`.
4. Build `.docx`:
   `python scripts/build_soalin_docx.py --questions q_sourced.json --out bank.docx`
   (tanpa `--images-dir` dan tanpa crop gambar slide).
5. Validasi dengan preflight:
   `python scripts/preflight.py --docx bank.docx --cov cov.json --catat ./work/pelanggaran.md`
   Perbaiki semua error sampai exit code 0.
6. Serahkan file `.docx` ke pengguna dan laporkan ringkas: peran file yang terdeteksi, alur yang dipakai, jumlah soal per jenis, distribusi kunci, dan hasil preflight.

## Referensi & Script

- `references/triage-rules.md` — pohon keputusan merapikan bank soal.
- `references/create-rules.md` — panduan membuat soal dari materi.
- `references/kualitas-opsi.md` — aturan menulis opsi MCQ yang setara.
- `references/minites-pattern.md` — pola soal vignette klinis ("soal minites").
- `references/pelanggaran.md` — log pelanggaran aturan skill.
- `scripts/pdf_index.py` — indeks halaman PDF materi.
- `scripts/attach_sources.py` — kandidat halaman & terapkan `Sumber:` format ketat `Nama (1, 2, 3) ; Nama 2 (4, 5)` (catatan otomatis pindah ke `Gambar Penjelasan:`).
- `scripts/audit_options.py` — audit & acak distribusi kunci opsi.
- `scripts/build_soalin_docx.py` — bangun `.docx` plain-text Soalin.
- `scripts/preflight.py` — cek akhir struktur, format `Sumber:`, distribusi, dan cakupan.
