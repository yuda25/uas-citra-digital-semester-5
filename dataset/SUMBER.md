# Sumber Dataset Video

Semua video diunduh pada 8 Desember 2026 lalu dikonversi ke MP4 (codec mp4v, 1280×720) dengan OpenCV agar formatnya seragam. Isi gambar tidak diubah selain resize dan pemotongan durasi.

| File | Skenario | Judul asli & sumber | Pembuat | Lisensi | Keterangan |
|------|----------|---------------------|---------|---------|------------|
| `siang.mp4` | 1 – siang, lancar | "Motorway A40 - on bridge above the traffic" – https://commons.wikimedia.org/wiki/File:Motorway_A40_-_on_bridge_above_the_traffic.webm | Kathinka Engels | CC BY 3.0 | Jalan tol A40 (Jerman) dari atas jembatan, dua arah. 1280×720, 30 fps, 24,5 detik (735 frame), video utuh |
| `malam.mp4` | 2 – malam | "Cars driving at night" – https://commons.wikimedia.org/wiki/File:Cars_driving_at_night.webm | Editor (https://www.youtube.com/user/Editor) | CC BY 3.0 | Jalan bebas hambatan malam hari. Asli 1920×1080, 160 detik; dipotong frame 600–1499 (detik 20–50) dan di-resize ke 1280×720, 30 fps, 30 detik |
| `padat.mp4` | 3 – padat/macet | "Traffic jam on a highway in a pine forest" (Mixkit #3304) – https://mixkit.co/free-stock-video/traffic-jam-on-a-highway-in-a-pine-forest-3304/ | Mixkit | Mixkit Stock Video Free License (https://mixkit.co/license/#videoFree) | Antrean kendaraan merayap, saling menutupi (oklusi). 1280×720, 25 fps, 13,1 detik (328 frame), video utuh |

Lisensi CC BY 3.0 mewajibkan atribusi: cantumkan judul, pembuat, dan link di atas bila video atau hasil olahannya dipublikasikan (misalnya di video presentasi YouTube).

## Model

- `models/yolov8n.pt` – YOLOv8n pretrained COCO dari Ultralytics, diunduh otomatis saat pertama kali menjalankan mode YOLO (https://github.com/ultralytics/assets/releases). Lisensi AGPL-3.0.
