# Penghitung Kendaraan Berbasis Pengolahan Citra

Project UAS Pengolahan Citra Digital – Teknik Informatika S-1, Universitas Pamulang.
Kusuma Yuda Mubarok · NIM 241011402348 · Kelas 05TPLE004 · Dosen: Hardiansyah, S.Kom., M.M., M.Kom.

Aplikasi desktop Python yang menghitung kendaraan (mobil, motor, bus, truk) dari file video lalu lintas. Setiap kendaraan dideteksi, diberi ID unik (tracking), lalu dihitung satu kali ketika titik tengahnya melintasi garis virtual. Hasil hitungan dipisah per jenis dan per arah (masuk/keluar).

## Fitur

- **Dua mode deteksi**
  - `yolo` (default): YOLOv8n pretrained COCO + tracking ByteTrack.
  - `classic`: grayscale → Gaussian blur → background subtraction MOG2 → threshold → morfologi (opening, closing, dilasi) → contour → centroid tracker buatan sendiri. Semua parameternya bisa diubah dari CLI.
- **Preprocessing**: resize, CLAHE pada kanal L ruang warna LAB (untuk video gelap), masking ROI poligon.
- **Counting** dengan tanda cross product: per kelas, per arah, setiap ID hanya dihitung sekali. Garis horizontal (`--line-pos`) atau garis bebas (`--line`).
- **Visualisasi**: bounding box, ID, label, confidence, garis hitung (berkedip hijau saat ada yang melintas), panel jumlah, FPS. Mode klasik menampilkan jendela tambahan berisi foreground mask setelah morfologi.
- **Output**: video beranotasi, CSV event, CSV ringkasan, info run (JSON), screenshot.
- **Evaluasi**: `src/evaluate.py` menghitung akurasi terhadap hitungan manual.

## Instalasi

Butuh Python 3.10 atau lebih baru (diuji dengan Python 3.11.9 di Windows 11, CPU saja).

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux/macOS
pip install -r requirements.txt
```

Model `yolov8n.pt` diunduh otomatis ke `models/` saat mode YOLO pertama kali dijalankan (butuh internet sekali).

## Cara Menjalankan

```bash
# Skenario 1 – siang, mode YOLO, simpan video hasil
python src/main.py --source dataset/siang.mp4 --mode yolo --line-pos 0.8 --save

# Skenario 2 – malam, YOLO dengan CLAHE
python src/main.py --source dataset/malam.mp4 --mode yolo --clahe --save

# Mode klasik (muncul jendela foreground mask)
python src/main.py --source dataset/siang.mp4 --mode classic --line-pos 0.8 --save

# Mengubah parameter mode klasik secara langsung
python src/main.py --source dataset/siang.mp4 --mode classic --line-pos 0.8 --min-area 1600 --morph-kernel 9

# Garis hitung vertikal (kendaraan bergerak horizontal)
python src/main.py --source dataset/padat.mp4 --line "0.5,1;0.5,0.55"

# Webcam
python src/main.py --source 0

