# PRD — Aplikasi Penghitung Kendaraan Berbasis Pengolahan Citra (UAS Pencitraan Digital)

> Dokumen ini adalah instruksi untuk Claude Code. Bangun **seluruh deliverable UAS**: aplikasi + source code + README, **laporan project (.docx)**, dan **naskah video presentasi**. Kerjakan langkah demi langkah dan jalankan/uji setiap tahap sebelum lanjut. Semua angka di laporan harus berasal dari hasil run yang sebenarnya, jangan dikarang.
>
> **Identitas (isi sebelum mulai):** Nama: `[KUSUMA YUDA MUBAROK]` · NIM: `[241011402348]` · Kelas: `[05TPLE004]` · Dosen: `[HARDIANSYAH S.KOM, M.M, M.KOM]`

## 1. Ringkasan

Aplikasi desktop berbasis Python yang menghitung jumlah kendaraan (mobil, motor, bus, truk) dari **file video** lalu lintas. Kendaraan dideteksi, dilacak (diberi ID unik), dan dihitung saat melewati **garis virtual**. Tersedia dua mode:

- **Mode YOLO**: deteksi deep learning (YOLOv8n) + tracking ByteTrack.
- **Mode Klasik**: background subtraction (MOG2) + threshold + morfologi + contour + centroid tracker.

Mode klasik **wajib ada**: dosen akan meminta mahasiswa mengubah parameter langsung (threshold, kernel blur/morfologi, posisi garis) dan menjelaskan dampaknya pada output.

**Konteks:** project UAS individu, mata kuliah Pengolahan Citra Digital, Teknik Informatika, Universitas Pamulang. Deadline pengumpulan: **Sabtu, 12 Desember 2026**.

## 2. Tujuan

1. Menghitung kendaraan per jenis dan per arah dari video secara otomatis.
2. Menerapkan **minimal 3 teknik pengolahan citra yang terintegrasi** dalam satu pipeline (bukan filter terpisah).
3. Menghasilkan output yang dapat diamati dan diuji: video beranotasi, CSV hasil hitungan, dan tangkapan layar.
4. Menguji aplikasi pada **minimal 3 skenario** yang berbeda dan menghitung akurasinya terhadap hitungan manual.

## 3. Batasan Teknis

- **Hanya CPU** (laptop tanpa GPU NVIDIA). Pakai `yolov8n.pt`, `imgsz` default 640 (bisa diturunkan ke 480/416), dan opsi `--skip-frames` untuk mempercepat.
- Python 3.10+.
- Library: `opencv-python`, `numpy`, `ultralytics`, `lap` (untuk ByteTrack). Jangan tambahkan dependensi yang tidak dipakai.
- Input berupa file video (`.mp4`). Webcam opsional (`--source 0`).
- Video contoh diambil dari internet (misalnya Pexels/Pixabay, video lalu lintas yang bebas lisensi). Catat sumbernya di README dan laporan.

## 4. Pipeline Pengolahan Citra

```
Video input
  → [1] Preprocessing: resize → CLAHE (opsional, untuk video gelap/malam) → masking ROI
  → [2a] Mode YOLO: deteksi YOLOv8n (kelas COCO 2,3,5,7) → tracking ByteTrack
     [2b] Mode Klasik: grayscale → Gaussian blur → MOG2 → threshold (buang bayangan) →
          morfologi (opening + closing + dilasi) → contour → filter luas → centroid tracker
  → [3] Counting: deteksi perpotongan garis virtual (per ID, per arah, per kelas)
  → [4] Output: anotasi frame, panel jumlah, video hasil, CSV, screenshot
```

Teknik citra yang dipakai (untuk laporan): resize, color space conversion (BGR→LAB/Gray), CLAHE (histogram equalization adaptif), ROI masking, Gaussian blur, background subtraction, thresholding, operasi morfologi, contour detection, object detection (YOLO), dan object tracking.

## 5. Fitur Fungsional

