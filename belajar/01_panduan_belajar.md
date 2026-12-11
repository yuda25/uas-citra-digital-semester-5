# Panduan Belajar Project: Penghitung Kendaraan

File ini untuk **belajar sendiri** sampai paham seluruh project dan bisa menyelesaikannya. Bacalah berurutan. Setiap bagian punya **percobaan** (jalankan sendiri) dan **cek pemahaman** (jawab dulu, baru lihat kunci di bagian 14).

> Folder `belajar/` ini catatan pribadi, tidak perlu ikut dikumpulkan.

**Daftar isi**

1. [Project ini apa?](#1-project-ini-apa)
2. [Konsep dasar citra digital](#2-konsep-dasar-citra-digital)
3. [Isi folder project](#3-isi-folder-project)
4. [Alur program untuk setiap frame](#4-alur-program-untuk-setiap-frame)
5. [Tahap demi tahap (inti materi)](#5-tahap-demi-tahap)
6. [`main.py`: loop utama](#6-mainpy-loop-utama)
7. [Cara mengubah parameter](#7-cara-mengubah-parameter)
8. [Hasil uji dan cara membacanya](#8-hasil-uji-dan-cara-membacanya)
9. [Hitung manual dan akurasi](#9-hitung-manual-dan-akurasi)
10. [Laporan dibuat dari mana?](#10-laporan-dibuat-dari-mana)
11. [Soal penggunaan AI](#11-soal-penggunaan-ai)
12. [Checklist sampai project selesai](#12-checklist-sampai-project-selesai)
13. [Latihan modifikasi](#13-latihan-modifikasi)
14. [Kunci jawaban cek pemahaman](#14-kunci-jawaban-cek-pemahaman)
15. [Kamus istilah](#15-kamus-istilah)

---

## 1. Project ini apa?

**Satu kalimat:** aplikasi Python yang menonton video lalu lintas, menemukan kendaraan, memberi tiap kendaraan nomor, lalu menghitungnya ketika melewati garis yang kita tentukan.

**Kenapa dibuat?** Data jumlah kendaraan dibutuhkan untuk mengatasi kemacetan, tetapi menghitung manual itu lambat dan rawan salah.

**Hasilnya apa?**
- Video dengan kotak di setiap kendaraan, garis hitung, dan panel jumlah.
- File CSV berisi daftar kendaraan yang lewat (jam, nomor, jenis, arah).
- File CSV ringkasan (jumlah per jenis).

**Ada dua mode** (cara menemukan kendaraan):

| | Mode Klasik | Mode YOLO |
|---|---|---|
| Ide dasar | "Apa yang berbeda dari jalan kosong?" | "Saya kenal bentuk mobil/motor/bus/truk" |
| Teknik | Background subtraction (MOG2) + threshold + morfologi + contour | Deep learning YOLOv8n |
| Pemberi nomor ID | Centroid tracker (buatan sendiri) | ByteTrack (bawaan Ultralytics) |
| Kelebihan | Sangat cepat, tanpa AI, parameternya bisa diutak-atik | Akurat, tahu jenis kendaraan |
| Kelemahan | Gagal pada mobil gelap, malam, dan macet | Lebih lambat |

**Kenapa dua mode?** Dosen mewajibkan mode klasik karena di situ teknik pengolahan citra (threshold, kernel, dan lainnya) terlihat dan bisa diubah langsung. YOLO ditambahkan sebagai pembanding modern.

---

## 2. Konsep dasar citra digital

### 2.1 Gambar = tabel angka

Gambar digital adalah **tabel angka**. Setiap kotak kecil disebut **piksel**.

- Gambar **grayscale** (abu-abu): 1 angka per piksel, 0 = hitam, 255 = putih.
- Gambar **berwarna**: 3 angka per piksel (biru, hijau, merah). OpenCV menyimpannya dengan urutan **BGR**, bukan RGB.

Frame video kita setelah di-resize berukuran **960 × 540** piksel, jadi ada 518.400 piksel, masing-masing berisi 3 angka.

Koordinat piksel ditulis `(x, y)`: **x** ke kanan, **y ke bawah** (beda dengan grafik matematika). Titik `(0, 0)` ada di **pojok kiri atas**.

### 2.2 Video = tumpukan gambar

Video siang kita berisi **735 gambar (frame)**, diputar **30 frame per detik**, jadi durasinya 24,5 detik. Program memproses frame satu per satu.

**FPS (frames per second)** punya dua arti, jangan tertukar:
- FPS video: kecepatan video aslinya (30).
- FPS program: berapa frame yang bisa **diproses** program per detik (YOLO ±13–25, klasik ±40–100). Target dari PRD: minimal 8.

### 2.3 Citra biner dan mask

**Citra biner** hanya punya dua nilai: 0 (hitam) dan 255 (putih). **Mask** adalah citra biner yang dipakai sebagai "stensil": putih = bagian yang dipakai, hitam = diabaikan.

### Cek pemahaman 2

1. Piksel di pojok kanan bawah frame 960×540 koordinatnya berapa?
2. Kenapa mobil yang terlihat 2 detik di video bisa muncul di ±60 frame?

---

## 3. Isi folder project

```
project-uas/
├── src/            ← KODE PROGRAM (ini yang harus kamu pahami)
├── dataset/        ← video input (siang, malam, padat) + SUMBER.md
├── models/         ← yolov8n.pt (otak YOLO, diunduh otomatis)
├── hasil/          ← output: video, CSV, info, evaluasi, hitungan_manual.json
├── images/         ← gambar untuk laporan
├── laporan/        ← laporan .docx, script pembuatnya, naskah video, tanya jawab
├── belajar/        ← file ini (catatan pribadi)
├── venv/           ← "kotak" Python berisi library (jangan diubah)
├── README.md       ← petunjuk pemakaian
└── requirements.txt← daftar library
```

### Isi folder `src/` (urutkan belajarnya seperti ini)

| File | Tugas | Analogi |
|------|-------|---------|
| [config.py](../src/config.py) | Semua pengaturan (angka-angka parameter) | Panel tombol pengatur |
| [preprocessing.py](../src/preprocessing.py) | Merapikan frame: resize, CLAHE, ROI, grayscale, blur | Membersihkan kaca sebelum mengamati |
| [detection.py](../src/detection.py) | Menemukan kendaraan (mode YOLO dan klasik) | Mata petugas |
| [tracker.py](../src/tracker.py) | Memberi nomor ID di mode klasik | Petugas yang menempel stiker nomor |
| [counter.py](../src/counter.py) | Menghitung yang lewat garis | Petugas dengan alat penghitung |
| [visualization.py](../src/visualization.py) | Menggambar kotak, garis, panel | Spidol |
| [utils.py](../src/utils.py) | Hitung FPS, simpan CSV | Buku catatan |
| [main.py](../src/main.py) | Menjalankan semuanya berurutan | Mandor |
| [evaluate.py](../src/evaluate.py) | Menghitung akurasi vs hitungan manual | Pemeriksa |

---

## 4. Alur program untuk setiap frame

```
          ┌──────────────────────────────────────────────┐
          │  main.py: ulangi untuk SETIAP frame video    │
          └──────────────────────────────────────────────┘
                              │
1. BACA frame ────────────────┤  capture.read()
                              ▼
2. PREPROCESSING  ───────────── resize 960 → CLAHE (kalau --clahe) → ROI
                              │
                 ┌────────────┴────────────┐
                 ▼                         ▼
3a. MODE YOLO                      3b. MODE KLASIK
    YOLOv8n deteksi                    grayscale → blur → MOG2 →
    → ByteTrack beri ID                threshold → opening → closing →
                                       dilasi → contour → centroid tracker
                 └────────────┬────────────┘
                              ▼
     Hasil: daftar Detection(track_id, kelas, confidence, kotak)
                              │
4. COUNTING ─────────────────── titik tengah pindah sisi garis? ID belum dihitung?
                              │      → ya: tambah hitungan, catat ke CSV
                              ▼
5. VISUALISASI ─────────────── gambar kotak, garis, panel → tampilkan / simpan
```

Poin penting: **apa pun modenya, hasil deteksinya berbentuk sama**, yaitu `Detection(track_id, class_name, confidence, bbox)` ([detection.py:14](../src/detection.py#L14)). Karena itu `counter.py` dan `visualization.py` tidak perlu tahu mode mana yang dipakai.

---

## 5. Tahap demi tahap

Format setiap tahap: **apa itu** → **kenapa perlu** → **kodenya di mana** → **parameter dan efeknya** → **percobaan**.

### Persiapan percobaan

Buka terminal di VS Code (`Ctrl + ~`), lalu sekali saja:

```
venv\Scripts\activate
```

Kalau berhasil, muncul `(venv)` di awal baris terminal. Semua perintah di bawah dijalankan dari folder project.

Supaya tidak menulis ulang perintah panjang, ingat dua "resep" ini:

```
# Resep SIANG (garis di 80% tinggi, ROI buang langit/pohon)
python src/main.py --source dataset/siang.mp4 --line-pos 0.8 --roi "0,0.55;1,0.55;1,1;0,1" --mode classic

# Resep MALAM
python src/main.py --source dataset/malam.mp4 --line-pos 0.6 --roi "0,0.3;1,0.3;1,1;0,1" --mode yolo
```

Tombol saat jendela aktif: **p** = pause, **s** = screenshot, **q** = keluar.

---

### 5.1 Resize

- **Apa:** mengubah ukuran gambar. Video asli 1280×720 diperkecil menjadi 960×540.
- **Kenapa:** piksel lebih sedikit, jadi proses lebih cepat. Mobil tetap cukup jelas.
- **Kode:** `resize_frame` di [preprocessing.py:6](../src/preprocessing.py#L6). Pakai `cv2.INTER_AREA`, cara memperkecil yang hasilnya halus.
- **Parameter:** `--width` (default 960). Kecil = cepat, tapi mobil kecil makin sulit dideteksi.

**Percobaan:** jalankan resep siang dengan `--width 480`, lalu `--width 1280`. Bandingkan FPS di panel kiri atas.

---

### 5.2 CLAHE (memperbaiki kontras video gelap)

- **Apa:** *Contrast Limited Adaptive Histogram Equalization*. Membuat bagian gelap jadi lebih terang dan kontras.
  - **Histogram** = grafik "berapa banyak piksel di setiap tingkat kecerahan". Video malam punya histogram yang menumpuk di kiri (gelap).
  - **Equalization** = meratakan histogram supaya kecerahan tersebar.
  - **Adaptive** = dilakukan per petak kecil (default 8×8 petak), bukan sekaligus seluruh gambar, sehingga tiap daerah disesuaikan sendiri.
  - **Contrast Limited** = penguatannya dibatasi (clip limit 2,0) supaya noise tidak ikut meledak.
- **Kenapa di ruang warna LAB?** LAB memisahkan **L = kecerahan** dari **a, b = warna**. CLAHE hanya diterapkan pada L, jadi warna tidak berubah. Kalau diterapkan langsung ke B, G, R satu per satu, warnanya bisa bergeser aneh.
- **Kode:** `apply_clahe` di [preprocessing.py:21](../src/preprocessing.py#L21):
  ```python
  lab_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)      # BGR → LAB
  lightness, channel_a, channel_b = cv2.split(lab_frame)   # pisahkan L, a, b
  equalized_lightness = clahe.apply(lightness)             # CLAHE hanya pada L
  return cv2.cvtColor(cv2.merge(...), cv2.COLOR_LAB2BGR)   # gabung lagi → BGR
  ```
- **Parameter:** `--clahe` (aktifkan), `--clahe-clip` (default 2.0), `--clahe-tile` (default 8).
- **Hasil uji:** kecerahan rata-rata video malam naik dari **26 → 42**. Tapi hitungan YOLO malah turun **70 → 63**, karena videonya sebenarnya sudah cukup terang di jalan, dan CLAHE ikut memperkuat silau lampu. Kesimpulan: CLAHE bukan obat ajaib, hanya berguna kalau video benar-benar gelap.

**Percobaan:** jalankan resep malam dua kali, tanpa dan dengan `--clahe`. Pause di detik yang sama, lalu bandingkan kecerahan jalan. Lalu coba `--clahe --clahe-clip 6`: apa yang terjadi pada noise?

Gambar pendukung: [images/prep_tahapan.png](../images/prep_tahapan.png), [images/histogram_clahe.png](../images/histogram_clahe.png).

---

### 5.3 ROI (Region of Interest)

- **Apa:** hanya bagian tertentu dari gambar yang diproses. Sisanya dihitamkan.
- **Kenapa:** langit, pohon yang bergoyang, dan lampu kota bisa dikira kendaraan. Dengan ROI, hanya area jalan yang diperhatikan.
- **Cara kerja:** buat **mask** berbentuk poligon (putih di dalam, hitam di luar), lalu gabungkan dengan frame memakai operasi **AND**. Piksel di luar poligon menjadi 0 (hitam).
- **Kode:** `build_roi_mask` dan `apply_roi_mask` di [preprocessing.py:35-43](../src/preprocessing.py#L35-L43).
- **Format `--roi`:** titik-titik poligon dalam angka **relatif 0–1** (0 = kiri/atas, 1 = kanan/bawah), dipisah titik koma.
  - `"0,0.55;1,0.55;1,1;0,1"` = persegi dari 55% tinggi sampai bawah, artinya 55% bagian atas dibuang.
  - Angka relatif dipakai supaya tetap benar walaupun ukuran frame diubah.
- **Catatan:** yang ditampilkan di layar tetap frame utuh (supaya kamu bisa melihat jalan); hanya frame yang masuk ke detektor yang dihitamkan. Garis ROI digambar tipis berwarna biru muda.

**Percobaan:** jalankan resep siang mode klasik **tanpa** `--roi`. Apakah ada kotak kuning di pepohonan atau langit?

---

### 5.4 Mode klasik: tujuh langkah

Semua langkah ini ada di `extract_foreground_mask` ([detection.py:71](../src/detection.py#L71)) dan `find_vehicle_boxes` ([detection.py:89](../src/detection.py#L89)). Gambar setiap langkah: [images/klasik_tahapan.png](../images/klasik_tahapan.png).

#### Langkah 1: Grayscale

Ubah gambar berwarna menjadi abu-abu (1 angka per piksel). MOG2 cukup bekerja dengan kecerahan, dan prosesnya jadi 3× lebih ringan.

#### Langkah 2: Gaussian blur

- **Apa:** menghaluskan gambar. Setiap piksel diganti rata-rata tertimbang dari tetangganya; tetangga yang paling dekat bobotnya paling besar (bentuk lonceng Gauss).
- **Kenapa:** video punya bintik-bintik noise kecil (kompresi, daun bergoyang). Tanpa blur, bintik ini dikira gerakan.
- **Parameter:** `--blur` (default 5, artinya kernel 5×5; harus ganjil).
  - Besar → noise hilang, tapi tepi mobil kabur dan dua mobil berdekatan bisa menyatu.
  - Hasil uji: blur 3, 5, dan 11 sama-sama 14; blur **21 → turun ke 10**.

#### Langkah 3: Background subtraction MOG2 (bagian terpenting mode klasik)

- **Apa:** program "mengingat" seperti apa jalan saat kosong (*background*), lalu membandingkan setiap frame baru. Piksel yang beda jauh dianggap **foreground** (objek bergerak).
- **Kenapa namanya MOG2?** *Mixture of Gaussians* versi 2 (Zivkovic, 2004). Setiap piksel diingat sebagai beberapa kemungkinan nilai (misalnya aspal terang, aspal terkena bayangan pohon), bukan satu nilai saja, dan modelnya terus diperbarui.
- **Hasilnya tiga nilai:**
  - **0** (hitam) = latar
  - **127** (abu-abu) = **bayangan** (karena `detectShadows=True`)
  - **255** (putih) = objek bergerak
- **Parameter:**
  - `--mog2-history` (500): berapa frame yang diingat. Kecil = cepat beradaptasi, tapi mobil yang berhenti cepat "dilupakan" dan dianggap latar.
  - `--mog2-var` (50): seberapa beda piksel harus dianggap objek. Kecil = lebih sensitif (noise ikut masuk). Hasil uji: 16 → 13, 100 → 12 (default 50 → 14).
- **Inilah sumber kelemahan mode klasik:**
  - Mobil **hitam** di aspal gelap: bedanya kecil, jadi tidak terdeteksi.
  - **Malam**: badan mobil gelap; yang beda hanya lampu dan pantulannya.
  - **Macet**: mobil diam lama dianggap bagian dari jalan.

#### Langkah 4: Threshold

- **Apa:** mengubah gambar menjadi hitam-putih murni dengan aturan: nilai **> 200 → 255**, sisanya **→ 0**.
- **Kenapa 200?** Supaya **bayangan (127) dibuang** dan hanya objek (255) yang tersisa. Angka antara 128–254 hasilnya sama.
- **Parameter:** `--bin-thresh` (200). Kalau diturunkan di bawah 127, bayangan ikut jadi objek, sehingga kotak mobil jadi lebih besar karena bayangannya ikut.
- **Kode:** `cv2.threshold(...)` di [detection.py:75](../src/detection.py#L75).

#### Langkah 5: Operasi morfologi (opening → closing → dilasi)

Morfologi = operasi untuk **merapikan bentuk** di citra biner, memakai **kernel** (stempel kecil, di sini berbentuk elips 5×5).

Dua operasi dasar:
- **Erosi**: mengikis. Objek menyusut, bintik kecil hilang.
- **Dilasi**: menebalkan. Objek membesar, celah kecil tertutup.

Gabungannya:

| Operasi | Urutan | Gunanya di project |
|---------|--------|--------------------|
| **Opening** | erosi lalu dilasi | Membuang bintik noise kecil. Bintik habis tergerus dan tidak bisa tumbuh lagi, sedangkan mobil yang besar kembali ke ukuran semula |
| **Closing** | dilasi lalu erosi | Menutup lubang di badan mobil (kaca mobil sering tidak terdeteksi sebagai foreground) |
| **Dilasi** | dilasi saja | Menyatukan potongan mobil yang masih terpisah |

- **Kode:** [detection.py:79-82](../src/detection.py#L79-L82). Opening sengaja 1 iterasi: waktu diuji dengan 2 iterasi, mobil kecil ikut hilang.
- **Parameter:** `--morph-kernel` (5), `--morph-iter` (2, untuk closing).
  - Kernel besar → lubang tertutup, tapi mobil kecil hilang (opening) dan mobil berdekatan menempel jadi satu (closing/dilasi).
  - Hasil uji: kernel **3 → 16**, 5 → 14, 9 → 13, **15 → 7**.
- Gambar sebelum/sesudah: [images/klasik_sebelum_sesudah_morfologi.png](../images/klasik_sebelum_sesudah_morfologi.png).

#### Langkah 6: Contour + filter luas

- **Contour** = garis keliling setiap gumpalan putih (blob). `cv2.findContours` menemukan semuanya.
- Setiap contour dihitung **luasnya** (jumlah piksel). Yang **lebih kecil dari 800 piksel dibuang** (dianggap noise).
- Sisanya dibuatkan **kotak pembatas** (`boundingRect`).
- **Parameter:** `--min-area` (800). **Ini parameter paling berpengaruh:**
  - 300 → **18** (mobil kecil lolos, tapi noise juga bisa lolos)
  - 800 → 14 (default)
  - 1600 → **5**
  - 3000 → **4** (hanya truk/kendaraan besar)
- **Kode:** [detection.py:89-97](../src/detection.py#L89-L97).

#### Langkah 7: Warm-up + centroid tracker

- **Warm-up:** 30 frame pertama **tidak dihitung** ([detection.py:102](../src/detection.py#L102)). Di awal, MOG2 belum tahu jalan kosong itu seperti apa, sehingga hampir seluruh gambar dianggap objek.
- **Centroid tracker** ([tracker.py](../src/tracker.py)) memberi nomor ID:
  1. Hitung **titik tengah (centroid)** setiap kotak.
  2. Bandingkan dengan titik tengah objek di frame sebelumnya.
  3. Pasangan yang **paling dekat** (jarak Euclidean, rumus Pythagoras) dianggap objek yang sama, asal jaraknya ≤ **60 piksel** (`--max-distance`).
  4. Kotak yang tidak punya pasangan → **objek baru**, diberi ID baru.
  5. Objek yang tidak terlihat lebih dari **15 frame** (`--max-disappeared`) → dihapus.

**Contoh:** frame lalu ada mobil #3 di (300, 400). Frame sekarang ada kotak dengan titik tengah (304, 410). Jaraknya √(4² + 10²) ≈ 10,8 piksel, kurang dari 60, jadi itu tetap mobil #3.

**Percobaan mode klasik (paling penting untuk video):**
1. Jalankan resep siang mode klasik. Pause (**p**), lihat jendela mask: mobil putih/perak terlihat sebagai blob putih, mobil hitam hampir tidak ada.
2. Ulangi dengan `--min-area 3000`. Kotak di mobil kecil hilang, total jadi 4.
3. Ulangi dengan `--morph-kernel 15`. Di jendela mask, blob mobil berdekatan menyatu.
4. Ulangi dengan `--bin-thresh 100`. Blob membesar karena bayangan ikut.

---

### 5.5 Mode YOLO

- **YOLO** (*You Only Look Once*) = model **deep learning** (jaringan saraf tiruan jenis CNN) untuk mendeteksi objek. Gambar cukup "dilihat sekali" dan langsung keluar semua kotak beserta jenisnya, makanya cepat.
- **YOLOv8n**: versi 8, ukuran **n**ano (paling kecil, ±3,2 juta parameter), dipilih karena laptop tidak punya GPU.
- **Pretrained COCO**: model sudah dilatih oleh Ultralytics dengan dataset COCO (80 jenis benda). Kita tidak melatih ulang, hanya memakai 4 kelas: **2 = car (mobil), 3 = motorcycle (motor), 5 = bus, 7 = truck (truk)**.
- **Confidence** = seberapa yakin model (0–1). Angka di label kotak, misalnya `mobil 0.82`.
- **ByteTrack** = tracker bawaan Ultralytics untuk memberi ID. Lebih pintar dari centroid tracker:
  - Memprediksi posisi berikutnya (Kalman filter), bukan sekadar mencari yang terdekat.
  - Mencocokkan berdasarkan **tumpang tindih kotak (IoU)**.
  - Kotak yang confidence-nya rendah tetap dipakai untuk menyambung ID, sehingga mobil yang tertutup sebagian tidak cepat kehilangan ID.
- **Kode:** cukup satu pemanggilan di [detection.py:36](../src/detection.py#L36):
  ```python
  results = self.model.track(
      frame,
      persist=True,                 # ingat ID dari frame sebelumnya
      tracker="bytetrack.yaml",     # pakai ByteTrack
      classes=[2, 3, 5, 7],         # hanya mobil, motor, bus, truk
      conf=0.35,                    # buang yang keyakinannya < 0,35
      imgsz=640,                    # ukuran gambar yang dilihat YOLO
  )
  ```
- **Parameter:**
  - `--conf` (0.35): naik → kotak palsu berkurang, tapi kendaraan jauh/samar hilang. Hasil uji: 0,2 → 28; **0,6 → 27** (satu truk jauh hilang).
  - `--imgsz` (640): turun → lebih cepat, objek kecil hilang. 416 → 26.
  - `--skip-frames` (0): 1 = proses 1 dari 2 frame. Lebih cepat, hasil 27.

**Percobaan:** jalankan resep siang dengan `--mode yolo`, lalu dengan `--conf 0.6`. Perhatikan kotak di kendaraan yang jauh.

---

### 5.6 Counting dengan cross product (wajib paham betul)

**Masalah:** bagaimana komputer tahu sebuah mobil **baru saja melewati** garis?

**Ide:** sebuah garis membagi layar jadi **dua sisi**. Kalau titik tengah mobil frame lalu ada di sisi A, dan sekarang di sisi B, berarti mobil itu baru saja melintas.

**Cara tahu sebuah titik di sisi mana:** pakai **cross product**. Untuk garis dari titik **A** ke **B** dan titik **P**:

```
c = (Bx − Ax) × (Py − Ay) − (By − Ay) × (Px − Ax)
```

- `c > 0` → P di satu sisi
- `c < 0` → P di sisi lainnya
- `c = 0` → P tepat di garis

Kode: `cross_product_sign` di [counter.py:9](../src/counter.py#L9).

#### Contoh hitungan (kerjakan di kertas)

Video siang, frame 960×540, `--line-pos 0.8` → garis horizontal di y = 0,8 × 539 ≈ **431**.
- A = (0, 431), B = (959, 431)

Mobil #12, titik tengah:
- frame lalu: P₁ = (300, 420) (di atas garis)
- frame ini: P₂ = (302, 440) (di bawah garis)

Hitung c untuk P₁:
```
c₁ = (959 − 0) × (420 − 431) − (431 − 431) × (300 − 0)
   = 959 × (−11) − 0
   = −10.549   → NEGATIF
```
Hitung c untuk P₂:
```
c₂ = 959 × (440 − 431) − 0
   = 959 × 9
   = 8.631     → POSITIF
```
Tandanya berubah dari negatif ke positif, jadi **mobil #12 melintas**, ke arah **positif = "masuk"**.

#### Arah masuk/keluar

- "**masuk**" = pindah ke sisi **positif**, yaitu sisi **kanan** garis kalau kita berjalan dari A ke B.
- Garis horizontal default digambar dari kiri ke kanan, jadi sisi kanannya = **bawah**. "Masuk" = bergerak ke bawah layar (mendekati kamera), "keluar" = bergerak ke atas (menjauh).
- Mau membalik arah? Tukar urutan titik: `--line "1,0.8;0,0.8"`.

#### Supaya tidak dihitung dua kali

Di `LineCounter.update` ([counter.py:59](../src/counter.py#L59)):
1. Ambil titik tengah lama dan baru untuk ID yang sama.
2. Kalau ID ini **sudah pernah dihitung** (`counted_ids`), lewati.
3. Kalau berpindah sisi **dan** lintasannya benar-benar memotong ruas garis (`segments_intersect`), hitung, lalu masukkan ID ke `counted_ids` ([counter.py:72](../src/counter.py#L72)).

Jadi walaupun mobil berhenti tepat di atas garis lalu maju-mundur, ID-nya hanya dihitung **sekali**.

**Kapan bisa tetap salah?** Kalau tracker **mengganti ID** (ID switch), misalnya mobil tertutup truk lalu muncul lagi dengan nomor baru, mobil itu bisa terhitung dua kali. Ini kelemahan yang wajib kamu sebut.

**Percobaan:** jalankan resep siang mode YOLO. Pause tepat saat garis berkedip hijau. Di terminal tercetak `ID xx mobil masuk`. Cocokkan dengan kotak di layar.

---

### 5.7 Visualisasi dan output

- [visualization.py](../src/visualization.py) menggambar:
  - Kotak berwarna per kelas (hijau = mobil, biru = motor, oranye = bus, ungu = truk, kuning = "kendaraan" mode klasik).
  - Label `#ID kelas confidence` dan titik tengah.
  - Garis merah yang **berkedip hijau 5 frame** setelah ada yang melintas.
  - Panel kiri atas: jumlah per kelas (masuk/keluar), TOTAL, FPS.
- File output di `hasil/` (nama `<video>_<mode>`, misalnya `siang_yolo`):

| File | Isi | Kapan dibuat |
|------|-----|--------------|
| `video_siang_yolo.mp4` | Video beranotasi | Hanya dengan `--save` |
| `event_siang_yolo.csv` | Satu baris per kendaraan yang lewat: `timestamp, frame, track_id, kelas, arah` | Selalu |
| `ringkasan_siang_yolo.csv` | Jumlah per kelas: `kelas, masuk, keluar, total` | Selalu |
| `info_siang_yolo.json` | Jumlah frame, rata-rata FPS, semua parameter yang dipakai | Selalu |

---

## 6. `main.py`: loop utama

Buka [main.py](../src/main.py). Urutannya:

1. **`parse_args()`** ([main.py:31](../src/main.py#L31)): membaca perintah dari terminal (`--mode`, `--min-area`, dan lainnya).
2. **`build_config()`** ([main.py:70](../src/main.py#L70)): menimpa nilai default di `config.py` dengan yang kamu ketik.
3. Membuka video, memilih detektor sesuai mode, membuat `Preprocessor`.
4. **Loop `while True`** ([main.py:123](../src/main.py#L123)), untuk setiap frame:
   ```
   baca frame → kalau habis, berhenti
   preprocessing (display_frame untuk ditampilkan, detection_frame untuk dideteksi)
   detections = detector.detect(detection_frame)
   events = line_counter.update(detections, ...)  → catat ke CSV + print di terminal
   gambar ROI, garis, kotak, panel
   kalau --save → tulis ke video
   kalau ada jendela → imshow, baca tombol q/p/s
   ```
5. Setelah loop: simpan ringkasan CSV dan info JSON, lalu cetak hasil akhir.

**Tentang Python di kode ini (cukup tahu ini):**
- `class` = cetakan objek yang punya data dan fungsi sendiri. Contoh: `LineCounter` menyimpan garis, ID yang sudah dihitung, dan jumlahnya.
- `self.xxx` = data milik objek itu sendiri.
- `@dataclass` = cara singkat membuat class yang isinya hanya data (contoh: `Config`, `Detection`).
- `def nama(...)` = fungsi.
- Komentar `#` dan teks `"""..."""` = penjelasan, tidak dijalankan.

---

## 7. Cara mengubah parameter

**Cara 1, lewat terminal (paling mudah, cocok untuk demo):** tambahkan argumen.

```
python src/main.py --source dataset/siang.mp4 --mode classic --line-pos 0.8 --roi "0,0.55;1,0.55;1,1;0,1" --min-area 1600
```

Daftar semua argumen: `python src/main.py --help`.

**Cara 2, lewat `config.py` (kalau dosen minta ubah di kode):** buka [config.py](../src/config.py), ubah angkanya, simpan, lalu jalankan lagi **tanpa** argumen itu. Contoh: ubah baris `min_contour_area: int = 800` menjadi `1600`.

> Kalau argumen terminal dan `config.py` berbeda, **argumen terminal yang menang**, karena argumen menimpa default.

### Tabel ringkas efek parameter

| Parameter | Argumen | Default | Dinaikkan → | Diturunkan → |
|-----------|---------|---------|-------------|--------------|
| Lebar frame | `--width` | 960 | lambat, detail lebih jelas | cepat, objek kecil hilang |
| CLAHE clip | `--clahe-clip` | 2.0 | lebih terang & kontras, noise naik | efek melemah |
| Blur | `--blur` | 5 | noise hilang, objek menyatu | noise lolos |
| MOG2 varThreshold | `--mog2-var` | 50 | kurang sensitif | noise ikut jadi objek |
| MOG2 history | `--mog2-history` | 500 | lambat beradaptasi | mobil berhenti cepat "hilang" |
| Threshold biner | `--bin-thresh` | 200 | (≥255 tidak ada yang lolos) | <127: bayangan ikut |
| Kernel morfologi | `--morph-kernel` | 5 | blob menyatu, objek kecil hilang | lubang tidak tertutup, mobil pecah |
| Luas contour min | `--min-area` | 800 | mobil kecil terbuang | noise ikut terhitung |
| Jarak tracker | `--max-distance` | 60 | ID objek bisa tertukar | ID mudah berganti → hitung ganda |
| Confidence YOLO | `--conf` | 0.35 | kendaraan samar hilang | deteksi palsu bertambah |
| Ukuran YOLO | `--imgsz` | 640 | lambat, objek kecil lebih terdeteksi | cepat, objek kecil hilang |
| Posisi garis | `--line-pos` | 0.6 | garis turun (dekat kamera) | garis naik (dekat cakrawala) |

---

## 8. Hasil uji dan cara membacanya

### Skenario 1–3

| Skenario | YOLO total (masuk/keluar) | Klasik total | FPS YOLO / Klasik |
|----------|---------------------------|--------------|-------------------|
| Siang | **28** (16/12): mobil 23, truk 4, bus 1 | **14** | 12,9 / 41,1 |
| Malam | **70** (30/40); dengan CLAHE **63** | **7**; dengan CLAHE 11 | 14,5 / 44,6 |
| Padat/macet | **5** (4/1) | **0** | 13,4 / 33,1 |

**Cara menceritakannya:**
- **Siang:** klasik hanya setengah dari YOLO karena **mobil hitam** tidak terlihat di mask MOG2.
- **Malam:** klasik hampir gagal karena hanya **lampu dan pantulan** yang tersegmentasi, dan itu kecil sehingga dibuang filter 800 piksel. CLAHE menerangkan gambar tapi **tidak** menaikkan hitungan YOLO.
- **Macet:** klasik **0** karena mobil diam/merayap dianggap latar. YOLO 5, tapi **1 "keluar" itu salah**: semua mobil bergerak ke kanan, jadi tidak mungkin ada yang keluar. Penyebabnya oklusi, yaitu mobil tertutup sebagian sehingga kotaknya goyang dan titik tengahnya meloncat mundur melewati garis.
- **FPS** berubah-ubah tergantung kondisi laptop (YOLO 12,9–22,4 pada pengulangan), tapi **hitungannya selalu sama** (28, 28, 28).

### Skenario 4 (variasi parameter, video siang, mode klasik, default = 14)

| Parameter | Nilai → total |
|-----------|---------------|
| `min_contour_area` | 300 → 18, **800 → 14**, 1600 → 5, 3000 → 4 |
| `morph_kernel` | 3 → 16, **5 → 14**, 9 → 13, 15 → 7 |
| `blur_kernel` | 3 → 14, **5 → 14**, 11 → 14, 21 → 10 |
| `mog2_var_threshold` | 16 → 13, **50 → 14**, 100 → 12 |

Grafik: [images/grafik_parameter.png](../images/grafik_parameter.png).

### Hal yang ditemukan saat membuat project (bagus untuk diceritakan)

- Garis default 0,6 di video siang jatuh **dekat cakrawala**, tempat mobil masih kecil, sehingga hanya 5 yang terhitung. Garis dipindah ke 0,8.
- Video macet pertama ternyata **kameranya bergerak/zoom**, sehingga garis ikut bergeser dan menghitung palsu. Videonya diganti.
- Opening 2 iterasi membuat mobil kecil hilang, jadi diubah ke 1 iterasi.

---

## 9. Hitung manual dan akurasi

Ini **wajib kamu kerjakan sendiri**, dan sekaligus cara terbaik untuk memahami garis hitung.

### Langkah

1. Buka video hasil, misalnya `hasil/video_siang_yolo.mp4`, di VLC/Media Player. Garis merahnya terlihat.
2. Tonton pelan (VLC: tombol `[` untuk memperlambat; `E` untuk maju per frame).
3. Hitung setiap kendaraan yang **titik tengahnya** melewati garis merah, per jenis (mobil/motor/bus/truk). Pakai tabel tally di kertas.
4. Ulangi untuk `video_malam_yolo.mp4` dan `video_padat_yolo.mp4`.
   - Video padat: garisnya **vertikal** di tengah, kendaraan bergerak ke kanan.
5. Isi [hasil/hitungan_manual.json](../hasil/hitungan_manual.json), ganti `null` dengan angka:
   ```json
   "siang": {"mobil": 24, "motor": 0, "bus": 0, "truk": 5},
   ```
   (angka di atas hanya contoh format, **jangan disalin**)
6. Jalankan:
   ```
   python src/evaluate.py --manual-file hasil/hitungan_manual.json
   python laporan/build_report.py
   ```
   Tabel akurasi di laporan terisi otomatis dan stabilo kuningnya hilang.

### Rumus akurasi

```
akurasi = 1 − |prediksi − manual| / manual
```

Contoh: prediksi 28, manual 30 → 1 − 2/30 = 0,933 = **93,3%**.

Kalau prediksi lebih banyak dari manual (misalnya 32 vs 30), akurasinya juga 93,3%, karena yang dihitung selisihnya (tanda mutlak `| |`). Rumus ini hanya melihat **jumlah**, bukan apakah mobil yang dihitung benar-benar mobil yang sama. Ini keterbatasan yang boleh kamu sebut.

---

## 10. Laporan dibuat dari mana?

Laporan `.docx` **dibuat oleh script**, bukan diketik manual, sehingga angkanya selalu cocok dengan hasil run.

1. `python laporan/build_figures.py`: membuat semua gambar di `images/` dan `laporan/flowchart.png`.
2. `python laporan/build_report.py`: menyusun `laporan/Laporan_UAS_241011402348.docx`, membaca angka dari `hasil/`, dan mengambil potongan kode langsung dari `src/`.

Kalau kamu mengubah sesuatu (misalnya isi hitungan manual atau link video), cukup jalankan ulang script kedua.

**Link video dan source code:** buka [laporan/build_report.py](../laporan/build_report.py), ganti `VIDEO_LINK = "[LINK_VIDEO]"` dan `SOURCE_CODE_LINK = "[LINK_SOURCE_CODE]"` di bagian atas, lalu bangun ulang.

Kalau mau mengubah kalimat di laporan, lebih aman mengubahnya di Word setelah semuanya final. Tapi ingat: kalau script dijalankan lagi, perubahan manual di Word akan tertimpa.

---

## 11. Soal penggunaan AI

Laporan dan README sudah mencantumkan **pernyataan penggunaan AI** (Claude membantu membuat kode dan laporan). Ini jujur dan memang diminta panduan. Konsekuensinya, dosen bisa menguji apakah kamu benar-benar paham, misalnya dengan menunjuk satu baris atau meminta perubahan langsung. Itu sebabnya panduan ini dibuat. Kalau kamu bisa mengerjakan semua cek pemahaman dan latihan di bagian 13 tanpa melihat kunci, kamu aman.

---

## 12. Checklist sampai project selesai

- [ ] Baca panduan ini sampai bagian 8, jalankan semua percobaan
- [ ] Jawab semua cek pemahaman tanpa melihat kunci
- [ ] Kerjakan latihan modifikasi di bagian 13
- [ ] Hitung manual 3 video, isi `hasil/hitungan_manual.json`
- [ ] Jalankan `evaluate.py` dan `build_report.py`, lalu cek tabel akurasi di laporan
- [ ] Buka laporan di Word: cek nama, NIM, kelas, dosen di cover
- [ ] Latihan bicara pakai [02_contekan_video.md](02_contekan_video.md) dan [laporan/persiapan_tanya_jawab.md](../laporan/persiapan_tanya_jawab.md)
- [ ] Rekam video (OBS, 1080p, 5–10 menit)
- [ ] Unggah YouTube dengan visibilitas **PUBLIK**, tes buka di jendela incognito
- [ ] Isi `VIDEO_LINK` dan `SOURCE_CODE_LINK` di `build_report.py`, lalu bangun ulang laporan
- [ ] Kumpulkan lewat Google Form sebelum **Sabtu, 12 Desember 2026**

---

## 13. Latihan modifikasi

Kerjakan sampai lancar tanpa melihat catatan. Setelah selesai, **kembalikan ke nilai semula**.

1. **Ubah luas contour lewat `config.py`:** ganti `min_contour_area` ke 3000, jalankan resep siang mode klasik, lihat totalnya. Jelaskan kenapa turun.
2. **Pindahkan garis:** `--line-pos 0.6` di video siang. Kenapa hitungannya turun?
3. **Garis miring:** `--line "0,0.7;1,0.9"`.
4. **Balik arah:** `--line "1,0.8;0,0.8"`. Apa yang terjadi pada kolom masuk/keluar?
5. **Ganti warna kotak mobil** di [visualization.py](../src/visualization.py) baris `"mobil": (0, 200, 0)` menjadi `(0, 0, 255)`. Warnanya apa? (Ingat: urutannya BGR.)
6. **Hanya hitung mobil:** di `config.py` ubah `COCO_VEHICLE_CLASSES` menjadi `{2: "mobil"}`, lalu jalankan mode YOLO.
7. **Tampilkan mask sebelum morfologi:** di [main.py](../src/main.py) cari `detector.stage_images["final"]`, ganti `"final"` menjadi `"threshold"`. Bandingkan jendela mask-nya.
8. **Bayangan ikut:** jalankan mode klasik dengan `--bin-thresh 100`. Kenapa kotaknya membesar?

---

## 14. Kunci jawaban cek pemahaman

**Cek 2**
1. `(959, 539)`, karena dihitung mulai dari 0.
2. Video diputar 30 frame per detik, jadi 2 detik × 30 = 60 frame. Itu sebabnya perlu ID supaya tidak dihitung 60 kali.

**Pertanyaan sesi chat sebelumnya**
- *Di jendela mask kendaraan warna apa?* Putih (255) di atas latar hitam (0).
- *Mobil yang tidak dapat kotak di mode klasik warnanya?* Umumnya hitam/gelap. Nilai grayscale-nya mirip aspal, jadi MOG2 tidak menganggapnya berbeda dari latar.
- *Label YOLO vs klasik?* YOLO menyebut jenis (mobil/truk/...) dan confidence; klasik hanya "kendaraan" tanpa confidence.
- *Kenapa klasik gagal saat macet?* Mobil diam atau sangat pelan lama-lama dianggap bagian dari latar oleh MOG2, dan sejak frame pertama sudah ada di sana, jadi tidak pernah muncul sebagai foreground.
- *"Kenapa tidak pakai YOLO saja?"* Mode klasik memperlihatkan teknik pengolahan citra yang bisa diatur langsung (threshold, kernel, luas contour), sesuai tujuan mata kuliah. Mode klasik juga jauh lebih cepat dan tidak butuh model AI, sehingga cocok sebagai pembanding untuk melihat kapan metode sederhana cukup dan kapan perlu deep learning.

**Latihan 13**
1. Turun ke 4: mobil biasa luasnya di bawah 3000 piksel sehingga dibuang; hanya truk yang tersisa.
2. Garis dekat cakrawala, mobil masih sangat kecil sehingga sulit dideteksi dan sering tidak stabil.
4. Masuk dan keluar tertukar, karena sisi "kanan" garis sekarang ada di atas.
5. Merah, karena (B=0, G=0, R=255).
8. Ambang 100 lebih kecil dari 127, jadi piksel bayangan (127) ikut menjadi putih dan kotak mobil ikut mencakup bayangannya.

---

## 15. Kamus istilah

| Istilah | Arti singkat |
|---------|--------------|
| Piksel | Titik terkecil gambar, berisi angka kecerahan/warna |
| BGR | Urutan warna di OpenCV: Biru, Hijau, Merah |
| Grayscale | Gambar abu-abu, 1 angka per piksel (0–255) |
| LAB | Ruang warna: L = kecerahan, a & b = warna |
| Histogram | Grafik jumlah piksel per tingkat kecerahan |
| CLAHE | Perataan histogram per petak, dengan batas penguatan |
| ROI | Area yang diproses; sisanya diabaikan |
| Mask | Gambar hitam-putih untuk memilih area |
| Kernel | "Stempel" kecil untuk blur/morfologi (mis. 5×5) |
| Gaussian blur | Penghalusan dengan bobot berbentuk lonceng |
| Background subtraction | Memisahkan objek bergerak dari latar |
| MOG2 | Metode background subtraction berbasis campuran Gaussian |
| Foreground | Objek bergerak (putih di mask) |
| Threshold | Ambang: di atas → putih, di bawah → hitam |
| Erosi / Dilasi | Mengikis / menebalkan objek putih |
| Opening / Closing | Erosi→dilasi (buang noise) / dilasi→erosi (tutup lubang) |
| Contour | Garis keliling sebuah blob |
| Bounding box | Kotak pembatas objek (x1, y1, x2, y2) |
| CNN | Jaringan saraf yang belajar fitur gambar |
| YOLO | Model deteksi objek yang melihat gambar sekali |
| Confidence | Tingkat keyakinan deteksi (0–1) |
| COCO | Dataset 80 jenis benda untuk melatih YOLO |
| Tracking | Memberi ID konsisten antar frame |
| ByteTrack | Tracker YOLO: Kalman filter + IoU + deteksi confidence rendah |
| Centroid tracker | Tracker sederhana berbasis titik tengah terdekat |
| ID switch | Tracker memberi ID baru ke objek yang sama (bisa hitung ganda) |
| Oklusi | Objek tertutup sebagian oleh objek lain |
| Cross product | Rumus untuk tahu titik ada di sisi mana dari garis |
| FPS | Frame per detik |
| Akurasi | 1 − selisih/manual |
