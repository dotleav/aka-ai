---
name: soalin
description: "Build medical quiz banks in Soalin's exact plain-text docx format. Use this skill whenever the user wants to: (1) convert raw/messy quiz banks into clean Soalin format, (2) create quizzes from scratch from lecture slides, PDFs, or source material, (3) process last year's exam banks with student comments and fix salvageable questions, (4) generate a broken-question recovery table for image-dependent or ambiguous questions, (5) embed image references or crop markers, (6) fix images/answer options in an existing docx bank: permanent crops, image placement, rebalance answer-option patterns, or (7) create or triage short-answer/essay (\"isian\") recall questions that don't fit MCQ. Trigger on: \"soalin\", \"quiz bank\", \"soal UB\", \"soal ujian\", \"buat soal\", \"convert soal\", \"kunci jawaban\", \"penjelasan\", \"crop gambar\", \"distribusi jawaban\", \"soal isian\", \"essay\", \"jawaban singkat\", \"soal minites\", any .docx quiz file, or medical MCQ with Indonesian anatomy/physiology.\n"
---

## WAJIB: Tanpa prompt → deteksi jenis materi dulu

Berlaku bila pengguna hanya memanggil skill ini (mis. `/aka-ai-plugin:soalin`) dengan file terlampir dan tanpa instruksi teks apa pun. Dalam kasus itu jangan bertanya dulu. Bila tidak ada file dan tidak ada instruksi, barulah tanyakan apa yang ingin dibuat. Deteksi jenis materi, pilih alur di bawah, lalu kerjakan sampai file `.docx` siap.

Bila pengguna menulis instruksi, instruksi itu yang dijalankan. Bagian ini hanya bawaan untuk hal yang tidak diatur instruksi (lihat "Prioritas prompt").

### Langkah 1 — Periksa isi setiap file
Buka setiap file di `/mnt/user-data/uploads` dan tentukan jenisnya dari isinya, bukan dari nama file:
- **MATERI**: slide, PDF, atau dokumen berisi penjelasan konsep (paragraf, definisi, tabel, diagram, poin materi). Tidak ada daftar soal dengan pilihan jawaban.
- **SOAL-MCQ**: soal bernomor dengan opsi A–E (atau A–D). Format boleh berantakan: nomor loncat, opsi menempel dalam satu baris, komentar mahasiswa, tanda `[PERLU VERIFIKASI]`, kunci tidak jelas.
- **SOAL-BS**: pernyataan yang hanya bisa dijawab Benar atau Salah. Sering berupa tangkapan layar Google Form dengan pilihan "Benar" dan "Salah".
- Satu file yang memuat soal dan materi sekaligus dihitung sebagai keduanya.

Untuk PDF, indeks halaman dengan `pdf_index.py`, lalu lihat halaman yang relevan. Untuk tangkapan layar, baca setiap gambar sampai habis, termasuk soal yang terpotong di bagian bawah.

### Langkah 2 — Pilih alur sesuai jenis materi

| Yang diberikan | Alur |
|---|---|
| 1. Hanya MATERI | Buat soal from scratch (MODE B, lihat "Alur 2" di UPDATE, dan baca `references/create-rules.md`). Soal MCQ A–E dengan penjelasan per opsi. Sumber menunjuk halaman materi yang menjelaskan jawaban. Cakup seluruh bagian materi lewat cov.json. |
| 2. Hanya SOAL-MCQ | Rapikan ke format Soalin (MODE A, baca `references/triage-rules.md`). Pertahankan nomor dan isi asli. Tulis penjelasan per opsi yang belum ada. Sumber: referensi yang sudah ada di soal. Bila tidak ada, `Sumber: rekapan lama`. |
| 3. Hanya SOAL-BS | Rapikan ke format benar-salah (lihat "Format soal benar-salah"). Opsi hanya A Benar dan B Salah, jawaban benar di-highlight, penjelasan lengkap di Gambar Penjelasan, tanpa penjelasan per opsi. |
| 4. SOAL + MATERI, atau satu file berisi keduanya | Rapikan soal sesuai jenisnya (MCQ atau benar-salah). Petakan halaman materi ke baris `Sumber:` setiap soal lewat "Alur 1" di UPDATE. |

Satu bank boleh berisi campuran MCQ dan benar-salah. Setiap soal mengikuti formatnya sendiri.

Untuk soal yang tidak punya halaman materi (alur 2 dan 3), isi cov.json dengan `"hal": ""` agar pemeriksaan halaman dilewati. Soal tetap harus tercantum di daftar `"soal"`.

### Prioritas prompt
Instruksi pengguna selalu didahulukan. Contoh:
- Pengguna mengirim DOCX soal dan PDF materi dengan prompt "Buat soal yang mirip dengan soal yang saya berikan, gunakan materi kuliah ini". Maka JANGAN memetakan halaman materi ke soal di DOCX. Buat soal baru dari materi (alur 1), tiru gaya dan tingkat kesulitan soal DOCX, lalu petakan halaman materi ke soal baru itu. Soal DOCX hanya contoh gaya.
- Pengguna mengirim PDF materi dengan prompt "buat 10 soal". Maka buat 10 soal, bukan jumlah bawaan.

