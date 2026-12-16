[Indeks](README.md) · [Source dan instalasi](../README.md) · [Benchmark sebelum integrasi](06-runtime-python.md)

# 07 · Unified Code Mode Gateway

**Rilis lokal 16 Desember 2026.** Semua client yang memanggil `~/.local/bin/cmcp-hybrid` akan memulai gateway baru saat membuka koneksi berikutnya. Proses yang sudah aktif bisa tetap memakai skema lama. Cek keberadaan parameter `runtime` di tool execute. Jalur native untuk file, Git, Context7, Docker dan deployment tetap tersedia sesuai konfigurasi client.

## Arsitektur

```mermaid
flowchart TD
    A["Agent atau cmcp-call"] --> G["Unified Code Mode · stdio"]
    G --> S["search"]
    G --> E["execute"]
    S --> C["cmcp · QuickJS di Bubblewrap"]
    E -->|TypeScript| C
    E -->|Python| P["Podman akademik"]
    P -->|RPC dengan nama tool terdaftar| G2["Bridge pada host"]
    G2 --> C
    C --> F["Fetch · 6"]
    C --> J["Paper Search · 71"]
    C -->|prepare menghasilkan JSON| P
    P -->|Ekspor eksplisit| O["Folder ekspor privat"]
    G -.-> X["Adapter opsional melalui stdio atau HTTP"]
    X -.-> T["tmustier · mcg · acoyfellow · jx · cloudflare"]
```

### Kontribusi tujuh proyek

