[Indeks](README.md) · [Berikutnya — Benchmark](04-benchmark.md)

# 03 · Panduan operasional

## Memilih alat

| Tugas | Jalur | Alasan |
|---|---|---|
| Baca atau edit file proyek, Git, terminal | Native | Mempertahankan diff, akses folder dan izin client |
| Dokumentasi Laravel atau API | Context7 native | Kredensial tetap pada integrasi asal |
| Gabungkan artikel, filter metadata, bandingkan banyak halaman publik | cmcp | Hanya ringkasan yang perlu dikirim ke model |
| Login browser, penyimpanan permanen, Dokploy, VPS | Native sesuai izin | Membutuhkan sesi, kredensial atau penyimpanan host |
| Otomatisasi aplikasi desktop | CLI-Hub melalui skill `cli-hub-meta-skill` | Adapter CLI-Hub belum terpasang di cmcp |

## Uji tanpa model berbayar

Periksa registrasi dari terminal. Jalankan baris yang sesuai dengan client.

```sh
cmcp --version
codex mcp get cmcp
CODEX_HOME="$HOME/.codex" codex mcp get cmcp
opencode mcp list | grep cmcp
claude mcp get cmcp
agy mcp list | grep cmcp
```

### 1. Hitung katalog

```sh
~/.local/bin/cmcp-call search <<'TS'
return [...new Set(tools.map(t=>t.server))].map(s=>[s,tools.filter(t=>t.server===s).length])
TS
```

Harapkan `paper = 71` dan `fetch = 6` dalam urutan bebas. Jumlah dapat berubah setelah pembaruan dependensi.

### 2. Temukan parameter sebelum memanggil tool

```sh
~/.local/bin/cmcp-call search <<'TS'
return tools.filter(t=>t.server==="paper" && t.name==="get_search_cache_status")
TS
```

Periksa `input_schema` untuk menghindari argumen yang tidak didukung.

### 3. Periksa status cache

```sh
~/.local/bin/cmcp-call execute <<'TS'
const r = await paper.get_search_cache_status({})
if (r.isError || r.error) throw new Error("Status cache gagal dibaca")
return r.content.filter(c => c.type === "text").map(c => c.text)
TS
```

Cache yang dinonaktifkan tetap dapat menghasilkan respons valid. Untuk memanggil MCP langsung, masukkan isi blok TypeScript ke parameter `code` milik `search` atau `execute`. Nama client bisa berupa `mcp__cmcp__search` dan `mcp__cmcp__execute`.

### 4. Uji kedua layanan sekaligus

```sh
cd ~/.local/share/cmcp/hybrid
timeout 30 python3 test.py
```

Skrip membaca status cache dan mengambil lisensi cmcp dari GitHub. Periksa dua nilai `isError` yang seharusnya `false`, panjang respons cache positif, dan awal teks `MIT License`. Ini uji konektivitas. Keberhasilan pencarian setiap penyedia akademik perlu diuji secara terpisah.

## Saat terjadi gangguan

```mermaid
flowchart TD
    A["Tool tidak muncul"] --> B{"Registrasi client ada?"}
    B -->|Tidak| C["Periksa profil dan command absolut"]
    B -->|Ya| D{"cmcp-call search berhasil?"}
    D -->|Ya| E["Muat ulang client dan cek izin workspace"]
    D -->|Tidak| F["Periksa bwrap, Node, Python dan mount"]
    E --> G{"execute berhasil?"}
    G -->|Tidak| H["Periksa input_schema, isError, jaringan dan kuota"]
    G -->|Ya| I["Lanjutkan tugas"]
```

- **Katalog kosong saat startup.** Tunggu inisialisasi lalu ulangi pemeriksaan. Pada pengujian OpenCode, log koneksi dan daftar server menjadi konsisten setelah proses siap.
- **Claude menampilkan folder belum dipercaya.** Periksa workspace dan gunakan mekanisme kepercayaan client sesuai kebutuhan. Jangan mengubah kepercayaan seluruh folder hanya untuk uji ini.
- **Provider butuh API key.** Pilih jalur autentikasi native. Jangan menaruh token di prompt, kode TypeScript atau dokumen ini.
- **Respons terpotong.** Saring lebih awal, batasi jumlah item, dan pertahankan DOI atau URL. Periksa error per sumber sebelum menyimpulkan jumlah total.
- **Timeout.** Pecah tugas menjadi batch kecil. `cmcp-call` memulai proses baru setiap kali, sehingga data sementara tidak dijamin tersedia di panggilan berikutnya.

## Pemeliharaan dan pemulihan

1. Sebelum mengubah konfigurasi, simpan salinan privat versi terkini. Periksa perbedaan dengan cadangan awal agar perubahan pengguna yang lebih baru tetap ada.
2. Untuk menonaktifkan gateway pada satu client, hapus hanya entri `cmcp` dari profil yang sesuai. Codex mendukung `codex mcp remove cmcp` pada profil aktif. Claude mendukung `claude mcp remove cmcp -s user`.
3. Jika perlu, lepas hanya symlink `code-mode` pada client tersebut setelah memeriksanya dengan `readlink`. Sumber di `~/.agents/skills` dipakai bersama dan masih dapat ditemukan oleh client yang mendukung direktori universal.
4. Mulai sesi baru, periksa daftar MCP dan pastikan layanan lama masih tersedia. Simpan launcher selama masih ada client yang menggunakannya.

| Cadangan di `~/.local/share/cmcp/hybrid/backups/` | Asal |
|---|---|
| `0-config.toml` dan `1-config.toml` | Codex standar dan profil Orca aktif saat pemasangan |
| `2-opencode.json` | OpenCode |
| `3-mcp.json` | VS Code |
| `4-.claude.json` | Claude Code |
| `5-mcp_config.json` | Antigravity, semula kosong |
| `claude-stub` | Placeholder lama sebelum perbaikan Claude, bukan binary aktif |

Konfigurasi Copilot CLI dibuat baru. Jangan memulihkan seluruh folder cadangan secara massal. Berkas dapat berisi identitas akun dan rahasia lokal. Jangan memasukkannya ke Git atau arsip dokumentasi.
