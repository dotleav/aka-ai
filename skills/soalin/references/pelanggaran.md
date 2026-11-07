# Log pelanggaran aturan soalin

Dibaca di awal setiap tugas bank soal. Setiap baris di sini adalah larangan aktif: jangan diulang.

Format baris: `- TANGGAL | berkas | aturan: detail`
Ditambahkan otomatis oleh `scripts/preflight.py --catat FILE`, atau manual bila pengguna mengoreksi.

Catatan: file di folder skill bisa read-only saat dipasang. Pakai file yang bisa ditulis
(mis. /home/claude/pelanggaran.md) untuk `--catat`, lalu salin barisnya ke memori bila tersedia.