### Langkah 3 — Kerjakan dalam satu proses
Kerjakan seluruh bank dalam satu proses sampai file siap. Jangan dibatch dan jangan bertanya "lanjut?" di antara batch. Hasil akhir yang disampaikan ke pengguna: jenis materi yang terdeteksi, alur yang dipakai, jumlah soal per jenis, dan hasil preflight.

### Aturan penjelasan (berlaku untuk semua soal MCQ)
- Semua opsi wajib punya penjelasan individual di `{...}`. Tidak ada opsi yang dibiarkan tanpa penjelasan.
- Opsi yang benar: jelaskan kenapa benar, yaitu mekanisme, kriteria, atau nilai ambang yang berlaku.
- Opsi yang salah: jelaskan kapan atau dalam kondisi apa opsi itu benar, lalu mengapa pada soal ini tidak tepat.
- DILARANG memakai penjelasan tautologi seperti "jawaban ini salah karena memang salah", "karena memang benar", atau "jawaban ini benar". Penjelasan seperti itu tidak menjelaskan apa-apa.
- Hanya jika opsi sama sekali tidak berhubungan dengan pertanyaan, tulis `{tidak sesuai}` saja.
- Penjelasan tidak menyebut huruf opsi lain.
- Soal benar-salah dikecualikan dari aturan ini, lihat "Format soal benar-salah".

## WAJIB: Alur kerja sebelum menyerahkan bank

Berlaku setiap kali membuat, memperbaiki, atau menyerahkan bank soal. Urutan tidak boleh dilompati.

0. **Baca log pelanggaran dulu.** Buka `references/pelanggaran.md`. Setiap aturan yang tercatat di sana adalah larangan aktif untuk sesi ini.
1. **Baca seluruh bagian sumber sebelum menulis soal.** Indeks semua halaman dengan `pdf_index.py index`, lalu render dan lihat setiap halaman yang memuat materi soal. Jangan menulis satu soal pun dari bagian yang belum dibaca.
2. **Petakan cakupan ke `cov.json`.** Tiap bagian sumber (topik atau rentang halaman) jadi satu entri: `{"bagian": [{"id": "stroke-iskemik", "hal": "12-14", "soal": [1, 4, 7]}]}`. Bagian yang belum punya soal harus dibuatkan soal, atau dihapus dari daftar dengan alasan yang disebut ke pengguna.
3. **Cek kebocoran gambar sebelum menanam.** Gambar dari file unggahan: `docx_images.py dump` atau `crop_images.py extract`, lalu `view` tiap gambar dan cek apakah ia membocorkan jawaban (aturan "Gambar & Opsi" nomor 2). Gambar yang bocor di-trim dulu. Baru setelah lolos, builder menanamnya (lihat WAJIB: Soal bergambar bila diminta).
4. **Tulis soal, lalu build docx** (`build_soalin_docx.py`).
5. **Jalankan preflight sebelum serah:**
   `python scripts/preflight.py --docx bank.docx --cov cov.json --catat /home/claude/pelanggaran.md`
   Exit code 1 berarti BELUM boleh diserahkan. Perbaiki setiap masalah yang disebut, lalu jalankan ulang sampai exit code 0.
6. **Serah hanya setelah preflight lolos.** Panggil `present_files` dan laporkan ringkas hasil preflight (jumlah soal, distribusi kunci, cakupan).

**Pengecualian aturan gambar.** Aturan lama "gambar tidak pernah ditanam" tidak berlaku bila pengguna meminta soal bergambar. Aturannya ada di bagian **WAJIB: Soal bergambar bila diminta** di bawah.

**Pelanggaran dicatat, tidak dilupakan.** Setiap kali aturan skill ini dilanggar (preflight gagal pada aturan yang sama, atau pengguna mengoreksi sesuatu), tambahkan satu baris ke `references/pelanggaran.md` atau ke log yang dipakai `--catat`. Bila tool memori tersedia, simpan juga aturan itu ke memori agar bertahan lintas sesi. Pelanggaran yang sudah tercatat tidak boleh diulang.

## WAJIB: Soal bergambar bila diminta

Berlaku bila pengguna meminta soal bergambar (mis. "buat soal gambar", "soal bergambar nomor 2 dan 5", "pakai gambar dari slide ini") atau mengirim slide, PDF, atau foto yang harus dijadikan gambar soal. Gambar TIDAK boleh hanya dicatat di `---CATATAN GAMBAR---` di akhir file. Itu hanya untuk gambar yang memang belum ada filenya.

1. **Gambar tertanam di posisi yang benar.** Setiap soal yang diminta bergambar punya gambar di paragrafnya sendiri, rata tengah, di bawah teks soal dan di atas opsi A. Gambar penjelasan diletakkan setelah `Gambar Penjelasan:` dan sebelum `Sumber:`.
2. **Ambil gambar dari file unggahan.** Cari halaman atau slide dengan `crop_images.py list --source FILE`, lalu ekstrak dengan `crop_images.py extract --source FILE --slide N` (atau `--page N`), tambahkan `--crop L T R B` bila perlu. Simpan ke folder `images/` dengan nama yang dibaca builder, dengan N = nomor soal di bank:
   - `qN_gambar.png` untuk gambar soal pertama, `qN_gambar_2.png` untuk berikutnya
   - `qN_penjelasan.png` untuk gambar penjelasan, `qN_penjelasan_2.png` untuk berikutnya
