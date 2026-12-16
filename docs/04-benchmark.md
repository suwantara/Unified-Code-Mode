[Indeks](README.md) · [Berikutnya — Evaluasi](05-evaluasi.md)

# 04 · Benchmark MCP langsung dan cmcp

**Sumber angka:** [hasil mentah](hasil-benchmark.txt) dari `~/.local/share/cmcp/benchmark/results.txt`. Pengujian dilakukan sebelum integrasi global. Angka di bawah mencerminkan satu mesin dan satu rangkaian pengujian.

## Apa yang dibandingkan?

```mermaid
flowchart TD
    D["4 file sintetis · 800 baris · 48 error"] --> A["MCP langsung · 4 panggilan"]
    D --> B["read_multiple_files · 1 panggilan"]
    D --> C["cmcp · 1 execute dan 4 pembacaan internal"]
    A --> E["Teks mentah · 6.524 token"]
    B --> F["Teks mentah · 6.568 token"]
    C --> G["Hitung di QuickJS · 156 token"]
    E --> H["Pemeriksaan hasil oleh skrip"]
    F --> H
    G --> H
```

Skrip Python menjalankan client MCP melalui stdio. Profil uji memuat Filesystem 16 tool, Fetch 6 dan Paper Search 71. Filesystem dibatasi ke folder `fixture`. Setiap file berisi 200 baris dengan 12 kemunculan `ERROR`. Data proyek pengguna tidak dipakai.

## Ukuran katalog

| Metrik | Langsung | cmcp | Penurunan |
|---|---:|---:|---:|
| Definisi tool yang dipaparkan | 93 | 2 | 97,85% |
| Token skema lengkap | 20.089 | 491 | 97,56% |

Satu pencarian skema `read_text_file` menambah 387 token pada contoh ini. Perbandingan katalog menghitung JSON ringkas memakai `tiktoken` dengan encoding `o200k_base`. Client yang memuat skema sesuai kebutuhan mungkin sudah menghindari sebagian besar biaya katalog.

## Latency dan payload

Satu putaran pemanasan diikuti 30 pengukuran per skenario. Urutan direct dan cmcp bergantian. Batch native diukur terpisah. Median adalah nilai tengah. P95 diambil dari nilai ke-29 dari 30 sampel terurut.

| Tugas | Metode | Median (ms) | P95 (ms) | Token payload |
|---|---|---:|---:|---:|
| Baca 1 file | Langsung | 1,302 | 2,758 | 1.631 |
| Baca 1 file | cmcp | 7,192 | 8,886 | 1.874 |
| Hitung error 4 file | Langsung | 3,439 | 5,813 | 6.524 |
| Hitung error 4 file | Batch native | 1,160 | 1,782 | 6.568 |
| Hitung error 4 file | cmcp | 8,983 | 10,138 | 156 |

Untuk satu file, cmcp menambah **5,890 ms** pada median dan **243 token**. Untuk empat file, batch native memiliki median terendah. cmcp mengembalikan hitungan `[12, 12, 12, 12]` sehingga payload turun **97,61%** dibanding empat panggilan langsung, dihitung dengan `(6524 - 156) / 6524 × 100`.

### Batas interpretasi

- Angka payload memasukkan representasi permintaan dan hasil yang dipilih skrip. Jalur langsung mengirim teks mentah. Jalur cmcp melakukan agregasi sebelum mengirim hasil. Keuntungan terutama berasal dari lokasi pengolahan data. Skrip lokal lain juga bisa meringkas data sebelum diberikan ke model.
- Timer empat panggilan langsung mencakup penghitungan error di Python. Timer cmcp mencakup penghitungan di QuickJS dan pembacaan JSON di Python. Pada uji batch native, timer berhenti setelah teks diterima, sebelum pemeriksaan isi.
- Tidak ada inference LLM, waktu startup client, tagihan API, pengukuran RAM atau pengujian throughput simultan. Profil harian menambahkan Bubblewrap dan mengeluarkan Filesystem. Latency profil tersebut belum diukur dengan prosedur yang sama.
- Seluruh pemeriksaan kesetaraan hasil lokal lolos. Paper Search mengembalikan status cache identik sepanjang 194 karakter dan Fetch mengembalikan lisensi identik sepanjang 1.068 karakter dalam uji awal. Keduanya uji kompatibilitas satu kali.

## Reproduksi lokal

```sh
cd ~/.local/share/cmcp/benchmark
uv run --python 3.12 --with tiktoken python -u bench.py
```

Skrip membuat ulang fixture dan `bench.toml` di direktori kerja. Periksa ketersediaan Node, cache npm untuk kedua server, `uv`, Python sistem dan source Paper Search. Uji Fetch membutuhkan jaringan. Simpan keluaran baru dengan nama berbeda untuk mempertahankan baseline. Bandingkan median, P95, payload dan kesamaan hasil sebelum menarik kesimpulan.
