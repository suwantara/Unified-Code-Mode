[Indeks](README.md) · [Kembali ke arsitektur](01-arsitektur.md)

# 05 · Evaluasi proyek dan arah pengembangan

## Asal pendekatan

[Cloudflare Code Mode](https://developers.cloudflare.com/agents/tools/codemode/api-reference/) menginspirasi pemisahan penemuan capability dan eksekusi program. [Anthropic Programmatic Tool Calling](https://platform.claude.com/docs/en/agents-and-tools/tool-use/programmatic-tool-calling) menunjukkan cara memakai Python untuk memanggil tool dan menyaring hasil sebelum data masuk ke konteks model. Implementasi yang dipilih memakai TypeScript di cmcp.

## Tujuh kandidat yang ditinjau

| Proyek | Mekanisme yang ditinjau | Keputusan |
|---|---|---|
| [assimelha/cmcp](https://github.com/assimelha/cmcp/tree/2bf2e58) | Rust, QuickJS, TypeScript, `search` dan `execute` | Dipasang dan diuji sebagai gateway lokal |
| [tmustier/code-mode-mcp](https://github.com/tmustier/code-mode-mcp) | Satu `exec` dan Node VM | Saat peninjauan, repo ditandai deprecated. Pelajari idenya saja |
| [spelech/model-context-gateway](https://github.com/spelech/model-context-gateway) | Gateway .NET, Jint, `execute_script` | Evaluasi kembali bila memerlukan layanan terpusat |
| [redhat-et/codemode-lite](https://github.com/redhat-et/codemode-lite) | `run_python`, Podman atau Pyodide | [Sudah diuji secara lokal](06-runtime-python.md), Podman kandidat opsional |
| [acoyfellow/mcp-code-mode](https://github.com/acoyfellow/mcp-code-mode) | Pustaka pembungkus server Node atau Bun, opsi QuickJS-WASM | Referensi untuk pembatasan tool yang dapat dipanggil lewat kode |
| [jx-codes/codemode-mcp](https://github.com/jx-codes/codemode-mcp) | Eksekusi dengan Deno | Pertimbangkan bila ada kebutuhan yang tidak tercakup QuickJS |
| [Cloudflare Agents](https://github.com/cloudflare/agents/tree/main/packages/codemode) | SDK, connector dan Workers | Referensi rancangan runtime dan eksekusi jarak jauh |

cmcp adalah gateway harian. codemode-lite diuji di lingkungan terpisah. Lima alternatif lain ditinjau melalui dokumentasi dan repositori.

## ADR-002 · Satu antarmuka dengan runtime opsional

**Status usulan.** Pengguna dapat mempertahankan dua tool utama sambil menambahkan adapter di belakangnya. Menjalankan seluruh proyek bersamaan akan menggandakan sebagian fungsi discovery, otorisasi, dan pengelolaan proses. Mulai dengan satu kebutuhan yang dapat diuji, misalnya agregasi tabular menggunakan Python.

```mermaid
flowchart TD
    A["Agent"] --> B["search dan execute"]
    B --> C["Katalog bersama dan pemeriksaan izin"]
    C --> Q["TypeScript · QuickJS"]
    C -.-> P["Python · eksperimen"]
    C -.-> D["Deno atau Workers · opsional"]
    Q --> M["Adapter MCP"]
    P -.-> M
    D -.-> M
    M --> F["Fetch dan Paper Search"]
    C -.-> L["Adapter CLI-Hub atau OpenAPI"]
```

Diagram ini menggambarkan rancangan masa depan. Garis putus-putus menandai perluasan opsional. Pemeriksaan izin per tool dan pemilih runtime bersama masih perlu dibuat. Profil saat ini menjalankan TypeScript saja. Python yang menjalankan Paper Search atau `cmcp-call` berfungsi sebagai komponen pendukung.

## Urutan eksperimen berikutnya

1. **Ukur kondisi awal pada profil harian.** Gunakan tugas riset yang sama untuk client native dan gateway. Catat waktu total, token aktual, keberhasilan, penggunaan RAM, URL sumber dan kualitas deduplikasi.
2. **Tentukan batas eksekusi.** Uji timeout, batas output, kegagalan parsial dan pembatalan. Tetapkan izin di host agar panggilan melalui kode tetap mematuhi pembatasan client.
3. **Lanjutkan uji Python.** [Uji sintetis](06-runtime-python.md) telah selesai. Sebelum integrasi, gunakan dataset publik dan image dengan dependensi analisis yang diperlukan.
4. **Pertimbangkan konektor baru.** Evaluasi [CLI-Anything](https://github.com/HKUDS/CLI-Anything), Context7 atau API terpilih satu per satu. Tinjau lisensi, kebutuhan kredensial, hak akses dan prosedur pemulihan sebelum aktivasi.
5. **Evaluasi manfaat.** Tambahkan runtime atau konektor ke profil global hanya jika hasil dapat direproduksi, presisi sumber tetap terjaga dan ada keuntungan terukur dibanding jalur lama.
