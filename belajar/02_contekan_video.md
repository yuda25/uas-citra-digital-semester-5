# Contekan Rekam Video (5–10 menit)

Taruh di layar kedua atau cetak. Isinya **kata kunci**, bukan naskah untuk dibaca. Narasi lengkap ada di [laporan/naskah_video.md](../laporan/naskah_video.md).

---

## Sebelum tekan Record

- [ ] `hasil/hitungan_manual.json` sudah diisi → `python src/evaluate.py --manual-file hasil/hitungan_manual.json` → `python laporan/build_report.py`
- [ ] Terminal: `venv\Scripts\activate` (muncul `(venv)`)
- [ ] Jalankan YOLO sekali dulu (pemanasan, run pertama lambat)
- [ ] Font terminal & VS Code besar (16–18). Notifikasi mati. Aplikasi lain ditutup
- [ ] Tab siap: flowchart, prep_tahapan, klasik_tahapan, laporan BAB IV, VS Code (`counter.py`, `detection.py`, `config.py`)
- [ ] OBS: 1080p, 30 fps, mic dites

**Tombol:** `p` pause · `s` screenshot · `q` keluar

---

## ⏱ 0:00–0:30 · IDENTITAS

**Layar:** cover laporan

- Salam
- **Kusuma Yuda Mubarok · 241011402348 · 05TPLE004**
- Judul: *Aplikasi Penghitung Kendaraan pada Video Lalu Lintas Menggunakan YOLOv8, ByteTrack, dan Background Subtraction*
- Dosen: **Bapak Hardiansyah**

---

## ⏱ 0:30–1:30 · LATAR BELAKANG & TUJUAN

**Layar:** BAB I laporan

- Kemacetan → butuh **data jumlah kendaraan** (jenis, arah)
- Hitung manual = **lambat, mahal, rawan salah**; rekaman CCTV belum diolah jadi angka
- Solusi: aplikasi Python, input **file video**, hitung **otomatis per jenis & per arah**, cukup **CPU laptop**
- **Dua mode:** klasik (background subtraction) & YOLO (deep learning)
- Tujuan: ① pipeline terintegrasi ② ukur akurasi & FPS di 3 kondisi ③ pengaruh CLAHE & parameter ④ bandingkan dua mode

---

## ⏱ 1:30–3:00 · FLOWCHART + TEKNIK CITRA

**Layar:** [laporan/flowchart.png](../laporan/flowchart.png) → [images/prep_tahapan.png](../images/prep_tahapan.png) → [images/klasik_tahapan.png](../images/klasik_tahapan.png)

**Bagian sama (dua mode):**
1. **Resize** → 960 px (lebih ringan)
2. **CLAHE** → BGR ke **LAB**, ratakan histogram di kanal **L** saja (warna tidak rusak), untuk video gelap
3. **ROI** → mask poligon, tutup langit/pohon

**Cabang KLASIK** — *"ingat jalan kosong, yang beda = kendaraan"*
4. **Grayscale** → 5. **Gaussian blur** 5×5 (buang noise)
6. **MOG2** → putih = gerak, abu (127) = bayangan
7. **Threshold 200** → buang bayangan
8. **Morfologi:** opening (buang bintik) · closing (tutup lubang kaca) · dilasi (satukan)
9. **Contour** → buang yang < **800 px**
10. **Centroid tracker** → ID dari titik tengah terdekat

**Cabang YOLO** — *"kenal bentuk kendaraan"*
- **YOLOv8n** pretrained COCO → mobil, motor, bus, truk
- **ByteTrack** → ID konsisten antar frame

**Bagian sama lagi:**
- **Counting:** titik tengah **pindah sisi garis** → dicek pakai **cross product** → tiap ID dihitung **sekali**

---

## ⏱ 3:00–5:30 · DEMO PROGRAM

**Layar:** terminal + jendela program

```
python src/main.py --source dataset/siang.mp4 --mode yolo --line-pos 0.8 --roi "0,0.55;1,0.55;1,1;0,1"
```

Tunjukkan & sebut:
- [ ] Kotak **warna per jenis**, label **#ID · jenis · confidence**
- [ ] **Garis merah** → **kedip hijau** saat ada yang lewat
- [ ] **Panel** kiri atas: masuk/keluar per jenis, TOTAL, FPS
- [ ] Terminal: log `ID xx mobil masuk`
- [ ] Tekan **p** saat mobil di garis → tunjuk ID → **p** lagi
- [ ] Tekan **s** → "Screenshot disimpan"

```
python src/main.py --source dataset/siang.mp4 --mode classic --line-pos 0.8 --roi "0,0.55;1,0.55;1,1;0,1"
```

- [ ] Ada **2 jendela**: video + **foreground mask**
- [ ] Pause → *"mobil = blob putih"*; tunjuk **mobil hitam yang tidak muncul** di mask
- [ ] Tutup (**q**) → buka folder `hasil/`: `video_siang_yolo.mp4` (putar sebentar), `event_siang_yolo.csv`, `ringkasan_siang_yolo.csv`

---

## ⏱ 5:30–7:00 · PENGUJIAN 3 SKENARIO

**Layar:** laporan BAB IV Tabel 4.1 & 4.3 → [images/perbandingan_clahe.png](../images/perbandingan_clahe.png) → [images/grafik_mode.png](../images/grafik_mode.png)

| Skenario | YOLO | Klasik | Manual | Akurasi YOLO |
|----------|------|--------|--------|--------------|
| Siang | **28** | **14** | ___ | ___ % |
| Malam | **70** (CLAHE **63**) | **7** | ___ | ___ % / ___ % |
| Macet | **5** (1 salah arah) | **0** | ___ | ___ % |