| ID | Fitur | Keterangan |
|----|-------|------------|
| F1 | Input video | `--source path/video.mp4` atau `0` untuk webcam |
| F2 | Pilihan mode | `--mode yolo` (default) atau `--mode classic` |
| F3 | Preprocessing | Resize lebar frame (`--width`, default 960). CLAHE aktif dengan `--clahe`. ROI berupa poligon (koordinat relatif 0–1) dari config |
| F4 | Deteksi + tracking | YOLO: `model.track(..., persist=True, tracker="bytetrack.yaml", classes=[2,3,5,7])`. Klasik: centroid tracker buatan sendiri (jarak Euclidean, `max_disappeared`, `max_distance`) |
| F5 | Garis hitung | Garis horizontal di `--line-pos` (rasio tinggi frame, default 0.6), atau dua titik custom di config |
| F6 | Counting | Hitung saat titik tengah objek berpindah sisi garis (pakai tanda cross product). Tiap ID hanya dihitung sekali. Pisahkan arah **masuk/keluar** dan per kelas (mobil/motor/bus/truk). Mode klasik: kelas = "kendaraan" (opsional: klasifikasi kasar berdasarkan luas contour → motor / mobil / besar) |
| F7 | Visualisasi | Bounding box + ID + label + confidence, garis hitung (berubah warna sesaat saat ada yang melintas), panel jumlah per kelas & arah, FPS. Mode klasik: jendela tambahan menampilkan foreground mask setelah morfologi |
| F8 | Output | Video beranotasi ke `hasil/` (`--save`), CSV event (`timestamp, frame, track_id, kelas, arah`), CSV ringkasan, screenshot dengan tombol `s` |
| F9 | Kontrol | `q` keluar, `p` pause, `s` screenshot. `--no-show` untuk mode tanpa jendela (headless) |
| F10 | Evaluasi | Script `src/evaluate.py`: input hitungan manual vs hitungan aplikasi → akurasi = `1 − |prediksi − manual| / manual`, tampilkan per kelas dan total, simpan ke `hasil/evaluasi.csv` |

## 6. Parameter yang Harus Mudah Diubah

Semua parameter dikumpulkan di `src/config.py` (dataclass) dan bisa di-override lewat argumen CLI. Beri komentar singkat tentang efek setiap parameter.

| Parameter | Default | Efek bila diubah |
|-----------|---------|------------------|
| `conf_threshold` | 0.35 | Lebih tinggi → deteksi palsu berkurang, tapi kendaraan yang samar bisa terlewat |
| `imgsz` | 640 | Lebih kecil → lebih cepat, tapi akurasi pada objek kecil turun |
| `clahe_clip_limit`, `clahe_tile` | 2.0, (8,8) | Kontras video gelap |
| `blur_kernel` | (5,5) | Lebih besar → noise berkurang, tapi objek menyatu |
| `mog2_history`, `mog2_var_threshold` | 500, 50 | Sensitivitas background subtraction |
| `binary_threshold` | 200 | Membuang bayangan (nilai 127 dari MOG2) |
| `morph_kernel`, iterasi | (5,5), 2 | Menutup lubang / menggabungkan blob |
| `min_contour_area` | 800 | Menyaring noise kecil |
| `line_pos` | 0.6 | Posisi garis hitung |
| `max_distance`, `max_disappeared` | 60, 15 | Centroid tracker (mode klasik) |

## 7. Struktur Project

```
PROJECT_UAS/
├── README.md
├── requirements.txt
├── dataset/            # video input (+ SUMBER.md berisi link & lisensi)
├── images/             # screenshot untuk laporan
├── models/             # yolov8n.pt (diunduh otomatis oleh ultralytics)
├── laporan/
│   ├── Laporan_UAS_[NIM].docx   # laporan final
│   ├── build_report.py          # script python-docx pembuat laporan
│   ├── flowchart.png            # diagram alur sistem
│   └── naskah_video.md          # naskah + checklist video presentasi
├── src/
│   ├── main.py         # entry point, argparse, loop video
│   ├── config.py       # semua parameter
│   ├── preprocessing.py# resize, CLAHE, ROI, grayscale, blur
│   ├── detection.py    # YoloVehicleDetector, ClassicVehicleDetector
│   ├── tracker.py      # CentroidTracker (mode klasik)
│   ├── counter.py      # LineCounter
│   ├── visualization.py# gambar box, garis, panel
│   ├── evaluate.py     # akurasi vs hitungan manual
│   └── utils.py        # FPS, simpan CSV, path helper
└── hasil/              # video output, CSV, evaluasi
```