| Proyek | Integrasi | Status pengujian |
|---|---|---|
| [cmcp](https://github.com/assimelha/cmcp) | Worker TypeScript, katalog dan eksekusi upstream | Aktif lokal |
| [codemode-lite](https://github.com/redhat-et/codemode-lite) | Entry point Python, validator dan konfigurasi container | Aktif lokal dengan patch |
| [Code Mode MCP](https://github.com/tmustier/code-mode-mcp) | Profil tmustier, exec(code) | Kontrak simulasi, proyek deprecated |
| [Model Context Gateway](https://github.com/spelech/model-context-gateway) | Profil mcg, execute_script(script) | Kontrak simulasi |
| [mcp-code-mode](https://github.com/acoyfellow/mcp-code-mode) | Profil acoyfellow, execute(code) pada server pembungkus | Kontrak simulasi |
| [codemode-mcp](https://github.com/jx-codes/codemode-mcp) | Profil jx, execute_code(code) | Kontrak simulasi |
| [Cloudflare](https://github.com/cloudflare/agents/tree/main/packages/codemode) | Profil cloudflare, code(code) pada MCP wrapper, fungsi async sesuai deployment | Kontrak simulasi |

Kelima profil tambahan dinonaktifkan secara default. Gateway tidak memasang lima produk tersebut atau menyatukan layanan pihak ketiga secara otomatis. Untuk endpoint yang telah tersedia, gunakan [contoh konfigurasi](../providers.example.json) sebagai acuan untuk `~/.config/ucm/providers.json`. Tentukan command absolut atau URL Streamable HTTP, aktifkan profil yang diinginkan, dan gunakan token_env bila perlu. Simpan token di host. Gunakan HTTPS untuk endpoint jarak jauh.

`search(query="@providers")` melaporkan konfigurasi. `search(provider="mcg")` meminta skema dari server yang diaktifkan. `execute(provider="mcg", code="...")` mengirim kode sesuai kontrak server tersebut. Adapter memeriksa nama tool dan field pada tools/list. Opsi tool, field dan defaults dapat disesuaikan. Provider eksternal memakai kebijakan dan lingkungan eksekusinya sendiri. Hanya aktifkan layanan tepercaya. Adapter ini tidak memberi provider eksternal akses otomatis ke katalog Paper Search dan Fetch.

## Contoh parameter MCP

Gunakan `search` untuk mencari signature yang diperlukan. Filter TypeScript asli tetap didukung.

```json
{"code":"return tools.filter(t => t.name === 'fetch_text')"}
```

Gabungkan dua runtime melalui satu `execute`. Hasil JSON dari prepare masuk sebagai variabel data. Gunakan return pada TypeScript dan print pada Python.

```json
{
  "runtime": "python",
  "prepare": "return [{doi:'a',year:2024},{doi:'a',year:2024},{doi:'b',year:2025}]",
  "code": "import pandas as pd\ndf=pd.DataFrame(data).drop_duplicates('doi')\nprint(df.groupby('year').size().to_json())"
}
```

Untuk memanggil MCP dari Python, gunakan nama lengkap server dan tool. Fungsi discovery Python meliputi await _discover(), await _schema(nama) dan await _search(kata).

```python
r = await tools["paper.get_search_cache_status"]()
print(r["content"][0]["text"])
```

## Image akademik

Image lokal `localhost/ucm-academic:1` berukuran sekitar 795 MB. Python 3.14 memakai pandas, NumPy, SciPy, scikit-learn, statsmodels, SymPy, Matplotlib, seaborn, openpyxl, python-docx, python-pptx, pypdf, ReportLab, Pillow, Beautiful Soup dan lxml. Daftar versi berada di [academic.lock](../academic.lock).

Container berjalan dengan UID 65534, jaringan langsung dimatikan, root filesystem baca saja, workspace sementara 128 MB, RAM 2 GiB, 2 CPU dan 128 PID. Container hanya menerima entrypoint baca saja dari host. Permintaan jaringan publik masih dapat dilakukan melalui tool Fetch dan Paper Search pada bridge. Jangan mengirim rahasia atau data riset privat ke layanan publik.

### Sesi dan ekspor

- Default setiap panggilan Python membuka container baru. Pada satu koneksi stdio, gunakan `persist=true` untuk menyimpan variabel. Gunakan `reset=true` untuk menghapus sesi lama. Batas umur container 30 menit. Sesi persisten dibagi oleh panggilan pada koneksi yang sama. CLI membuat koneksi baru setiap kali.
- Timeout default 45 detik, batas 75 detik, teks keluaran maksimum 40.000 karakter. Kode maksimum 256.000 karakter, prepare 32.000 karakter. Python dibatasi 32 permintaan bridge per eksekusi. Permintaan pada satu koneksi diproses bergiliran.
- Untuk menulis hasil ke host, minta `artifacts=true` dan gunakan `save = tools["save_artifact"]; await save(name="hasil.csv", content=teks_base64)`. Hasil disimpan di `~/Documents/Code-Mode-Exports/<id-acak>/`. Maksimum lima berkas dan total 8 MB. Format yang diterima adalah PDF, PNG, XLSX, CSV, DOCX, PPTX, JSON dan TXT. Nama dibatasi huruf ASCII, angka, tanda hubung dan garis bawah sebelum ekstensi. Validasi nama tidak menjamin isi berkas aman.
- Uji [contoh akademik](../examples/academic.py) dengan perintah berikut dari direktori proyek gateway.

```sh
~/.local/bin/cmcp-call execute --runtime python --artifacts < examples/academic.py
```

Contoh memproses 1.000 baris sintetis menjadi 600 DOI unik, memeriksa regresi linear dan mengekspor lima berkas. Uji XLSX mencakup pembacaan ulang tabel. Uji PDF mencakup ekstraksi teks. Uji DOCX dan PPTX memeriksa integritas arsip. Hasil ini menguji fungsi gateway terbaru. Angka latensi pada bab 06 berasal dari runtime terpisah sebelum integrasi.

## Pemulihan

Rilis aktif saat dokumentasi dibuat berada di `~/.local/share/ucm/releases/v1.XWcLyE`. Untuk kembali ke profil TypeScript awal, periksa dahulu perubahan lokal pada skill lalu gunakan `~/.local/share/ucm/backups/v1.k0eNZC/rollback.sh`. Langkah ini memulihkan launcher, CLI, dan skill sebelum Unified Code Mode. Image dan ekspor tetap tersimpan. Untuk kembali satu versi saja, gunakan rollback dari cadangan rilis yang hendak dibatalkan. Muat ulang koneksi client setelah pemulihan.