*(isi titik-titik setelah hitung manual)*

Kalimat kunci:
- **Siang:** klasik setengahnya → **mobil hitam ≈ warna aspal**
- **Malam:** CLAHE terangkan **26 → 42**, tapi hitungan YOLO **70 → 63** → *CLAHE bukan obat ajaib; ikut perkuat silau lampu*. Klasik **7** → *hanya lampu yang tertangkap*
- **Macet:** klasik **0** → *mobil diam dianggap latar*. YOLO 1 salah arah → *oklusi, kotak goyang*
- **FPS:** YOLO ±**13–25**, klasik ±**30–120** → YOLO tetap **> 8 FPS**

---

## ⏱ 7:00–8:30 · KODE + UBAH PARAMETER LIVE

**Layar:** VS Code → terminal

**1. [counter.py](../src/counter.py) → `cross_product_sign` & `update`**
- *"Tanda cross product = sisi garis. Tanda berubah = melintas. ID masuk `counted_ids` → tidak dihitung dua kali."*

**2. [detection.py](../src/detection.py) → `extract_foreground_mask`**
- *"Grayscale, blur, MOG2, threshold, opening, closing, dilasi. Semua angkanya dari `config.py`."*

**3. Live: luas contour** (default 800 = **14**)
```
python src/main.py --source dataset/siang.mp4 --mode classic --line-pos 0.8 --roi "0,0.55;1,0.55;1,1;0,1" --min-area 3000
```
→ mobil kecil tak berkotak, total **4**. *"Diturunkan ke 300 → 18, tapi noise berisiko ikut."*

**4. Live: kernel morfologi** (opsional)
```
python src/main.py --source dataset/siang.mp4 --mode classic --line-pos 0.8 --roi "0,0.55;1,0.55;1,1;0,1" --morph-kernel 15
```
→ di mask, blob **menyatu** → total **7**

**5. Live: confidence YOLO**
```
python src/main.py --source dataset/siang.mp4 --mode yolo --line-pos 0.8 --roi "0,0.55;1,0.55;1,1;0,1" --conf 0.6
```
→ kendaraan jauh hilang, total **27** (1 truk hilang)

---

## ⏱ 8:30–9:30 · KETERBATASAN & KESIMPULAN

**Layar:** BAB IV.5 & BAB V

Keterbatasan:
- Klasik gagal: **mobil gelap · malam · macet**
- YOLO: **oklusi** → salah arah / ID ganti → bisa hitung ganda
- Kamera harus **statis**; garis & ROI diatur **manual** per video

Kesimpulan:
- Pipeline **resize → CLAHE → ROI → deteksi → tracking → counting** berhasil, jalan di **CPU**
- **YOLO lebih akurat** (akurasi ___ %), **klasik lebih cepat** tapi peka cahaya & parameter
- Parameter paling berpengaruh di klasik: **luas contour minimum**

Penutup: terima kasih + salam

---

## Kalau ditanya / lupa (jawaban 1 kalimat)

| Pertanyaan | Jawaban singkat |
|------------|-----------------|
| Kenapa 2 mode? | Klasik menunjukkan teknik citra yang parameternya bisa diubah; YOLO sebagai pembanding modern yang lebih akurat |
| Kenapa CLAHE di LAB? | Supaya hanya kecerahan (L) yang diubah, warna tidak bergeser |
| Kenapa threshold 200? | MOG2 memberi bayangan nilai 127; ambang 200 membuangnya |
| Opening vs closing? | Opening = erosi→dilasi, buang bintik; closing = dilasi→erosi, tutup lubang |
| Kenapa ada `min_area`? | Membuang blob kecil (noise) agar tidak dihitung |
| Cara cegah hitung ganda? | Tracking memberi ID, ID yang sudah dihitung disimpan di `counted_ids` |
| Masuk/keluar ditentukan gimana? | Tanda cross product: pindah ke sisi positif = masuk (bawah garis) |
| Kenapa YOLOv8n? | Varian terkecil, cukup cepat di CPU tanpa GPU |
| ByteTrack vs centroid? | ByteTrack prediksi posisi (Kalman) + IoU, tahan oklusi; centroid cuma titik terdekat |
| Kenapa 30 frame awal tak dihitung? | MOG2 belum kenal latar, hampir semua dianggap objek |
| Kenapa garis siang di 0,8? | Di 0,6 garis dekat cakrawala, mobil terlalu kecil |
| Rumus akurasi? | 1 − \|prediksi − manual\| / manual |
| Pakai Canny? | Tidak; tepi muncul di semua benda (marka, pagar), MOG2 langsung memberi objek bergerak |

---

## Kalau ada masalah saat rekam

| Masalah | Solusi |
|---------|--------|
| `python` tidak dikenal / modul tidak ada | Lupa `venv\Scripts\activate` |
| Jendela tidak muncul | Cek taskbar; jangan pakai `--no-show` |
| Video terlalu cepat (mode klasik) | Normal (FPS tinggi). Pakai **p** untuk pause saat menjelaskan |
| Salah ngomong | Diam 2 detik, ulangi kalimatnya, potong saat edit |

---

## Setelah rekam

- [ ] Durasi **5–10 menit**
- [ ] YouTube → visibilitas **PUBLIK** (bukan Unlisted/Private)
- [ ] Deskripsi: identitas + atribusi video (A40 – Kathinka Engels CC BY 3.0; Cars driving at night CC BY 3.0; Mixkit #3304)
- [ ] Tes link di **incognito**
- [ ] Isi `VIDEO_LINK` di `laporan/build_report.py` → `python laporan/build_report.py`
- [ ] Kirim Google Form sebelum **Sabtu 12 Des 2026**
