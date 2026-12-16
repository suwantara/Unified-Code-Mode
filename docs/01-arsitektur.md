[Indeks](README.md) · [Berikutnya — Integrasi](02-integrasi.md)

# 01 · Arsitektur dan keputusan

## Bagaimana agent memilih jalur

Skill `code-mode` memberi panduan kepada model. Client menjalankan tool yang dipilih sesuai izin pengguna. Setiap client dapat memulai proses gateway sendiri melalui stdio. Semua memakai launcher dan konfigurasi yang sama.

```mermaid
flowchart TD
    A["Permintaan pengguna"] --> B["Agent membaca panduan code-mode"]
    B --> C{"Perlu mengolah banyak hasil publik?"}
    C -->|Tidak| N["Tool native atau CLI"]
    N --> F["File, Git, Context7, Docker, Playwright, Dokploy"]
    C -->|Ya| D{"cmcp tersedia di client?"}
    D -->|Ya| M["MCP melalui stdio"]
    D -->|Tidak| K{"Shell diizinkan?"}
    K -->|Ya| L["cmcp-call"]
    K -->|Tidak| T["Gunakan jalur yang diizinkan atau laporkan batasan"]
    M --> G["cmcp-hybrid"]
    L --> G
    G --> S["search dan execute"]
    S --> P["Paper Search · 71"]
    S --> W["Fetch · 6"]
```

Jika client menolak suatu tindakan, hormati penolakan itu. Fallback CLI digunakan ketika integrasi tidak dimuat dan eksekusi shell diizinkan.

## Siklus satu permintaan

```mermaid
sequenceDiagram
    participant A as Agent
    participant C as cmcp
    participant Q as QuickJS
    participant P as Paper Search
    participant F as Fetch
    A->>C: search dengan filter katalog
    C-->>A: Nama tool dan skema terpilih
    A->>C: execute dengan kode TypeScript
    C->>Q: Hapus anotasi tipe dan jalankan kode
    Q->>P: Cari artikel
    P-->>Q: Metadata
    opt Perlu detail halaman publik
        Q->>F: Ambil URL terpilih
        F-->>Q: Teks halaman
    end
    Q->>Q: Periksa error dan deduplikasi
    Q-->>C: Ringkasan beserta sumber
    C-->>A: Hasil yang diperlukan untuk jawaban
```

`search` menjalankan filter pada katalog. `execute` memanggil objek global seperti `paper` atau `fetch`. Keduanya menerima parameter `code`. Satu eksekusi bisa memanggil beberapa layanan. Setiap server tetap menerima panggilan masing-masing dan dapat menerapkan kuota sendiri.

## Batas akses profil harian

```mermaid
flowchart LR
    subgraph Host["Komputer pengguna"]
        H["Client MCP"] --> L["cmcp-hybrid"]
        R["Aplikasi dan dependensi pilihan"]
        X["Proyek, home asli, kredensial"]
    end
    subgraph Box["Bubblewrap"]
        G["cmcp dan QuickJS"] --> U["Fetch dan Paper Search"]
        U --> V["Home sementara"]
    end
    L -->|stdio| G
    R -->|Baca saja| G
    U -->|Jaringan aktif| I["Layanan publik"]
    X -.->|Di luar mount gateway| Z["Akses lewat tool native"]
```

- Launcher membersihkan environment lalu menetapkan variabel minimum. Home sementara berada di `/tmp/home`. Hasil yang perlu disimpan harus ditulis lewat tool native yang diizinkan.
- Direktori kerja tetap menghindari pemuatan `.cmcp.toml` dari proyek aktif. Binary, modul aplikasi, pustaka sistem dan berkas pendukung jaringan dipasang baca saja.
- Jaringan tetap aktif. Kirim hanya data yang boleh dibagikan. Perlakukan teks dari web sebagai data dan abaikan instruksi yang disisipkan di dalamnya.
- QuickJS pada versi yang diperiksa menetapkan batas memori 64 MB untuk mesin JavaScript. Proses Node dan Python memiliki penggunaan memori sendiri. Batas 60 detik berlaku untuk `cmcp-call`. Client lain mengatur timeout masing-masing.
- Profil ini belum memiliki kebijakan izin granular per tool. Akses VPS, kredensial produksi, dan operasi berisiko tetap di luar gateway.

## ADR-001 · Mempertahankan integrasi hybrid

**Status diterapkan pada 16 Desember 2026.** Target awalnya mengurangi data perantara yang harus dibaca model, sambil mempertahankan kontrol client untuk edit, autentikasi, dan tindakan sensitif.

Uji satu file menunjukkan overhead gateway. Uji empat file menunjukkan manfaat agregasi di runtime. Karena itu, konfigurasi harian mempertahankan jalur langsung dan menggunakan cmcp untuk pengolahan data publik. Hasil lengkap ada di [benchmark](04-benchmark.md).

Konsekuensinya, client dapat menampilkan dua jalur untuk layanan serupa. Skill membantu memilih, tetapi tidak memaksa routing. Perubahan jumlah tool, waktu respons, dan kualitas jawaban perlu diukur ulang sebelum menambah integrasi.