3. **Cek kebocoran sebelum build.** Terapkan aturan "Gambar & Opsi" nomor 2. Gambar yang membocorkan jawaban di-trim dulu.
4. **Build dengan gambar:** `python scripts/build_soalin_docx.py --questions q.json --out bank.docx --images-dir images`. Builder menanam setiap file yang ada di posisi slotnya. Baris "file gambar belum ada" di output berarti ada gambar yang belum berhasil diambil.
5. **Jangan serahkan placeholder untuk gambar yang diminta.** Bila gambar sebuah soal tidak ada di file sumber, tanyakan ke pengguna apakah ia bisa mengunggah slide atau gambarnya. Jangan diam-diam mengganti soal itu dengan soal tanpa gambar. Soal yang tetap tanpa gambar setelah ditanyakan ditandai sebagai broken dengan catatan dan disebut di balasan.
6. **Daftarkan permintaan di `cov.json`.** Tambahkan `"gambar_wajib": [nomor soal bergambar]`. Preflight memeriksa dua hal: setiap nomor tersebut punya gambar tertanam (aturan I), dan tidak ada placeholder `[GAMBAR` yang tersisa (aturan F).
7. **Placeholder hanya untuk gambar yang pengguna pasang sendiri.** Bila pengguna memang akan memasang gambar sendiri, placeholder boleh tetap ada dengan `--izinkan-placeholder` pada preflight, dan hal itu disebut di balasan.

# Soalin

Builds quiz content in **Soalin's plain-text `.docx` format** — the format the Soalin
web app parses to generate interactive quizzes.


## UPDATE: Sumber otomatis dari PDF materi (wajib dibaca dulu)

Skill ini sekarang bisa membuat `Sumber:` langsung dari PDF materi. Ada dua alur:

### Alur 1 — Ada file soal + PDF materi (MODE A + sumber)
1. Buat `q.json` dari soal: tiap soal punya `no`, `soal`, `opsi` (huruf, teks, penjelasan per opsi), `kunci`, `gambar_penjelasan`, dan `cari` (kata kunci untuk mencari halaman penjelas). Soal tanpa kunci atau yang butuh gambar tanpa kunci: `broken: true`.
2. Kandidat halaman:
   `python scripts/attach_sources.py candidates --pdf MATERI.pdf --questions q.json --out cand.json --top 3 --render pages/`
3. VERIFIKASI VISUAL WAJIB. Buka tiap PNG di `pages/` dengan view, lalu baca soalnya. Halaman harus memuat jawaban yang benar atau dasar penjelasan opsi. Kata kunci yang cocok BUKAN bukti. Halaman yang hanya menyebut istilah (mis. "S3" di kasus klinis, atau judul "Lnn inguinal" tanpa daftar nodi) bukan sumber yang baik. Kalau tidak ada halaman yang menjelaskan, tulis `tidak ditemukan di slide` dan jangan mengarang halaman.
4. Tulis `choices.json` (`{"no": {"pages": [N, ...], "note": "..."}}`), lalu terapkan:
   `python scripts/attach_sources.py apply --questions q.json --choices choices.json --pdf MATERI.pdf --out q_sourced.json`
5. Build docx: `python scripts/build_soalin_docx.py --questions q_sourced.json --out bank.docx`

### Alur 2 — Hanya PDF materi (MODE B + sumber)
1. Indeks halaman: `python scripts/pdf_index.py index --pdf MATERI.pdf --out index.json`. Baca `index.json` untuk melihat topik per halaman, lalu render halaman yang relevan (`pdf_index.py render`) dan lihat secara visual.
2. Buat soal HANYA dari isi halaman yang sudah kamu lihat. Setiap soal wajib punya `sumber` = halaman tempat jawabannya dijelaskan (dicatat lewat `choices.json` + `apply`). Jangan membuat soal dari pengetahuan umum lalu mencari halamannya; kalau materi tidak memuatnya, buang soalnya atau tandai `tidak ditemukan di slide`.
3. Lanjut ke langkah 5 Alur 1.

### Aturan tambahan (berlaku untuk semua alur)
- Nomor soal: pertahankan nomor asli (`no`) bila pengguna minta urutan sama. Gunakan `--renumber` hanya bila diminta.
- Penjelasan per opsi WAJIB (`{...}` di setiap opsi MCQ). Build akan gagal bila kosong. Soal benar-salah dikecualikan, lihat "Format soal benar-salah".
- `Gambar Penjelasan:` dan slot gambar: secara default gambar TIDAK ditanam; slot tetap `[GAMBAR: ...]`. Soal bergambar: `gambar_soal` (slot di bawah teks soal, di atas A). Gambar penjelasan: `gambar_penjelasan_slot` (setelah `Gambar Penjelasan:`, sebelum `Sumber:`). Pengecualian: bila pengguna mengunggah file gambar dan meminta gambar ditanam, lihat bagian WAJIB di atas.
- Bagian 2 hanya untuk soal rusak (`broken: true` atau kunci tidak ada). Jangan memindahkan soal yang sudah valid ke Bagian 2.
- Jangan memakai nama sumber lama seperti "1J All in one". Sumber harus memakai nama file PDF yang diberikan pengguna.
- Pengetahuan di luar PDF tetap boleh dipakai, tapi harus ditandai di penjelasan atau di sumber (`dari pengetahuan umum`).

