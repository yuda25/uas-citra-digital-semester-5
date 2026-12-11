# Persiapan Tanya Jawab Ujian

Bahan latihan untuk sesi tanya jawab dan permintaan modifikasi langsung oleh dosen. Angka diambil dari hasil uji di `hasil/` (8 Desember 2026).

> **Catatan:** dokumen panduan dosen (bagian J) tidak tersedia saat file ini dibuat. Delapan pertanyaan di bawah disusun dari jenis pertanyaan yang lazim di ujian Pengolahan Citra Digital. Cocokkan dengan daftar pertanyaan di panduan, lalu tambahkan jawaban untuk pertanyaan yang belum tercakup.

---

## A. Delapan pertanyaan utama

### 1. Jelaskan alur program Anda dari input sampai output.

Video dibaca frame demi frame (`main.py`). Setiap frame di-resize ke lebar 960, diberi CLAHE bila `--clahe`, lalu di-mask ROI (`preprocessing.py`). Frame masuk ke detektor (`detection.py`): YOLOv8n + ByteTrack, atau pipeline klasik grayscale → blur → MOG2 → threshold → morfologi → contour → centroid tracker. Kedua detektor mengembalikan `Detection(track_id, class_name, confidence, bbox)`. `LineCounter` (`counter.py`) menghitung kendaraan yang titik tengahnya melintasi garis. `visualization.py` menggambar anotasi. Outputnya video beranotasi, CSV event, CSV ringkasan, dan info JSON di `hasil/`.

### 2. Teknik pengolahan citra apa saja yang dipakai, dan di baris mana?

| Teknik | Lokasi |
|--------|--------|
| Resize (INTER_AREA) | `preprocessing.py` → `resize_frame` |
| Konversi ruang warna BGR→LAB dan BGR→Gray | `apply_clahe`, `to_grayscale` |
| CLAHE | `apply_clahe` (kanal L) |
| ROI masking | `build_roi_mask`, `apply_roi_mask` |
| Gaussian blur | `apply_gaussian_blur` |
| Background subtraction MOG2 | `ClassicVehicleDetector.__init__` dan `extract_foreground_mask` |
| Thresholding | `extract_foreground_mask` (`cv2.threshold`) |
| Morfologi opening, closing, dilasi | `extract_foreground_mask` |
| Contour + filter luas | `find_vehicle_boxes` |
| Object detection YOLOv8 | `YoloVehicleDetector.detect` |
| Object tracking | ByteTrack (`model.track`) dan `tracker.py` |

Teknik-teknik ini terintegrasi dalam satu pipeline: keluaran satu tahap menjadi masukan tahap berikutnya.

### 3. Mengapa CLAHE diterapkan di ruang warna LAB, bukan langsung di RGB?

CLAHE bekerja pada satu kanal intensitas. Jika diterapkan terpisah pada R, G, dan B, rasio antarkanal berubah sehingga warna bergeser. LAB memisahkan kecerahan (L) dari warna (a, b), jadi hanya L yang diratakan dan warna tetap. Clip limit membatasi penguatan kontras agar noise di area gelap tidak meledak, seperti yang terjadi pada histogram equalization biasa.

### 4. Bagaimana program memastikan satu kendaraan tidak dihitung dua kali?

Dua lapis. Pertama, tracking memberi ID yang sama untuk kendaraan yang sama di setiap frame. Kedua, `LineCounter` menyimpan `counted_ids`; ID yang sudah ada di himpunan itu dilewati (`counter.py`, `update`). Hitungan ganda masih mungkin bila tracker mengganti ID (ID switch), misalnya saat oklusi. Itu dibahas di BAB IV sebagai keterbatasan.

### 5. Bagaimana cara kerja cross product untuk menentukan kendaraan melintas dan arahnya?

Untuk garis A→B dan titik P: `c = (Bx−Ax)(Py−Ay) − (By−Ay)(Px−Ax)`. Tandanya menunjukkan sisi garis. Jika tanda titik tengah frame sebelumnya berbeda dengan frame sekarang, dan lintasannya memotong ruas AB (`segments_intersect`), kendaraan melintas. Pindah ke sisi positif = "masuk", yaitu sisi kanan garis bila dilihat dari A ke B. Untuk garis horizontal kiri→kanan itu berarti bergerak ke bawah (mendekati kamera).

### 6. Apa perbedaan mode YOLO dan mode klasik? Mana yang lebih baik?

YOLO mengenali bentuk kendaraan dari fitur yang dipelajari CNN, sehingga bisa membedakan jenis dan tetap mendeteksi kendaraan gelap, malam hari, atau yang diam. Mode klasik hanya mendeteksi perubahan piksel terhadap latar: cepat dan tanpa model, tetapi gagal bila kontras rendah atau kendaraan berhenti.

