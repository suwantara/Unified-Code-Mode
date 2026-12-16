# Code Mode untuk agent lokal

**Catatan implementasi • 16 Desember 2026 • Linux • cmcp 0.1.0**

Gunakan **cmcp** saat beberapa hasil web atau jurnal perlu digabung, disaring, atau dihitung. Untuk membaca satu file, mengedit kode, mengakses layanan terautentikasi, dan mengelola deployment, gunakan tool native yang sesuai.

Gateway menyediakan **77 tool** melalui `search` dan `execute`. Setelah Orca dimulai ulang, Codex berhasil menghitung 71 tool Paper Search dan 6 tool Fetch lewat `search`, lalu membaca status cache Paper Search lewat `execute`. OpenCode juga melaporkan `cmcp connected`.

**Pembaruan terbaru.** [Unified Code Mode Gateway](07-unified-gateway.md) kini melayani TypeScript dan Python akademik. Bab 01–06 mencatat kondisi awal dan eksperimen sebelum rilis ini.

## Peta dokumentasi

| Tujuan | Buka |
|---|---|
| Memahami alur data, batas akses, dan pilihan teknologi | [01 · Arsitektur dan keputusan](01-arsitektur.md) |
| Menelusuri instalasi dan konfigurasi masing-masing agent | [02 · Instalasi dan integrasi](02-integrasi.md) |
| Menggunakan skill, memeriksa koneksi, atau membatalkan integrasi | [03 · Panduan operasional](03-operasional.md) |
| Memeriksa metode, hasil, dan keterbatasan pengujian | [04 · Benchmark](04-benchmark.md) dan [data asli](hasil-benchmark.txt) |
| Membandingkan tujuh proyek dan rencana pengembangan | [05 · Evaluasi dan rencana](05-evaluasi.md) |
| Memilih runtime untuk tugas Python | [06 · cmcp, Podman dan Pyodide](06-runtime-python.md) |
| Menjalankan gateway terbaru, sesi Python, ekspor dan rollback | [07 · Unified Code Mode](07-unified-gateway.md) |

## Mulai dari satu permintaan

> Gunakan skill code-mode. Temukan tool pencarian jurnal, cari penelitian tentang klasifikasi teks bahasa Indonesia, lalu tampilkan lima artikel unik. Sertakan judul, tahun, DOI atau URL, dan sebutkan jika hasilnya parsial.

Untuk memeriksa gateway tanpa melakukan pencarian eksternal, jalankan perintah berikut di terminal.

```sh
~/.local/bin/cmcp-call search <<'TS'
return [...new Set(tools.map(t => t.server))].sort()
TS
```

Hasil yang diharapkan adalah `["fetch", "paper"]`. Jika gagal, buka [panduan operasional](03-operasional.md).

## Cara membaca angka

Katalog **93 tool** berasal dari uji terpisah yang menyertakan 16 tool Filesystem. Profil harian menggunakan **77 tool** dan mempertahankan akses file melalui client. Angka penghematan 97,56% berlaku untuk ukuran katalog lengkap pada uji tersebut. Biaya percakapan aktual belum diukur.

Diagram ditulis dalam blok Mermaid agar bisa diedit bersama teks. Gunakan pratinjau Markdown yang mendukung Mermaid. Semua jalur dengan `~` merujuk ke direktori home pengguna lokal. Folder ini berisi dokumentasi dan data uji, tanpa kunci API atau salinan konfigurasi pribadi.