## First: Detect Input Mode

Bila tidak ada prompt, jalankan "WAJIB: Tanpa prompt" di atas dulu. Tabel ini dipakai setelah jenis materi diketahui.

Read the user's input and classify immediately — do not ask unless truly ambiguous:

| Signal | Mode |
|--------|------|
| Numbered questions with A-E options already present | **MODE A: Triage existing bank** |
| Raw lecture material, PDF outline, topic list, no question structure | **MODE B: Create from scratch** |
| Both ("here's old soal + slides for broken ones") | **MODE A** then **MODE B** for gaps |
| Explicit ask for "soal isian"/"essay"/"jawaban singkat", or a question is genuinely open-ended recall with no honest 5-option MCQ possible | **MODE C: Soal Isian/Essay** — runs alongside A/B, not instead of |
| Trigger **"Soal minites"** | Tambahan gaya, berlaku di MODE A/B: baca `references/minites-pattern.md` dulu |

MODE C questions never live inline with MODE A/B output — they always go into the separate **Bagian 3** table (see below), same document, own section.

**Soal minites**: soal kasus klinis MCQ bergaya vignette. `references/minites-pattern.md` berisi ciri pola + beberapa contoh sampel. Pakai sebagai gambaran gaya saja: JANGAN menyalin soal persis, JANGAN meniru nomor soal bergambar / nomor soal kasus / nomor soal non-kasus dari bank sumber. Isi dan sebaran ditentukan materi pengguna. **Soal bergambar harus dibanyakkan** bila relevan untuk belajar materi (radiologi CT/MRI/foto polos, EKG, histologi/apusan, anatomi, lesi kulit/mata/telinga, funduskopi, dst.): jadikan gambar bagian dari petunjuk klinis, bukan hiasan. Pakai slot `[GAMBAR: ...]` dan sertakan daftar gambar yang dibutuhkan; jangan menghindari soal bergambar hanya karena gambarnya harus dicari pengguna.

---

## Soalin Format Spec (memorize this — do not deviate)

Format terbaru: penjelasan ditulis **per opsi** di dalam `{...}` pada baris opsi itu, lalu
Jawaban benar ditandai dengan **highlight kuning** pada seluruh baris opsinya (tidak ada baris `Kunci:`), dan `Gambar Penjelasan:` berisi penjelasan umum (teks dan/atau gambar).

```
{N}. {Pertanyaan}
[GAMBAR soal, kalau ada — paragraf sendiri, di bawah teks soal]
A. {opsi A} {penjelasan: mengapa opsi ini benar atau salah}
B. {opsi B} {penjelasan: mengapa opsi ini benar atau salah}
C. {opsi C} {penjelasan: mengapa opsi ini benar atau salah}
D. {opsi D} {penjelasan: mengapa opsi ini benar atau salah}
E. {opsi E} {penjelasan: mengapa opsi ini benar atau salah}
Gambar Penjelasan: {penjelasan umum, teks boleh, boleh dikosongkan}
[GAMBAR penjelasan, kalau ada]
Sumber: {nama materi} hal. {nomor halaman/slide} ({ID kuliah bila ada})
```

Setiap baris di atas = satu paragraf Word. Tanpa baris kosong tambahan di antara opsi.
Opsi yang benar: **seluruh baris opsi itu di-highlight kuning** (Word: Highlight → Yellow). Di python-docx: `run.font.highlight_color = WD_COLOR_INDEX.YELLOW` untuk tiap run di paragraf opsi. Jangan tulis baris `Kunci:` (format lama). Istilah "Kunci" di bawah berarti opsi yang di-highlight.