Gunakan struktur data yang konsisten antar mode, misalnya `Detection(track_id, class_name, confidence, bbox)`, supaya `counter.py` dan `visualization.py` tidak peduli mode mana yang dipakai.

## 8. Standar Kode (dari rubrik dosen)

- Nama variabel dan fungsi deskriptif dalam bahasa Inggris (`gray_frame`, `apply_clahe()`, bukan `a`, `b`).
- Fungsi preprocessing, deteksi, counting, dan tampilan dipisah per modul.
- Docstring dan komentar dalam **Bahasa Indonesia** untuk logika penting saja; jangan mengulang isi kode.
- Tidak ada kode mati, file sementara, atau dependensi yang tidak terpakai.
- Kode, dataset, model, konfigurasi, dan hasil dipisah foldernya.

## 9. README.md Wajib Memuat

- Deskripsi singkat dan fitur
- Instalasi (`python -m venv venv`, `pip install -r requirements.txt`)
- Contoh perintah:
  - `python src/main.py --source dataset/siang.mp4 --mode yolo --save`
  - `python src/main.py --source dataset/malam.mp4 --mode yolo --clahe --save`
  - `python src/main.py --source dataset/siang.mp4 --mode classic --save`
  - `python src/evaluate.py --pred hasil/ringkasan_siang.csv --manual 42`
- Daftar argumen CLI dan tombol keyboard
- Input yang dibutuhkan dan sumber video/model
- Pernyataan penggunaan bantuan AI (Claude) dan library pihak ketiga

## 10. Skenario Pengujian

| No | Skenario | Mode | Yang diukur |
|----|----------|------|-------------|
| 1 | Jalan siang, lalu lintas lancar | YOLO & Klasik | Akurasi hitung, FPS |
| 2 | Jalan malam / pencahayaan rendah | YOLO tanpa vs dengan CLAHE | Pengaruh CLAHE |
| 3 | Jalan padat / macet (oklusi) | YOLO & Klasik | Double count / objek terlewat |
| 4 (opsional) | Variasi parameter | Klasik | Efek `min_contour_area`, `morph_kernel`, `blur_kernel` |

Untuk setiap skenario, simpan video hasil, CSV, dan 1–2 screenshot ke `hasil/` dan `images/`. Hitungan manual dilakukan oleh mahasiswa sendiri.

## 11. Kriteria Selesai (Acceptance Criteria)

- [ ] `pip install -r requirements.txt` lalu `python src/main.py --source <video>` berjalan tanpa error di CPU.
- [ ] Kedua mode berfungsi dan menghasilkan video beranotasi serta CSV.
- [ ] Satu kendaraan tidak terhitung dua kali saat melintasi garis.
- [ ] Mode YOLO mencapai ≥ 8 FPS di CPU pada lebar 960 (pakai `--skip-frames` bila perlu).
- [ ] Semua parameter di bagian 6 bisa diubah lewat config/CLI dan efeknya terlihat.
- [ ] `evaluate.py` menghasilkan tabel akurasi.
- [ ] README lengkap dan struktur folder sesuai bagian 7.

## 12. Laporan Project (bobot 30%)

Buat `laporan/Laporan_UAS_[NIM].docx` menggunakan `python-docx` (script `laporan/build_report.py`, supaya bisa dibangun ulang setelah hasil uji diperbarui).

**Format:** A4, Times New Roman 12, spasi 1.5, margin 4-3-3-3 cm (kiri-atas-kanan-bawah), heading bernomor, nomor halaman, dan caption untuk gambar/tabel ("Gambar 3.1 ...", "Tabel 4.1 ...").

**Susunan (sesuai panduan dosen):**