# Evaluasi akurasi (total saja atau per kelas)
python src/evaluate.py --pred hasil/ringkasan_siang_yolo.csv --manual 42
python src/evaluate.py --pred hasil/ringkasan_siang_yolo.csv --manual "mobil=30,truk=4,bus=0,motor=0"
python src/evaluate.py --manual-file hasil/hitungan_manual.json
```

Nama file output mengikuti nama run: `<video>_<mode>[_clahe]`, misalnya `hasil/ringkasan_siang_yolo.csv`. Gunakan `--name` untuk nama lain.

### Tombol keyboard (saat jendela aktif)

| Tombol | Fungsi |
|--------|--------|
| `q` | keluar |
| `p` | pause / lanjut |
| `s` | simpan screenshot ke `images/` |

### Argumen CLI

Semua default ada di [src/config.py](src/config.py), lengkap dengan komentar efek tiap parameter.

| Argumen | Default | Keterangan |
|---------|---------|------------|
| `--source` | (wajib) | path video atau indeks webcam (`0`) |
| `--mode` | `yolo` | `yolo` atau `classic` |
| `--save` | mati | simpan video beranotasi ke `hasil/` |
| `--no-show` | mati | tanpa jendela (headless) |
| `--name` | otomatis | nama run untuk file output |
| `--skip-frames` | 0 | proses 1 dari setiap N+1 frame (mempercepat) |
| `--width` | 960 | lebar frame setelah resize |
| `--clahe` | mati | aktifkan CLAHE |
| `--clahe-clip` / `--clahe-tile` | 2.0 / 8 | clip limit dan jumlah petak CLAHE |
| `--roi` | seluruh frame | poligon ROI relatif, mis. `"0,0.55;1,0.55;1,1;0,1"` |
| `--model` | `models/yolov8n.pt` | file bobot YOLO |
| `--conf` | 0.35 | ambang confidence YOLO |
| `--imgsz` | 640 | ukuran input YOLO (416/480 lebih cepat) |
| `--blur` | 5 | ukuran kernel Gaussian blur (ganjil) |
| `--mog2-history` / `--mog2-var` | 500 / 50 | history dan varThreshold MOG2 |
| `--bin-thresh` | 200 | ambang biner (membuang bayangan bernilai 127) |
| `--morph-kernel` / `--morph-iter` | 5 / 2 | ukuran kernel morfologi dan iterasi closing |
| `--min-area` | 800 | luas contour minimum (piksel) |
| `--max-distance` / `--max-disappeared` | 60 / 15 | parameter centroid tracker |
| `--line-pos` | 0.6 | posisi garis horizontal (rasio tinggi frame) |
| `--line` | – | garis custom `"x1,y1;x2,y2"` (relatif 0–1) |

**Arah hitung**: "masuk" = objek pindah ke sisi kanan garis bila dilihat dari titik awal ke titik akhir garis. Untuk garis horizontal default (kiri → kanan) artinya bergerak ke bawah/mendekati kamera. Tukar urutan titik `--line` untuk membalik arah.

## Struktur Folder

```
dataset/   video input + SUMBER.md (link & lisensi)
images/    gambar untuk laporan & screenshot
models/    yolov8n.pt
laporan/   laporan .docx, build_report.py, build_figures.py, flowchart, naskah video, persiapan tanya jawab
src/       source code aplikasi
hasil/     video hasil, CSV event & ringkasan, info run, evaluasi, hitungan_manual.json
```

| File | Isi |
|------|-----|
| `src/main.py` | entry point, argparse, loop video, kontrol keyboard |
| `src/config.py` | dataclass berisi semua parameter |
| `src/preprocessing.py` | resize, CLAHE, ROI, grayscale, blur |
| `src/detection.py` | `Detection`, `YoloVehicleDetector`, `ClassicVehicleDetector` |
| `src/tracker.py` | `CentroidTracker` untuk mode klasik |
| `src/counter.py` | `LineCounter` (perpotongan garis, cross product) |
| `src/visualization.py` | menggambar box, garis, ROI, panel |
| `src/utils.py` | FPS, CSV/JSON, helper path |
| `src/evaluate.py` | akurasi vs hitungan manual |

## Input dan Output

- **Input**: file video lalu lintas dari kamera statis (`.mp4`, atau format lain yang bisa dibaca OpenCV) atau webcam.
- **Output** di `hasil/`:
  - `video_<run>.mp4` – video beranotasi (dengan `--save`)
  - `event_<run>.csv` – satu baris per kendaraan yang melintas: `timestamp, frame, track_id, kelas, arah`
  - `ringkasan_<run>.csv` – jumlah per kelas: `kelas, masuk, keluar, total`
  - `info_<run>.json` – jumlah frame, rata-rata FPS, dan seluruh parameter yang dipakai
  - `evaluasi.csv` – hasil `evaluate.py`

## Reproduksi Hasil Uji

Perintah yang dipakai untuk semua skenario di laporan (jalankan dari folder project):

```bash
# Skenario 1 – siang
python src/main.py --source dataset/siang.mp4 --line-pos 0.8 --roi "0,0.55;1,0.55;1,1;0,1" --mode yolo --save --no-show --name siang_yolo
python src/main.py --source dataset/siang.mp4 --line-pos 0.8 --roi "0,0.55;1,0.55;1,1;0,1" --mode classic --save --no-show --name siang_classic
# Skenario 2 – malam, tanpa vs dengan CLAHE
python src/main.py --source dataset/malam.mp4 --line-pos 0.6 --roi "0,0.3;1,0.3;1,1;0,1" --mode yolo --save --no-show --name malam_yolo
python src/main.py --source dataset/malam.mp4 --line-pos 0.6 --roi "0,0.3;1,0.3;1,1;0,1" --mode yolo --clahe --save --no-show --name malam_yolo_clahe
python src/main.py --source dataset/malam.mp4 --line-pos 0.6 --roi "0,0.3;1,0.3;1,1;0,1" --mode classic --save --no-show --name malam_classic
python src/main.py --source dataset/malam.mp4 --line-pos 0.6 --roi "0,0.3;1,0.3;1,1;0,1" --mode classic --clahe --save --no-show --name malam_classic_clahe
# Skenario 3 – padat/macet
python src/main.py --source dataset/padat.mp4 --line "0.5,1;0.5,0.55" --mode yolo --save --no-show --name padat_yolo
python src/main.py --source dataset/padat.mp4 --line "0.5,1;0.5,0.55" --mode classic --save --no-show --name padat_classic
# Skenario 4 – variasi parameter mode klasik (contoh; ulangi untuk nilai lain)
python src/main.py --source dataset/siang.mp4 --line-pos 0.8 --roi "0,0.55;1,0.55;1,1;0,1" --mode classic --min-area 300 --no-show --name siang_classic_area300
#   ... --morph-kernel 3|9|15  (siang_classic_morph<k>), --blur 3|11|21 (siang_classic_blur<k>), --mog2-var 16|100 (siang_classic_var<v>)
# Variasi YOLO: --conf 0.2|0.6 (siang_yolo_conf<c>), --imgsz 416 (siang_yolo_imgsz416), --skip-frames 1 (siang_yolo_skip1)