**Rules:**
- **Penjelasan per opsi WAJIB.** Setiap opsi A–E diakhiri `{...}` berisi alasan opsi itu benar atau salah. Isi penjelasan diatur di "Aturan penjelasan" di atas; soal benar-salah dikecualikan. Tulis dalam satu baris (satu paragraf). Jangan menyebut huruf opsi lain di dalam kurung (tulis alasannya langsung, mis. `{Bukan penyebab klasik, hanya efek samping.}`). Penjelasan opsi yang kosong tidak ditampilkan di app, tetapi tetap tulis untuk semua opsi.
- **Jawaban benar WAJIB di-highlight kuning** pada seluruh baris opsinya — tepat satu opsi per soal. Tanpa highlight → broken table.
- **`Gambar Penjelasan:` opsional.** Dipakai untuk pembahasan umum berbentuk teks, gambar, atau keduanya. Kalau tidak ada isinya, baris ini boleh dihilangkan.
- Jangan tulis lagi `Penjelasan: …` satu blok (format lama). Parser masih membacanya hanya untuk file lama.
- `Sumber:` line is REQUIRED (standing rule) — its own paragraph after `Gambar Penjelasan:` (atau setelah opsi E bila `Gambar Penjelasan:` dihilangkan). Format `Sumber: Binder2 hal. 614-616 (K13)`. `Sumber:` points to the slide/page that EXPLAINS THE ANSWER (the pages that justify the Kunci and the per-option penjelasan: definition, criteria, table, dose, mechanism), NOT the page the vignette or image was taken from. Image-origin pages go only in the CATATAN GAMBAR list. Use the binder2-blok2h skill to find and read the explaining pages; for other source files use their own page/slide number. Only omit when the source truly has no page numbers (e.g. pasted text); then write `Sumber: {nama materi}`. Knowledge not in the source is still flagged inside the penjelasan.
- Options always A through E (5 options) untuk MCQ. If fewer → broken table, kecuali soal benar-salah yang memang hanya dua opsi (lihat "Format soal benar-salah").
- MODE A/triage: keep any existing source reference; if the question has none and the page is unknown, write `Sumber: rekapan lama`.
- No bold, no markdown, no extra formatting — pure plain text.
- Numbering is sequential from 1 for the whole file.
- Bila file di `references/` masih menulis `Penjelasan:` sebagai satu blok, anggap itu penjelasan per opsi (tulis di `{...}` tiap opsi) ditambah `Gambar Penjelasan:` untuk ringkasan umum.

### Format soal benar-salah (pengecualian)
Berlaku untuk soal yang hanya punya dua pilihan, Benar dan Salah.

```
{N}. {Pernyataan}
A. Benar
B. Salah
Gambar Penjelasan: {penjelasan lengkap, lihat aturan di bawah}
Sumber: {materi} hal. {N} | rekapan lama | {nama file} (dari pengetahuan umum)
```

- Opsi hanya `A. Benar` dan `B. Salah`. Tidak ada `{...}` di baris opsi, dan penjelasan individual tidak ditulis.
- Jawaban benar di-highlight kuning pada baris opsinya. Tepat satu opsi yang di-highlight.
- `Gambar Penjelasan:` wajib dan harus lengkap. Ia satu-satunya tempat penjelasan, jadi harus memuat: mengapa pernyataan itu benar atau salah, konsep kuncinya, nilai ambang atau kriteria yang menentukan, dan bila relevan mengapa versi sebaliknya tidak tepat. Minimal beberapa kalimat, bukan satu frasa.
- `Sumber:` tetap wajib. Pakai halaman materi bila ada. Bila tidak ada, tulis `rekapan lama`, lalu tambahkan `(dari pengetahuan umum)` bila penjelasannya bukan dari materi.
- Soal benar-salah tidak dianggap rusak hanya karena dua opsi. Ia masuk Bagian 1 bersama MCQ.
- Build: `"tipe": "benar_salah"`, `"kunci": "Benar"` atau `"Salah"` (atau `"A"`/`"B"`), dan `"gambar_penjelasan"` wajib. Opsi dibuat otomatis oleh `build_soalin_docx.py`.

### Image-dependent questions (questions referring to a figure/diagram)

When a question says "huruf A/B/C/D" or "gambar nomor 1/2/3" or options are literally `A. A`, `B. B`:

```
{N}. {Question text}
[GAMBAR: {brief image description — e.g., "Histologi alveolus berlabel A-E"}]
A. A {penjelasan mengapa A benar atau salah}
B. B {penjelasan mengapa B benar atau salah}
C. C {penjelasan mengapa C benar atau salah}
D. D {penjelasan mengapa D benar atau salah}
E. E {penjelasan mengapa E benar atau salah}
(opsi yang benar di-highlight kuning, bila jawabannya sudah diketahui)
Gambar Penjelasan: {penjelasan umum} [Lihat gambar: {filename or slide ref}]
Sumber: {materi} hal. {N}
```

`[GAMBAR: q{N}_gambar.png — {brief description}]` is the image slot contract. Script handles extraction.

---

## MODE A: Triage Existing Quiz Bank

See `references/triage-rules.md` for full decision tree. Short version:

### Pass → Keep (fix minimally)
- Has numbered question, 5 A-E options each with a `{penjelasan}`, and one option highlighted yellow as the answer (missing per-option penjelasan can be written)
- Student comments like "Kaga tau 😁", "harusnya X", "buku SL" → strip silently
- Minor typos/inconsistency in Kunci → fix if medically obvious, flag in Penjelasan if uncertain

### Salvage → Fix and Keep
- Missing per-option `{penjelasan}` only → write them from medical knowledge, mark the Gambar Penjelasan `[Penjelasan dibuatkan]`
- Wrong Kunci suspected by student note → verify medically, correct if confident
- Image-dependent but Kunci is known → keep, add `[GAMBAR: ...]` slot + tell user which image

### Broken → Broken Table
Before filing here, check MODE C below — if the answer is known but no honest 5-option MCQ
exists, it's isian, not broken.
Broken conditions (ANY one):
- `[PERLU VERIFIKASI KUNCI JAWABAN MANUAL]` flag present AND image unavailable
- Options are incomplete (MCQ kurang dari 5 atau terpotong; soal benar-salah dengan dua opsi bukan broken)
- Question depends entirely on an image AND no Kunci exists
- Calculation soal with no valid matching answer option

