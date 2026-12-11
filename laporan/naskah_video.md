# Naskah Video Presentasi – UAS Pengolahan Citra Digital

**Judul:** Aplikasi Penghitung Kendaraan pada Video Lalu Lintas Menggunakan YOLOv8, ByteTrack, dan Background Subtraction
**Durasi target:** ±9 menit 30 detik (batas 5–10 menit). Video direkam sendiri, bukan live.

Angka di naskah ini diambil dari hasil uji di `hasil/` (8 Desember 2026). Jika pengujian diulang atau hitungan manual sudah diisi, sesuaikan angka yang ditandai **tebal**.

---

## Persiapan sebelum merekam

- [ ] Isi `hasil/hitungan_manual.json`, jalankan `python src/evaluate.py --manual-file hasil/hitungan_manual.json`, lalu `python laporan/build_report.py`. Tabel akurasi di video harus sudah terisi.
- [ ] Aktifkan venv: `venv\Scripts\activate`. Jalankan satu kali mode YOLO sebelum merekam agar model sudah termuat (run pertama lebih lambat).
- [ ] Buka di tab/jendela terpisah: `laporan/flowchart.png`, `images/prep_tahapan.png`, `images/klasik_tahapan.png`, `images/grafik_parameter.png`, `images/grafik_mode.png`, laporan BAB IV (Tabel 4.1), dan VS Code dengan `src/counter.py`, `src/detection.py`, `src/config.py`.
- [ ] Perbesar font terminal dan VS Code (minimal 16–18 pt) agar terbaca di 1080p.
- [ ] Tutup notifikasi (Focus Assist / Do Not Disturb), tutup aplikasi lain agar FPS stabil.
- [ ] Siapkan perintah di file teks supaya tinggal salin–tempel (lihat bagian 4 dan 6).

---

## Pembagian waktu

| Menit | Bagian | Poin wajib panduan |
|-------|--------|--------------------|
| 0:00–0:30 | Identitas | (1) |
| 0:30–1:30 | Latar belakang & tujuan | (2) |
| 1:30–3:00 | Flowchart + teknik citra | (3) |
| 3:00–5:30 | Demo program (input → proses → output) | (4) |
| 5:30–7:00 | Pengujian 3 skenario + tabel akurasi | (5) |
| 7:00–8:30 | Kode penting + ubah parameter secara live | (7) |
| 8:30–9:30 | Keterbatasan & kesimpulan | (6) |

---

## 1. Identitas (0:00–0:30)

**Di layar:** slide/halaman cover laporan, wajah (opsional, kamera kecil di pojok).

> Assalamualaikum warahmatullahi wabarakatuh. Perkenalkan, nama saya Kusuma Yuda Mubarok, NIM 241011402348, kelas 05TPLE004. Pada video ini saya mempresentasikan project UAS Pengolahan Citra Digital berjudul "Aplikasi Penghitung Kendaraan pada Video Lalu Lintas Menggunakan YOLOv8, ByteTrack, dan Background Subtraction", dengan dosen pengampu Bapak Hardiansyah.

## 2. Latar belakang & tujuan (0:30–1:30)

**Di layar:** BAB I laporan (Latar Belakang, Rumusan Masalah, Tujuan), atau slide ringkas berisi tiga poin.

> Penanganan kemacetan butuh data volume kendaraan: berapa yang lewat, jenisnya apa, dan ke arah mana. Selama ini data itu banyak dihitung manual, padahal cara ini lambat dan rawan salah, sementara rekaman CCTV belum diolah menjadi angka.
>
> Karena itu saya membuat aplikasi Python yang menghitung kendaraan dari file video secara otomatis, per jenis (mobil, motor, bus, truk) dan per arah. Aplikasi ini berjalan hanya dengan CPU laptop dan punya dua mode: mode YOLO yang memakai deep learning, dan mode klasik yang memakai background subtraction, threshold, dan morfologi.
>
> Tujuannya ada empat: membangun pipeline yang terintegrasi, mengukur akurasi dan FPS di tiga kondisi (siang, malam, dan macet), melihat pengaruh CLAHE dan parameter, serta membandingkan kedua mode.

## 3. Flowchart + teknik citra (1:30–3:00)

**Di layar:** `laporan/flowchart.png` (zoom bertahap mengikuti narasi), lalu `images/prep_tahapan.png` dan `images/klasik_tahapan.png`.

