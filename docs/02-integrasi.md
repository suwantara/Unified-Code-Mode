[Indeks](README.md) · [Berikutnya — Operasional](03-operasional.md)

# 02 · Instalasi dan integrasi global

## Riwayat pekerjaan

1. **Context7.** Pemeriksaan awal menemukan batas kuota. Setelah konfigurasi API key diperbaiki, pencarian Laravel berhasil mengembalikan `/laravel/docs`. Context7 tetap memakai integrasi native. Simpan kredensial di pengelola rahasia atau konfigurasi lokal yang terlindungi.
2. **CLI-Anything.** Instalasi pip global terbentur lingkungan Python yang dikelola sistem. `uv tool install cli-anything-hub` memasang `cli-hub` secara terpisah. `cli-hub list` berhasil menampilkan katalog. Meta-skill dipasang dengan `npx -y skills add HKUDS/CLI-Anything --skill cli-hub-meta-skill -g -y` dan ditautkan ke Claude serta Codex. Aplikasi pihak ketiga dan harness individual dipasang sesuai kebutuhan.
3. **Pemilihan gateway.** Setelah [meninjau tujuh proyek](05-evaluasi.md), cmcp dipilih karena mendukung agregasi server stdio, TypeScript dan dua tool. Source pada revisi `2bf2e58` dikompilasi dengan Cargo menggunakan lockfile.
4. **Pengujian terisolasi.** Profil benchmark memakai Filesystem pada folder data sintetis, Fetch dan Paper Search. Hasilnya mendasari keputusan hybrid.
5. **Aktivasi global.** Launcher Bubblewrap, CLI fallback dan skill bersama dipasang. Entri MCP lama dipertahankan. Pada Claude Code, installer lokal `install.cjs` menyelesaikan langkah postinstall yang tertinggal. Versi yang diuji adalah 2.1.341.
6. **Verifikasi.** Konfigurasi client dan tautan skill diperiksa. OpenCode melaporkan koneksi aktif. Codex melalui Orca menjalankan kedua tool setelah restart.

## Reproduksi build cmcp

Perintah berikut mereproduksi tahap kompilasi di direktori baru dengan Git, Rust dan Cargo. Instalasi lokal saat ini sudah selesai. Build ini hanya menghasilkan binary. Launcher, profil dan skill tercatat terpisah di bawah.

```sh
git clone https://github.com/assimelha/cmcp.git
cd cmcp
git checkout --detach 2bf2e58
cargo install --locked --path .
cmcp --version
```

Hasil versi yang diharapkan adalah `cmcp 0.1.0`. Gunakan `cmcp-hybrid` sebagai command pada client agar proses mendapatkan konfigurasi dan mount yang sesuai.

## Berkas yang digunakan

| Lokasi | Fungsi |
|---|---|
| `~/.cargo/bin/cmcp` | Binary Rust |
| `~/.local/bin/cmcp-hybrid` | Launcher stdio dengan `/usr/bin/bwrap` |
| `~/.local/bin/cmcp-call` | Client Python sekali jalan untuk teks |
| `~/.local/share/cmcp/hybrid/config.toml` | Daftar dua server di dalam sandbox |
| `~/.local/share/cmcp/hybrid/node_modules/` | Salinan dependensi Fetch 2.0.1 dari cache npm |
| `~/.config/FlyEnv/env/node/bin/node` | Runtime Node untuk Fetch |
| `~/mcp/paper-search-mcp/` | Source Paper Search dan `.venv` Python 3.14 |
| `~/.local/share/cmcp/hybrid/test.py` | Uji lintas server, membutuhkan jaringan |
| `~/.local/share/cmcp/hybrid/backups/` | Cadangan konfigurasi privat sebelum integrasi |
| `~/.local/share/cmcp/benchmark/` | Skrip, konfigurasi, fixture dan hasil uji |
| `~/.agents/skills/code-mode/SKILL.md` | Panduan bersama untuk agent |
| `~/.agents/skills/code-mode/agents/openai.yaml` | Metadata tampilan skill |

### Profil di dalam Bubblewrap

```toml
[servers.fetch]
transport = "stdio"
command = "/app/node"
args = ["/app/node_modules/mcp-fetch-server/dist/index.js"]

[servers.paper]
transport = "stdio"
command = "/paper/.venv/bin/python"
args = ["-m", "paper_search_mcp.server"]
```

Jalur `/app` dan `/paper` dibuat oleh launcher. Menjalankan TOML itu langsung dari host dapat menyebabkan kesalahan berkas tidak ditemukan. Saat pindah mesin, periksa lokasi Node, venv, Python sistem, direktori sertifikat dan struktur `/usr/lib`.

## Konfigurasi client

Nama server adalah `cmcp`. Semua client memakai perintah absolut `~/.local/bin/cmcp-hybrid` tanpa argumen. Sesuaikan home saat memindahkan instalasi.

| Client | Lokasi | Verifikasi terakhir |
|---|---|---|
| Codex standar | `~/.codex/config.toml` | `codex mcp get cmcp` membaca konfigurasi |
| Codex di Orca | `$CODEX_HOME/config.toml` pada akun aktif | `search` dan `execute` berhasil dari sesi baru |
| OpenCode | `~/.config/opencode/opencode.json` → `mcp.servers.cmcp` | Connected, `codemode=false` agar tidak dibungkus lagi |
| Claude Code | `~/.claude.json` → `mcpServers.cmcp` | Scope user, uji koneksi ditunda client pada folder yang belum dipercaya |
| Antigravity CLI | `~/.gemini/config/mcp_config.json` | `agy mcp list` menampilkan enabled |
| VS Code | `~/.config/Code/User/mcp.json` → `servers.cmcp` | JSON diperiksa |
| GitHub Copilot CLI | `~/.copilot/mcp-config.json` | JSON diperiksa, tool `search` dan `execute` terdaftar |

Contoh entri Codex yang terpasang mengikuti format berikut.

```toml
[mcp_servers.cmcp]
command = "~/.local/bin/cmcp-hybrid"
startup_timeout_sec = 30
tool_timeout_sec = 90
```

### Distribusi skill

```mermaid
flowchart TD
    S["~/.agents/skills/code-mode"] --> C["~/.codex/skills"]
    S --> A["~/.claude/skills"]
    S --> O["~/.config/opencode/skills"]
    S --> G["~/.gemini/config/skills"]
    S --> P["~/.copilot/skills"]
    C --> R["Profil Codex aktif di Orca"]
```

Setiap direktori tujuan memuat symlink bernama `code-mode`. Perbarui satu sumber utama lalu mulai sesi baru. Pengenalan skill oleh VS Code dan pemilihan otomatis oleh setiap model belum diuji. Profil Orca lain dapat memakai konfigurasi terpisah.
