[Indeks](README.md) · [Benchmark MCP langsung](04-benchmark.md) · [Evaluasi proyek](05-evaluasi.md)

# 06 · Evaluasi runtime Python pada codemode-lite

**16 Desember 2026 · Linux · Keputusan sementara**

Pertahankan **cmcp** untuk pengolahan umum. Gunakan **Podman** sebagai kandidat jika alur kerja memang memerlukan Python atau variabel antarpanggilan. Pyodide layak dipertimbangkan untuk pekerjaan sekali jalan ketika container tidak tersedia dan waktu tunggu sekitar 1,5–1,8 detik per panggilan dapat diterima.

Profil global dan skill agent tetap seperti semula. Pengujian ini hanya memakai server Filesystem yang dibatasi ke data sintetis. Tidak ada akses ke VPS, proyek pengguna, atau layanan jurnal.

## Hasil 270 pengukuran

Tiga skenario × tiga runtime × 30 iterasi setelah pemanasan. Semua hasil yang tercatat cocok dengan ekspektasi. Angka waktu dalam milidetik. Setiap kolom menyajikan median / P95.

| Skenario | cmcp, QuickJS | codemode-lite, Podman* | codemode-lite, Pyodide |
|---|---:|---:|---:|
| Empat log, empat panggilan MCP | 5,88 / 7,03 | 11,71 / 13,67 | 1.782,21 / 1.984,56 |
| Deduplikasi artikel, satu panggilan MCP | 5,45 / 6,67 | 7,85 / 9,50 | 1.641,43 / 1.914,27 |
| Hitung lokal tanpa memanggil Filesystem | 3,13 / 3,59 | 4,64 / 6,64 | 1.553,21 / 1.744,58 |

\* Podman memerlukan patch lokal. Pengukuran dimulai setelah perbaikan. Kesalahan pada tahap persiapan dibahas di bawah.

Pada deduplikasi, median Podman lebih tinggi sekitar **2,41 ms** dari cmcp. Sebaliknya, Pyodide memerlukan sekitar 1,55 detik bahkan untuk perhitungan kecil. Proses Node dan mesin WASM dibuat ulang setiap kali. Angka ini mengukur biaya pemanggilan melalui gateway lengkap, termasuk penyiapan runtime dan komunikasi.

### Startup dan konteks

| Runtime | Siap setelah tools/list (ms) | Hasil log pertama sejak peluncuran (ms) | Token skema | Token log / artikel / hitung |
|---|---:|---:|---:|---:|
| cmcp | 199 | 215 | 491 | 96 / 139 / 50 |
| Podman | 430 | 1.102 | 564 | 258 / 224 / 110 |
| Pyodide | 429 | 2.353 | 588 | 263 / 232 / 114 |

Startup diambil **sekali per runtime** dengan dependensi dan image sudah tersedia. codemode-lite menunda pemuatan server hingga permintaan pertama. Payload menggunakan median token JSON parameter panggilan dan teks respons dengan encoding `o200k_base`. Respons Python menyertakan metadata seperti durasi, backend dan status tool. Biaya discovery lanjutan, inference model dan biaya API tidak diukur.

## Cara kerja

```mermaid
flowchart TD
    A["Client uji MCP melalui stdio"] --> C["cmcp · execute"]
    A --> L["codemode-lite · run_python"]
    C --> Q["QuickJS · TypeScript"]
    L --> P["Podman · Python persisten"]
    L --> W["Pyodide · WASM baru tiap panggilan"]
    Q --> F["Filesystem MCP lokal"]
    P -->|RPC melalui host| F
    W -->|RPC melalui host| F
    F --> D["Log dan metadata artikel sintetis"]
```

| Kemampuan yang dicoba | Podman | Pyodide |
|---|---|---|
| Bentuk program | Top-level await, hasil melalui print | async def main, hasil berupa dict |
| Variabel global terbaca pada panggilan kedua | Ya | Tidak |
| statistics.median untuk 1, 3, 5 | 3 | 3 |
| Import pandas dan NumPy pada instalasi uji | Keduanya gagal | Keduanya gagal |

Ketersediaan paket diperiksa dari dalam masing-masing runtime. Menginstal pandas di venv host saja tidak memasangnya ke container atau WASM. Untuk data sensitif, uji pemisahan sesi sebelum memakai state persisten. [Keluaran pemeriksaan](benchmark-python/probe.txt).