# Setelah mengisi hasil/hitungan_manual.json:
python src/evaluate.py --manual-file hasil/hitungan_manual.json
python laporan/build_figures.py
python laporan/build_report.py
```

## Sumber Video dan Model

Rincian lengkap ada di [dataset/SUMBER.md](dataset/SUMBER.md).

- `siang.mp4` – "Motorway A40 - on bridge above the traffic", Kathinka Engels, Wikimedia Commons, CC BY 3.0.
- `malam.mp4` – "Cars driving at night" (dipotong detik 20–50), Wikimedia Commons, CC BY 3.0.
- `padat.mp4` – "Traffic jam on a highway in a pine forest", Mixkit #3304, Mixkit Free License.
- `models/yolov8n.pt` – Ultralytics YOLOv8n pretrained COCO (AGPL-3.0).

## Pernyataan Penggunaan AI dan Library Pihak Ketiga

- **Bantuan AI**: Claude (Anthropic) dipakai untuk membantu menulis kode, menyusun laporan, dan naskah presentasi. Seluruh kode telah saya baca, jalankan, uji pada tiga skenario, dan saya pahami sehingga dapat menjelaskan serta memodifikasinya.
- **Library**: OpenCV (pengolahan citra, MOG2, morfologi, contour, I/O video), NumPy (operasi array), Ultralytics (YOLOv8 dan ByteTrack), PyTorch (dipasang oleh Ultralytics), lap (linear assignment untuk ByteTrack), python-docx dan Matplotlib (pembuatan laporan dan grafik).
- Centroid tracker, penghitung garis (cross product), pipeline klasik, dan visualisasi ditulis sendiri untuk project ini.