Hasil uji (total YOLO / klasik): siang 28 / 14, malam 70 / 7, padat 5 / 0. FPS YOLO sekitar 13–25, klasik sekitar 30–120. Untuk akurasi, YOLO lebih baik; mode klasik hanya layak di kondisi terang dengan kendaraan yang kontras terhadap aspal.

### 7. Kapan aplikasi Anda gagal?

- Mode klasik: mobil gelap di siang hari, seluruh video malam (hanya lampu yang tersegmentasi), dan macet (kendaraan diam terserap ke latar MOG2).
- Mode YOLO: oklusi saat macet. Kotak kendaraan yang tertutup sebagian tidak stabil, sehingga 1 dari 5 hitungan di video padat tercatat ke arah yang salah.
- Garis hitung di dekat cakrawala: kendaraan terlalu kecil untuk terdeteksi.
- Kamera bergerak/zoom: garis ikut bergeser terhadap jalan dan menghasilkan hitungan palsu. Satu video kandidat dibuang karena ini.

### 8. Bagaimana cara menghitung akurasi? Berapa hasilnya?

`akurasi = 1 − |prediksi − manual| / manual`, dihitung oleh `src/evaluate.py` per kelas dan total, disimpan ke `hasil/evaluasi.csv`. Hitungan manual dilakukan sendiri dengan menonton video dan menghitung kendaraan yang melewati garis yang sama. Hasil: siang **[isi]%**, malam **[isi]%**, padat **[isi]%** (mode YOLO).

---

## B. "Jika parameter X diubah, apa yang terjadi?"

Semua parameter ada di `src/config.py` dan bisa diubah lewat CLI. Kolom "Hasil uji" diambil dari run sebenarnya pada `dataset/siang.mp4` (default mode klasik = 14, YOLO = 28).

| Parameter (CLI) | Jika dinaikkan | Jika diturunkan | Hasil uji |
|-----------------|----------------|-----------------|-----------|
| `binary_threshold` (`--bin-thresh`, 200) | Pada 255 tidak ada piksel yang lolos, karena foreground MOG2 bernilai 255 dan `THRESH_BINARY` memakai perbandingan `>` | Di bawah 127 bayangan (127) ikut menjadi objek; blob membesar, kendaraan bisa menyatu dengan bayangannya | belum diuji, bisa didemokan |
| `blur_kernel` (`--blur`, 5) | Noise turun, tetapi tepi kabur dan objek berdekatan menyatu | Noise (daun, kompresi) lebih banyak lolos ke mask | 3: 14, 11: 14, 21: **10** |
| `morph_kernel` (`--morph-kernel`, 5) | Opening menghapus mobil kecil, closing/dilasi menggabungkan mobil berdekatan | Lubang di badan mobil tidak tertutup, satu mobil bisa pecah jadi dua blob | 3: **16**, 9: 13, 15: **7** |
| `morph_iterations` (`--morph-iter`, 2) | Efek closing lebih kuat; blob makin menyatu | Blob lebih terpecah | belum diuji |
| `min_contour_area` (`--min-area`, 800) | Mobil kecil/jauh terbuang | Noise dan potongan blob ikut terhitung | 300: **18**, 1600: **5**, 3000: **4** |
| `mog2_var_threshold` (`--mog2-var`, 50) | Kurang sensitif; bagian mobil yang kontrasnya rendah hilang | Lebih sensitif; noise ikut menjadi foreground | 16: 13, 100: 12 |
| `mog2_history` (`--mog2-history`, 500) | Latar beradaptasi lambat; perubahan cahaya lama hilang | Kendaraan yang berhenti cepat terserap menjadi latar | belum diuji |
| `max_distance` (`--max-distance`, 60) | Objek berbeda bisa tertukar ID | Kendaraan cepat kehilangan ID dan mendapat ID baru (berpotensi hitung ganda) | belum diuji |
| `conf_threshold` (`--conf`, 0,35) | Deteksi palsu berkurang, kendaraan jauh/samar hilang | Lebih banyak kotak, termasuk deteksi palsu | 0,2: 28, 0,6: **27** (1 truk hilang) |
| `imgsz` (`--imgsz`, 640) | Lebih lambat, objek kecil lebih terdeteksi | Lebih cepat, objek kecil hilang | 416: **26**, FPS naik |
| `clahe_clip_limit` (`--clahe-clip`, 2,0) | Kontras area gelap naik, noise dan silau ikut naik | Efek CLAHE makin lemah | malam YOLO: tanpa CLAHE 70, dengan CLAHE 63 |
| `line_pos` (`--line-pos`, 0,6) | Garis lebih ke bawah (dekat kamera, kendaraan besar) | Garis mendekati cakrawala, kendaraan kecil sulit terdeteksi | uji awal tanpa ROI: 0,6 → 5; 0,8 → 27 |
| `skip_frames` (`--skip-frames`, 0) | Lebih cepat; jika terlalu besar kendaraan cepat "melompati" garis dan ID mudah berganti | – | 1: **27**, FPS naik |