> Ini flowchart sistemnya. Setiap frame dibaca dari video lalu masuk ke preprocessing. Pertama **resize** ke lebar 960 piksel supaya proses lebih ringan. Kedua, untuk video gelap, **CLAHE**: saya ubah ruang warna BGR ke LAB dan menerapkan histogram equalization adaptif hanya pada kanal L, sehingga kecerahan naik tanpa merusak warna. Ketiga, **masking ROI**: area di luar jalan, misalnya langit, dihitamkan dengan mask poligon.
>
> Setelah itu ada dua cabang. Di mode YOLO, frame masuk ke YOLOv8n yang mendeteksi empat kelas kendaraan, lalu ByteTrack memberi ID unik yang konsisten antar frame.
>
> Di mode klasik, frame diubah ke **grayscale**, dihaluskan dengan **Gaussian blur**, lalu **MOG2** memisahkan objek bergerak dari latar. Hasilnya di-**threshold** 200 untuk membuang bayangan yang bernilai 127. Lalu **operasi morfologi**: opening membuang bintik noise, closing menutup lubang di badan mobil, dan dilasi menyatukan bagiannya. Terakhir **contour** dicari, yang luasnya di bawah 800 piksel dibuang, dan centroid tracker memberi ID.
>
> Kedua cabang bertemu di tahap **counting**: kendaraan dihitung ketika titik tengahnya berpindah sisi garis virtual, dicek dengan tanda cross product, dan setiap ID hanya dihitung sekali.

## 4. Demo program (3:00–5:30)

**Di layar:** terminal + jendela aplikasi (rekam layar penuh).

Perintah:

```bash
python src/main.py --source dataset/siang.mp4 --mode yolo --line-pos 0.8 --roi "0,0.55;1,0.55;1,1;0,1"
python src/main.py --source dataset/siang.mp4 --mode classic --line-pos 0.8 --roi "0,0.55;1,0.55;1,1;0,1"
```

> Inputnya video jalan tol siang hari dari Wikimedia Commons. Saya jalankan mode YOLO. Di layar terlihat kotak berwarna per kelas, labelnya berisi ID, jenis, dan confidence. Garis merah adalah garis hitung; saat ada kendaraan melintas garis berkedip hijau dan panel di kiri atas bertambah, dipisah masuk dan keluar. Di terminal juga muncul log setiap kendaraan yang terhitung.

- Tekan **p** untuk pause saat sebuah mobil tepat di garis, tunjuk ID-nya, tekan **p** lagi.
- Tekan **s** untuk screenshot; tunjukkan pesan "Screenshot disimpan" di terminal.

> Sekarang mode klasik. Selain jendela utama, ada jendela kedua: ini foreground mask setelah morfologi, yaitu hasil proses citra yang dipakai untuk mendeteksi kendaraan. Mobil terlihat sebagai blob putih. Perhatikan mobil berwarna gelap: hampir tidak muncul di mask, karena nilai grayscale-nya mirip aspal.

- Tekan **q** untuk keluar, lalu tunjukkan output di folder `hasil/`: `video_siang_yolo.mp4` (putar beberapa detik), `event_siang_yolo.csv`, dan `ringkasan_siang_yolo.csv`.

> Output-nya ada tiga: video beranotasi, CSV event yang mencatat waktu, ID, kelas, dan arah setiap kendaraan, serta CSV ringkasan jumlah per kelas.

## 5. Pengujian 3 skenario + tabel akurasi (5:30–7:00)

**Di layar:** laporan BAB IV, Tabel 4.1 dan 4.3, `images/perbandingan_clahe.png`, `images/grafik_mode.png`.

> Saya menguji tiga skenario. Skenario siang: mode YOLO menghitung **28** kendaraan, mode klasik hanya **14**. Hitungan manual saya **[isi]**, jadi akurasi YOLO **[isi]%** dan klasik **[isi]%**.
>
> Skenario malam: saya membandingkan YOLO tanpa dan dengan CLAHE. CLAHE menaikkan kecerahan rata-rata dari 26 ke 42, tetapi hitungan YOLO berubah dari **70** menjadi **63**. Dibanding hitungan manual **[isi]**, akurasinya **[isi]%** dan **[isi]%**. Jadi CLAHE tidak selalu membantu: video ini sudah cukup terang di area jalan, dan CLAHE ikut memperkuat silau lampu. Mode klasik pada malam hari hanya menghitung **7**, karena yang tersegmentasi hanya lampu, bukan badan mobil.
>
> Skenario macet: YOLO menghitung **5** kendaraan, dengan satu kesalahan arah akibat oklusi. Mode klasik gagal total, **0**, karena kendaraan yang diam atau merayap ikut dianggap latar oleh MOG2.
>
> Dari sisi kecepatan, YOLO berjalan sekitar **13–25 FPS** di CPU, sudah di atas target 8 FPS, sedangkan mode klasik sekitar **30–120 FPS**.

## 6. Kode penting + ubah parameter live (7:00–8:30)

**Di layar:** VS Code, lalu terminal.

1. Buka `src/counter.py`, sorot `cross_product_sign` dan `LineCounter.update`.

> Ini inti penghitungan. Fungsi cross product menghasilkan tanda positif atau negatif sesuai sisi garis. Di `update`, jika tanda titik tengah frame sebelumnya berbeda dengan sekarang dan lintasannya memotong garis, kendaraan dihitung, lalu ID-nya dimasukkan ke `counted_ids` supaya tidak dihitung dua kali.