- **Cover**: logo/nama Universitas Pamulang, Fakultas Ilmu Komputer, Teknik Informatika S-1, judul project, mata kuliah Pengolahan Citra Digital, nama, NIM, kelas, dosen, tahun 2026.
- Kata Pengantar, Daftar Isi, Daftar Gambar, Daftar Tabel.
- **BAB I Pendahuluan** (rubrik: latar belakang & rumusan masalah 4 poin, tujuan & kesesuaian solusi 3 poin)
  - 1.1 Latar Belakang: kemacetan, kebutuhan data volume lalu lintas, keterbatasan penghitungan manual.
  - 1.2 Identifikasi Masalah
  - 1.3 Rumusan Masalah (3–4 pertanyaan)
  - 1.4 Tujuan (menjawab setiap rumusan masalah)
  - 1.5 Batasan Masalah: CPU, file video, 4 kelas kendaraan, kamera statis
  - 1.6 Manfaat
- **BAB II Dasar Teori** (rubrik: dasar teori 4 poin)
  - Citra digital & ruang warna (RGB/BGR, grayscale, LAB), video sebagai urutan frame
  - Resize & ROI masking, histogram & CLAHE, Gaussian blur (rumus kernel)
  - Background subtraction (MOG2), thresholding, operasi morfologi (erosi, dilasi, opening, closing)
  - Contour detection, object detection & CNN, YOLO (YOLOv8), object tracking (ByteTrack, centroid tracker), metode perpotongan garis (cross product)
  - Penelitian terkait (2–3)
  - **Referensi wajib nyata dan bisa dicek**: dokumentasi OpenCV, dokumentasi Ultralytics, paper YOLO (Redmon dkk., 2016), ByteTrack (Zhang dkk., 2022), Zivkovic (2004) untuk MOG2, Zuiderveld (1994) untuk CLAHE, serta buku Gonzalez & Woods *Digital Image Processing*. Jangan mengarang judul, DOI, atau penulis.
- **BAB III Perancangan dan Implementasi** (rubrik: metode/algoritma 5 poin, flowchart & perancangan 4 poin, hasil implementasi 3 poin)
  - 3.1 Arsitektur sistem + **flowchart** (`laporan/flowchart.png`, dibuat dengan Graphviz/matplotlib), mencakup kedua mode
  - 3.2 Input/dataset: sumber video, resolusi, durasi, lisensi
  - 3.3 Preprocessing: gambar hasil per tahap (original → resize → CLAHE → ROI) dari `images/`
  - 3.4 Tahapan metode: YOLO + ByteTrack, dan mode klasik (gambar mask sebelum/sesudah morfologi)
  - 3.5 Algoritma counting (pseudocode)
  - 3.6 Library & lingkungan (versi Python, OpenCV, Ultralytics, spesifikasi laptop)
  - 3.7 Antarmuka (screenshot) dan potongan kode penting beserta penjelasannya
- **BAB IV Hasil dan Pengujian** (rubrik: pengujian & analisis 4 poin)
  - Screenshot input/output tiap skenario
  - Tabel hasil: prediksi vs manual, akurasi, FPS untuk tiap skenario dan mode (diambil dari `hasil/evaluasi.csv`)
  - Analisis pengaruh CLAHE (skenario malam) dan pengaruh perubahan parameter (skenario 4)
  - Perbandingan mode YOLO vs Klasik
  - Analisis keberhasilan, **kondisi saat aplikasi gagal**, dan keterbatasan
- **BAB V Kesimpulan dan Saran** (1 poin): kesimpulan menjawab rumusan masalah dengan angka hasil uji; saran pengembangan.
- **Daftar Pustaka** (format APA)
- **Lampiran**: link video YouTube (placeholder `[LINK_VIDEO]`), link source code, **pernyataan penggunaan AI** (Claude dipakai untuk membantu pembuatan kode dan laporan; mahasiswa telah memahami, menguji, dan mampu memodifikasinya), serta sumber dataset dan model pretrained.