**Broken Table format** (append after all valid questions) — exactly 3 columns, matching
what Soalin's converter actually parses (`No` | `Soal Asli` | `Gambar Penjelasan`; a 4th
"Masalah" column is not read by the app — fold the reason into the `Soal Asli` text in
brackets if it's worth keeping):

```
| No | Soal Asli (dari rekapan) | Gambar Penjelasan |
|----|--------------------------|--------------------|
| 6  | Impuls jantung paling cepat [kunci konflik A vs D] | [kosong — isi screenshot slide dosen] |
| 13 | Sel pertukaran udara (histologi) [butuh gambar, tidak tersedia] | [kosong — isi screenshot slide dosen] |
```

The right column stays empty for the user to paste a screenshot into. This must be built as
a **real Word table** preceded by a **real Word Heading** paragraph ("Bagian 2" or "Soal yang
Gagal Diperbaiki") — see Output below; a pipe-style table typed as plain paragraph text is
just text to the parser and will not render as a card in the app.

---

## MODE B: Create From Scratch

Read `references/create-rules.md` for full guidance. Quick path:

1. **From lecture slides/PDFs**: Extract key facts → generate MCQs covering each concept.
   For concepts best shown visually (anatomy diagrams, histology): make image-slot question.
2. **From topic list**: Generate questions covering all topics, ~2-4 per major concept.
3. **Difficulty**: Mix recall (easy), application (medium), clinical scenario (hard).
4. **Indonesian**: All questions and answers in Bahasa Indonesia (anatomical terms bilingual ok).
5. **Options**: write per `references/kualitas-opsi.md` (equal length/form, no tells), spread key letters evenly across A–E.

### Image slot in scratch questions

When the question genuinely needs a figure, write:

```
{N}. Perhatikan gambar berikut. Struktur manakah yang ditunjukkan oleh huruf C?

[GAMBAR: {describe what image is needed — e.g., "Potongan koronal jantung berlabel A-E"}]

A. ...
...
A. ... {penjelasan}
...
E. ... {penjelasan}
(opsi C di-highlight kuning)
Gambar Penjelasan: ... [Lihat gambar yang disertakan]
```

Then tell the user: **"Butuh gambar: {precise description}. Screenshot dari slide {topic} atau crop dari atlas."**

---

## MODE C: Soal Isian / Essay (Bagian 3)

Soalin's app has a third question type besides MCQ (Bagian 1) and broken/tap-to-reveal
(Bagian 2): **soal isian** — free-text recall questions with no options, graded by the
student themselves against a revealed answer key. Use this instead of Bagian 1 when:

- The user explicitly asks for "soal isian", "essay", "jawaban singkat", or flashcard-style
  recall practice.
- During MODE A triage, a question is inherently open-ended (e.g. "Sebutkan 3 gejala klasik
  gagal ginjal pra renal") and forcing 5 MCQ options would mean inventing fake distractors
  just to fill slots — route it to Bagian 3 instead of the broken table. This is a real
  recovery path, not a dead end: prefer it over broken-table whenever the question has a
  clear answer, just not a clean set of wrong options.
- During MODE B creation, a concept is better tested as recall than recognition (definitions,
  "sebutkan", "jelaskan singkat", lists to name) — don't stretch it into an artificial MCQ.

**Soal isian is NOT the same shape as Bagian 1.** It is a literal 3-column Word table, same
mechanism as the Bagian 2 broken table, and it is parsed only when the docx actually contains
a Word **Heading** paragraph reading "Bagian 3" or "Soal Isian" immediately before the table —
see the docx table + heading requirements under Output below. A plain text line that merely
looks like a heading does not work.

**Table columns (exactly 3, in this order):** `No` | `Soal` | `Jawaban`
- `No`: original/sequential question number (used to build the id `QI{No}`)
- `Soal`: the question text (free text, images allowed in this cell)
- `Jawaban`: the answer key as free text — not a single letter, can be a short list of
  points ("Oliguria, azotemia, hipotensi"). Not graded automatically; write it complete
  enough to self-check against.

Rules:
- No highlight, `{penjelasan}`, or `Gambar Penjelasan:` — isian questions don't have those fields.
- Numbering in the `No` column continues the same running sequence as Bagian 1/2, it does
  not restart at 1.
- Isian questions never enter Mode Tentamen (timed exam mode) or answer-distribution
  rebalancing — both are MCQ-only mechanics, skip them entirely for this section.
- See `references/create-rules.md` Type 6 for a generation template, and
  `references/triage-rules.md` ISIAN bucket for the triage decision.

**Case-based isian ("soal per kasus"/"soal berdasarkan kasus"):** see `references/create-rules.md`
Type 6b — standing preference, apply by default. Short version: jawaban singkat always (unless
user drops it for that one chat); case vignette and question are separate paragraphs in the Soal
cell, never concatenated into one run-on string; repeat the full case in every row tied to it;
ask questions that solve the case (DD, diagnosis, etiologi, tata laksana, komplikasi) rather than
recall figures already stated in the vignette; skip "mengapa" framing; embed the case's own
linked image (e.g. a cell-smear tied to that specific case) in the Soal cell when the source has
one, matched by its position in the source document.

---

## Gambar & Opsi: aturan wajib untuk bank docx

### 1. Crop harus permanen
Crop bawaan Google Docs hanya menyimpan "jendela" (srcRect) di atas gambar utuh. Saat gambar di-copy-paste, jendela bisa hilang dan gambar utuh muncul lagi. Solusi: crop dibakar ke piksel.

1. `python scripts/docx_images.py bake --docx in.docx --output out.docx` — semua crop di docx dibakar; gambar asli utuh dibuang dari file.
2. Bila pengguna juga memberi **PDF** dan gambar di docx sudah kehilangan crop tetapi di PDF masih ter-crop: `docx_images.py sync-pdf --docx in.docx --pdf in.pdf --output out.docx`. PDF adalah acuan tampilan; gambar dicocokkan menurut urutan (jumlah gambar harus sama; bila beda, laporkan, jangan menebak).
3. Aturan: **bila di PDF gambar sudah ter-crop, hasil akhir harus ter-crop persis seperti itu.** Jangan crop ulang dengan selera sendiri.

### 2. Crop manual hanya bila gambar membocorkan kunci
Setelah langkah 1, `docx_images.py dump --docx out.docx --outdir imgs`, lalu `view` tiap gambar berdampingan dengan soal, opsi yang di-highlight, dan Penjelasan. Crop manual HANYA bila gambar membocorkan jawaban, misalnya: keterangan/label/legenda yang menyebut diagnosis atau struktur yang ditanyakan, judul gambar berisi jawaban, panah berlabel jawaban di luar yang ditanyakan. Bukan bocor: label huruf A–E yang memang dipakai opsi.
Bocor → `docx_images.py trim --image imgs/img_NN.png --crop L T R B --output x.png` (fraksi 0–1), lalu `docx_images.py replace --docx out.docx --index NN --image x.png --output out.docx`. Sebutkan ke pengguna soal mana yang di-crop manual dan bagian apa yang dibuang. Tidak bocor → jangan sentuh.

### 3. Penempatan gambar
Gambar SELALU: paragraf sendiri, **rata tengah**, **di bawah teks soal, di atas opsi A**. Tidak boleh di bawah/antara opsi, tidak di atas soal, tidak inline dalam paragraf soal.
- Cek: `docx_images.py check --docx out.docx`
- Perbaiki otomatis: `docx_images.py check --docx out.docx --fix --output out.docx`
- Gambar setelah `Kunci:`/`Penjelasan:` dan gambar floating/di dalam tabel hanya dilaporkan (ambigu); periksa manual.
Slot `[GAMBAR: ...]` pada teks Soalin sudah berada di posisi benar (di bawah soal, di atas A). `crop_images.py embed` menaruhnya di tengah.

### 4. Distribusi & pola opsi
Cek: `python scripts/audit_options.py audit --input bank.docx` (atau .txt). Laporan: distribusi huruf kunci, streak, kunci selalu terpanjang, hanya kunci yang berkurung "( )" atau berklausa koma, kata absolut di distraktor.
Perbaiki dalam dua tahap:
1. **Tulis ulang opsi bermasalah** (Claude, bukan script) mengikuti `references/kualitas-opsi.md`: samakan panjang dan struktur, hilangkan penjelas hanya di kunci, beri distraktor tingkat detail yang sama.
2. **Acak posisi kunci**: `audit_options.py shuffle --input bank.docx --output out.docx`. Script hanya mengubah teks opsi dan posisi highlight (atau huruf `Kunci:` pada bank lama); gambar dan layout aman. Soal opsi-label gambar, opsi numerik berurutan, "semua/tidak ada jawaban benar", dan Penjelasan yang menyebut huruf dilewati otomatis; bila Penjelasan menyebut huruf, ubah manual.
Jalankan `audit` lagi setelah selesai dan laporkan angka sebelum/sesudah dalam 2–3 baris.

### Urutan kerja bank docx yang sudah ada
`bake` (atau `sync-pdf`) → `dump` + cek bocor → `check --fix` → `audit` → tulis ulang opsi → `shuffle` → `audit` ulang → serahkan file.
Semua perintah `--output` menulis file baru; jangan menimpa file asli pengguna.

### Ekstraksi gambar dari sumber (slide/PDF)
`python scripts/crop_images.py --help`. Nama gambar `q{N}_gambar.png`. Perintah: `list`, `extract`, `embed` (embed menaruh gambar di tengah, satu paragraf sendiri).

---

## Token-Saving Rules (apply always)

- Do NOT restate the source material back verbatim before converting — just output the Soalin format.
- Do NOT explain what you're doing for each question — just output them.
- Kerjakan seluruh bank dalam satu proses. Jangan dibatch dan jangan tanya "lanjut?" (lihat Langkah 3 di atas).
- For broken table: list broken questions AFTER all valid output, not inline.
- Image slots: emit `[GAMBAR: ...]` inline — don't pause to describe each one separately.

---

## Output: SELALU file `.docx`, tidak pernah markdown atau teks polos di chat

Final output ini WAJIB berupa file `.docx` — bukan `.md`, bukan ditempel sebagai teks di chat. Ini berlaku untuk MODE A (triage) maupun MODE B (create from scratch); MODE A biasanya sudah bekerja langsung di atas docx pengguna lewat pipeline gambar, tapi bila hasil MODE A hanya berupa teks tanpa gambar, tetap tulis ke `.docx` sebelum `present_files`, jangan tempel plain text.

- **MODE B / bank baru tanpa docx sumber**: setelah teks Soalin (struktur di bawah) selesai untuk satu batch, tulis ke `.docx` dengan `python scripts/build_soalin_docx.py --questions q.json --out bank.docx` (jawaban benar otomatis di-highlight kuning; tambahkan `--kunci-line` hanya bila butuh format lama). Bagian 1 (soal MCQ): tiap baris pada spec (soal, tiap opsi beserta `{penjelasan}`-nya, `Kunci:`, `Gambar Penjelasan:`) jadi satu `Paragraph` polos (tanpa bold/heading/formatting lain). Bagian 2 (rusak) dan Bagian 3 (isian), bila ada: masing-masing WAJIB satu `Paragraph` ber-`heading: HeadingLevel.HEADING_2` berisi teks persis "Bagian 2" / "Bagian 3" (bukan teks biasa, bukan bold-manual — harus style Heading asli, ini yang dibaca parser lewat tag `<h1-3>` hasil convert), diikuti satu `Table` sungguhan (`Table`/`TableRow`/`TableCell` dari `docx`) dengan kolom sesuai spec di atas (3 kolom masing-masing). Tanpa Heading asli ini, parser Soalin tidak akan pernah mendeteksi Bagian 3, dan kalau Bagian 2 + Bagian 3 sama-sama ada tanpa heading keduanya bisa ketuker (baris isian ke-parse sebagai soal rusak). Kasus pertama: `create_file` skrip docx-js baru. Batch berikutnya: buka docx yang sudah ada dan tambahkan paragraf/table di akhir `word/document.xml` (unzip → edit → zip, lihat skill `docx`) — jangan generate ulang dari nol.
- **MODE A dengan docx sumber**: ikuti pipeline gambar (`bake`/`sync-pdf` → `dump` → `check --fix` → `audit` → `shuffle`) seperti biasa; hasil akhirnya sudah docx. Kalau sumbernya sudah punya tabel rusak/isian tapi tanpa Heading "Bagian 2"/"Bagian 3" di atasnya (umum kalau bank lama ditulis sebelum aturan ini), sisipkan Heading itu langsung ke `word/document.xml` sebelum tabel yang bersangkutan — jangan biarkan tabel tanpa heading kalau lebih dari satu tabel non-MCQ ada di dokumen.
- Struktur isi (urutan di dalam docx, tetap sama seperti sebelumnya, sekarang dengan Bagian 3):

```
{valid MCQ dan soal benar-salah dalam format Soalin, renumbered from 1}                — Bagian 1, plain paragraphs

[Heading: "Bagian 2"]                                                    — only if any broken questions exist
{broken table — real Table, 3 cols: No | Soal Asli | Gambar Penjelasan}

[Heading: "Bagian 3"]                                                    — only if any isian questions exist
{isian table — real Table, 3 cols: No | Soal | Jawaban}

---CATATAN GAMBAR--- (only if any image slots exist, plain paragraphs, after everything else)
{list: q{N} → source-file: {filename} --slide/--page {N} [--crop L T R B if needed]}
```

`present_files` untuk file `.docx` akhir. Balasan chat cukup ringkasan (jumlah soal MCQ, jumlah rusak, jumlah isian) — jangan tempel isi bank ke chat.

---

## Reference Files

- `references/triage-rules.md` — Full decision tree for classifying questions (read when bank has >10 broken questions or complex edge cases)
- `references/create-rules.md` — Full guidance for generating new questions (read when creating >15 questions from scratch or from complex source material)
- `scripts/parse_bank.py` — Python parser: extracts questions from messy text into structured dicts (use for large banks >50 questions)
- `references/kualitas-opsi.md` — Aturan menulis opsi agar kunci tidak mudah ditebak (baca saat menulis ulang opsi atau membuat soal baru)
- `scripts/crop_images.py` — Image pipeline: `list` slides, `extract` crops, `embed` into docx. Run `--help` for full usage — do NOT load this file into context, just run it.
- `scripts/docx_images.py` — Crop permanen (`bake`, `sync-pdf`), audit/perbaikan penempatan (`check`), `dump`, `trim`, `replace`. Run `--help`; do NOT load into context.
- `scripts/audit_options.py` — `audit` distribusi kunci & pola opsi, `shuffle` seimbangkan huruf kunci. Run `--help`; do NOT load into context.
- `scripts/preflight.py` — gerbang wajib sebelum serah: struktur A–E, satu kunci, Sumber, distribusi, kunci terpanjang, placeholder gambar, cakupan `cov.json`, Bagian 2/3. Exit 1 = gagal. Run `--help`; do NOT load into context.
- `references/pelanggaran.md` — log pelanggaran aturan skill. Baca di awal setiap tugas.