### Tentang Canny

Project ini **tidak memakai** deteksi tepi Canny; segmentasi mode klasik memakai MOG2 + threshold + morfologi. Jika dosen bertanya "apa yang terjadi jika threshold Canny diubah", jawab secara konsep dan tawarkan alasannya:

- Canny memakai dua ambang (hysteresis). Piksel dengan gradien di atas `threshold2` pasti tepi; di antara `threshold1` dan `threshold2` hanya diterima bila tersambung ke tepi kuat; di bawah `threshold1` dibuang.
- Ambang dinaikkan: tepi lebih sedikit, garis tepi kendaraan bisa terputus. Ambang diturunkan: tepi bertambah, termasuk tekstur aspal, marka jalan, dan noise.
- Alasan tidak memakai Canny: tepi muncul di semua objek, termasuk marka jalan dan pagar yang diam, sehingga tidak bisa langsung memisahkan kendaraan bergerak. MOG2 langsung memberi mask objek bergerak.
- Jika diminta mencoba: di `extract_foreground_mask` dapat ditambahkan `edges = cv2.Canny(blurred_frame, 50, 150)` lalu ditampilkan dengan `cv2.imshow`, tanpa dipakai untuk counting.

---

## C. Pertanyaan tambahan yang mungkin muncul

**Mengapa memakai YOLOv8n, bukan versi yang lebih besar?** Laptop tidak memiliki GPU NVIDIA. YOLOv8n (±3,2 juta parameter) adalah varian terkecil, sehingga cukup cepat di CPU (13–25 FPS) dan memenuhi target ≥ 8 FPS.

**Kenapa threshold 200 setelah MOG2?** Dengan `detectShadows=True`, MOG2 memberi nilai 0 (latar), 127 (bayangan), dan 255 (foreground). Ambang 200 mempertahankan 255 dan membuang 127.

**Kenapa opening hanya 1 iterasi?** Pada uji awal, opening 2 iterasi menggerus mask mobil kecil yang sudah terpecah sehingga hilang. Satu iterasi cukup untuk membuang bintik noise; iterasi tambahan dipakai di closing untuk menyatukan blob.

**Kenapa 30 frame pertama tidak dihitung di mode klasik?** MOG2 belum punya model latar yang stabil di awal video, sehingga hampir seluruh frame dianggap foreground (`warmup_frames` di `config.py`).

**Kenapa garis video siang di 0,8, bukan default 0,6?** Pada 0,6 garis berada di dekat cakrawala, tempat kendaraan masih sangat kecil; pada uji awal (tanpa ROI) hanya 5 kendaraan terhitung, sedangkan pada 0,8 terhitung 27. Kendaraan di dekat kamera cukup besar untuk dideteksi stabil.

**Apa beda ByteTrack dan centroid tracker?** ByteTrack memprediksi posisi dengan Kalman filter, mencocokkan berdasarkan IoU dengan algoritma Hungarian, dan ikut memakai deteksi berconfidence rendah sehingga tahan oklusi. Centroid tracker hanya mencocokkan titik tengah terdekat (jarak Euclidean, greedy), sederhana tetapi mudah tertukar ketika objek berdekatan.

**Kenapa hasil FPS berbeda-beda padahal videonya sama?** FPS dipengaruhi mode daya dan beban laptop. Hasil hitungan tetap sama (tiga kali ulang = 28), tetapi FPS YOLO berkisar 12,9–22,4.

**Bagaimana jika video dari kamera yang bergerak?** Garis hitung dan model latar MOG2 diasumsikan statis. Kamera bergerak membuat seluruh frame tampak berubah, sehingga hitungan menjadi salah. Solusinya stabilisasi video atau garis hitung yang mengikuti fitur jalan; di luar cakupan project ini.

---

## D. Latihan modifikasi langsung

Latih sampai lancar tanpa melihat catatan:

1. Ubah `min_contour_area` ke 3000 lewat CLI, lalu lewat `config.py`, dan jelaskan perubahannya.
2. Pindahkan garis hitung: `--line-pos 0.5`, lalu garis miring `--line "0,0.7;1,0.9"`.
3. Balik arah hitung: tukar urutan titik `--line "1,0.8;0,0.8"`. Masuk dan keluar akan tertukar.
4. Aktifkan CLAHE dengan clip limit lebih tinggi: `--clahe --clahe-clip 4`.
5. Ubah warna kotak kelas mobil di `visualization.py` (`CLASS_COLORS`, format BGR).
6. Hanya hitung mobil: ubah `COCO_VEHICLE_CLASSES` di `config.py` menjadi `{2: "mobil"}`.
7. Tampilkan mask sebelum morfologi: di `main.py` ganti `detector.stage_images["final"]` menjadi `detector.stage_images["threshold"]`.
8. Jalankan `evaluate.py` dengan hitungan manual baru dan jelaskan rumus akurasinya.