**Aturan laporan:**
- Hitungan manual di tabel BAB IV diisi oleh mahasiswa. Sediakan `hasil/hitungan_manual.json`, lalu laporan dibangun ulang setelah file itu diisi. Jika belum diisi, tulis placeholder yang jelas, jangan angka karangan.
- Bahasa Indonesia baku dan rapi (rubrik: sistematika, bahasa, format, referensi 2 poin).

## 13. Naskah Video Presentasi (bobot 25%)

Buat `laporan/naskah_video.md` untuk video 5–10 menit (direkam sendiri oleh mahasiswa, bukan live), dengan pembagian waktu:

| Menit | Isi (wajib menurut panduan) |
|-------|------------------------------|
| 0:00–0:30 | (1) Identitas: nama, NIM, judul project |
| 0:30–1:30 | (2) Latar belakang & tujuan |
| 1:30–3:00 | (3) Flowchart + penjelasan ≥ 3 teknik citra |
| 3:00–5:30 | (4) Demo program berjalan: input → proses (tampilkan jendela mask) → output |
| 5:30–7:00 | (5) Pengujian 3 skenario + tabel akurasi |
| 7:00–8:30 | (7) Penjelasan kode penting + **demo mengubah parameter secara live** (misalnya `min_contour_area`, `conf_threshold`) dan efeknya |
| 8:30–9:30 | (6) Keterbatasan & kesimpulan |

Sertakan juga: kalimat narasi per bagian, daftar yang harus tampil di layar, tips rekam (OBS, 1080p, mic jelas, font kode besar), dan **checklist unggah** (YouTube visibilitas **PUBLIK**, bukan Unlisted/Privat; tes buka di jendela incognito; link dicantumkan di laporan dan form).

Buat juga `laporan/persiapan_tanya_jawab.md`: jawaban singkat untuk 8 contoh pertanyaan ujian di panduan (bagian J), plus contoh "jika threshold/kernel/Canny/confidence diubah, apa yang terjadi" berdasarkan kode project ini.

## 14. Urutan Pengerjaan untuk Claude Code

1. Buat struktur folder, `requirements.txt`, `config.py`.
2. `preprocessing.py` → uji pada satu frame, simpan hasil tiap tahap ke `images/` (untuk BAB III).
3. `detection.py` (YOLO) + `counter.py` + `visualization.py` + `main.py` → uji dengan video siang.
4. Mode klasik: `ClassicVehicleDetector` + `tracker.py` → uji, simpan screenshot mask.
5. Output CSV, screenshot, simpan video, `evaluate.py`.
6. README, rapikan kode, hapus yang tidak terpakai.
7. Jalankan semua skenario uji dan simpan hasilnya ke `hasil/` dan `images/`.
8. Buat flowchart, lalu `build_report.py` → `Laporan_UAS_[NIM].docx`. Buka/cek hasilnya (gambar muncul, caption, daftar isi).
9. Buat `naskah_video.md` dan `persiapan_tanya_jawab.md`.
10. Cek akhir terhadap checklist di bagian 15.

## 15. Checklist Akhir (cocokkan dengan panduan dosen)

- [ ] ≥ 3 teknik citra terintegrasi dalam satu pipeline
- [ ] Input, proses, dan output terlihat; ≥ 3 skenario uji
- [ ] Laporan BAB I–V + Daftar Pustaka + lampiran pernyataan AI & sumber dataset/model
- [ ] Source code lengkap, README, requirements.txt, contoh input, hasil uji
- [ ] Naskah video mencakup ketujuh poin wajib
- [ ] Tidak ada angka karangan; placeholder `[NAMA]`, `[NIM]`, `[LINK_VIDEO]`, dan hitungan manual ditandai jelas

## 16. Yang Tetap Dikerjakan Mahasiswa

- Mengunduh video contoh dan mengisi identitas serta hitungan manual.
- Merekam dan mengunggah video presentasi secara **PUBLIK**.
- Mengumpulkan lewat Google Form sebelum **Sabtu, 12 Desember 2026**.
- **Memahami seluruh kode dan laporan.** Dosen dapat menunjuk baris kode, meminta perubahan parameter langsung, atau meminta demonstrasi ulang. Pakai `persiapan_tanya_jawab.md` untuk latihan.