2. Buka `src/detection.py`, sorot `extract_foreground_mask`.

> Ini pipeline klasik: grayscale, blur, MOG2, threshold, opening, closing, dilasi. Semua parameternya diambil dari `config.py` dan bisa diubah dari command line.

3. Demo live mengubah `min_contour_area`:

```bash
python src/main.py --source dataset/siang.mp4 --mode classic --line-pos 0.8 --roi "0,0.55;1,0.55;1,1;0,1" --min-area 3000
```

> Dengan nilai default 800 hasilnya 14. Saya naikkan ke 3000. Perhatikan jendela utama: mobil kecil tidak lagi diberi kotak, hanya truk dan kendaraan besar. Hasil akhirnya turun menjadi **4**. Sebaliknya jika diturunkan ke 300, hasilnya naik menjadi **18**, tetapi noise juga berisiko ikut terhitung.

4. Demo live mengubah kernel morfologi (opsional jika waktu cukup):

```bash
python src/main.py --source dataset/siang.mp4 --mode classic --line-pos 0.8 --roi "0,0.55;1,0.55;1,1;0,1" --morph-kernel 15
```

> Dengan kernel 15×15, di jendela mask terlihat blob kendaraan yang berdekatan menyatu menjadi satu, sehingga hitungannya turun menjadi **7**.

5. Demo `conf_threshold` YOLO:

```bash
python src/main.py --source dataset/siang.mp4 --mode yolo --line-pos 0.8 --roi "0,0.55;1,0.55;1,1;0,1" --conf 0.6
```

> Confidence dinaikkan ke 0,6: kotak dengan skor rendah, terutama kendaraan jauh, hilang. Hasilnya **27**, satu truk tidak terhitung.

## 7. Keterbatasan & kesimpulan (8:30–9:30)

**Di layar:** BAB IV.5 dan BAB V laporan.

> Keterbatasannya: mode klasik gagal untuk kendaraan gelap, malam hari, dan macet. Mode YOLO bisa salah arah atau menghitung ganda saat kendaraan saling menutupi. Kamera harus statis, dan posisi garis serta ROI masih diatur manual per video.
>
> Kesimpulannya, pipeline yang menggabungkan resize, CLAHE, ROI, deteksi, tracking, dan counting berhasil menghitung kendaraan per jenis dan per arah di CPU. Mode YOLO lebih andal di ketiga skenario dengan akurasi **[isi]**, sedangkan mode klasik lebih cepat tetapi sangat peka terhadap pencahayaan dan parameter. Parameter paling berpengaruh di mode klasik adalah luas contour minimum.
>
> Sekian presentasi dari saya. Terima kasih. Wassalamualaikum warahmatullahi wabarakatuh.

---

## Tips merekam

- Rekam dengan **OBS Studio**: Settings → Video → Output 1920×1080, 30 fps; Output → format MP4 (atau MKV lalu Remux ke MP4).
- Tambahkan sumber "Display Capture" dan "Audio Input Capture" (mikrofon). Uji level suara: puncak sekitar −12 dB, tidak merah.
- Gunakan mikrofon earphone/headset, bukan mikrofon laptop; rekam di ruangan sepi.
- Font terminal dan editor besar (16–18 pt); gunakan zoom (Ctrl + scroll) saat menunjuk kode.
- Rekam per bagian lalu gabungkan, agar kesalahan cukup diulang di bagian itu saja.
- Jangan membaca naskah kata per kata; pahami poinnya dan bicara dengan tempo wajar.
- Cek durasi akhir: 5–10 menit.

## Checklist unggah

- [ ] Unggah ke YouTube dengan visibilitas **PUBLIK** (bukan Unlisted, bukan Private).
- [ ] Judul: "UAS Pengolahan Citra Digital – Penghitung Kendaraan YOLOv8 & MOG2 – Kusuma Yuda Mubarok 241011402348".
- [ ] Deskripsi: identitas, ringkasan project, link source code, dan atribusi video (wajib untuk CC BY 3.0):
  - "Motorway A40 - on bridge above the traffic" oleh Kathinka Engels, CC BY 3.0, Wikimedia Commons
  - "Cars driving at night", CC BY 3.0, Wikimedia Commons
  - "Traffic jam on a highway in a pine forest", Mixkit
- [ ] Setelah selesai diproses, buka link di **jendela incognito** (tanpa login) untuk memastikan video dapat diputar.
- [ ] Isi `VIDEO_LINK` dan `SOURCE_CODE_LINK` di bagian atas `laporan/build_report.py`, bangun ulang laporan, dan cantumkan link yang sama di Google Form.
- [ ] Kumpulkan sebelum **Sabtu, 12 Desember 2026**.