## Metode dan batasan

- Log terdiri dari empat file, masing-masing 200 baris. Hasil yang diharapkan adalah 12 error per file. Metadata berisi 1.000 baris dengan 600 DOI sintetis unik, tepat 100 per tahun selama 2020–2025. Beban komputasi menjumlahkan sisa pembagian 10 untuk bilangan 0 sampai 9.999, dengan hasil 45.000.
- Timer dimulai sebelum RPC tools/call dan berakhir saat respons diterima. Validasi jawaban dan penghitungan token dilakukan di luar timer. P95 memakai urutan ke-29 dari 30. Setelah satu permintaan log awal, setiap skenario dipanaskan sekali.
- cmcp dan Podman diuji bergantian. Pyodide diukur dalam seri terpisah dengan beban yang sama. Sebagian seri Pyodide bertepatan dengan pengujian pendahuluan Podman. Pengukuran bukan uji CPU terisolasi. Tidak ada pengukuran RAM atau konkurensi.
- Profil pengujian memanggil binary cmcp langsung dengan hanya Filesystem. Profil harian memakai Bubblewrap, Fetch dan Paper Search. Benchmark terdahulu memakai katalog dan bentuk payload berbeda. Bandingkan angka antarruntime di halaman ini.
- Versi lokal meliputi cmcp 0.1.0, Python host 3.12.15, Podman 6.2.1, Python container 3.14.11, Node 24.18.0, Pyodide 0.29.3, Filesystem 2.4.3 dan tiktoken 0.14.0. Digest image Python yang diamati adalah `sha256:fdf871d39d588d384e803adde1436664fd3edef1edee65e75385d6336ab6f55b`.

## Masalah yang ditemukan

1. SDK MCP 2.3.0 yang dipilih otomatis gagal pada dekorator `Server.list_tools`. Lingkungan uji memakai `mcp==1.30.0`.
2. Dalam Podman rootless, UID 65534 tidak bisa membaca direktori sementara bermode 0700. Server sempat melaporkan sukses dengan keluaran kosong. [Patch lokal](benchmark-python/podman.patch) memasang hanya berkas entrypoint secara baca saja dan mempertahankan direktori host privat. Skrip memeriksa nilai aktual.
3. Pada uji awal, container bertahan setelah server ditutup. Patch mendaftarkan penutupan backend, menangani EOF dan mempertahankan referensi pembaca stdin. Uji state yang sebelumnya timeout berhasil setelah pembaruan. Penutupan normal diperiksa ulang. Jalur penghentian paksa setelah timeout masih perlu pengujian tambahan.
4. Pyodide sempat mencatat peringatan penutupan event loop setelah mengirim hasil terakhir. Client reproduksi memberi waktu 0,5 detik sebelum menutup sesi Pyodide, di luar timer. Perubahan ini tidak diterapkan ke server global.

## Menjalankan ulang

Gunakan Linux dengan Git, Bash, Node, npm, uv, cmcp dan Podman rootless. Jalankan dari folder dokumentasi. Skrip memerlukan jaringan untuk mengambil source, dependensi dan image bila belum tersedia. Hasil baru ditulis ke direktori sementara terpisah yang dicetak saat selesai.

```sh
cd benchmark-python
bash reproduce.sh 1    # uji cepat
bash reproduce.sh 30   # seri lengkap
```

Skrip mengambil [codemode-lite pada revisi 9a559ba](https://github.com/redhat-et/codemode-lite/tree/9a559ba292495869162caa895f6aa3190c9e02be), menerapkan patch dan memakai [versi dependensi Python](benchmark-python/requirements.lock). Tag image Python dapat berubah. Periksa digest keluaran sebelum membandingkan mesin atau tanggal berbeda.

- [Skrip reproduksi](benchmark-python/reproduce.sh) · [Program pengukuran](benchmark-python/bench.py) · [Pemeriksaan pustaka dan state](benchmark-python/probe.py)
- [Data cmcp dan Podman](benchmark-python/pair.json) · [Data Pyodide](benchmark-python/wasm.json). Setiap pasangan sampel menyimpan waktu dalam ms lalu jumlah token.
