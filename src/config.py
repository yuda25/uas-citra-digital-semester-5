"""Seluruh parameter aplikasi dikumpulkan di sini.

Nilai default bisa diubah langsung di file ini atau di-override lewat argumen CLI
(lihat ``python src/main.py --help``). Komentar di setiap field menjelaskan efek
perubahan nilainya.
"""
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = PROJECT_ROOT / "models"
RESULTS_DIR = PROJECT_ROOT / "hasil"
IMAGES_DIR = PROJECT_ROOT / "images"

# ID kelas COCO yang dipakai YOLO beserta nama kelas di aplikasi.
COCO_VEHICLE_CLASSES = {2: "mobil", 3: "motor", 5: "bus", 7: "truk"}
CLASSIC_CLASS_NAME = "kendaraan"


@dataclass
class Config:
    # ---------- Umum ----------
    mode: str = "yolo"              # "yolo" (deep learning) atau "classic" (background subtraction)
    frame_width: int = 960          # lebar frame setelah resize; kecil = cepat, detail objek berkurang
    skip_frames: int = 0            # lewati N frame tiap 1 frame diproses; besar = cepat, gerakan per langkah makin jauh

    # ---------- Preprocessing ----------
    use_clahe: bool = False         # aktifkan CLAHE untuk video gelap/malam
    clahe_clip_limit: float = 2.0   # batas kontras CLAHE; tinggi = lebih terang & kontras, noise ikut naik
    clahe_tile: tuple = (8, 8)      # jumlah petak CLAHE; banyak petak = penyesuaian kontras lebih lokal
    # Poligon ROI (koordinat relatif 0-1). Area di luar poligon dihitamkan/diabaikan.
    roi_points: list = field(default_factory=lambda: [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])

    # ---------- Mode YOLO ----------
    model_path: str = str(MODELS_DIR / "yolov8n.pt")
    conf_threshold: float = 0.35    # tinggi = deteksi palsu berkurang, kendaraan samar bisa terlewat
    imgsz: int = 640                # ukuran input YOLO; kecil = cepat, akurasi objek kecil turun
    tracker_config: str = "bytetrack.yaml"

    # ---------- Mode Klasik ----------
    blur_kernel: tuple = (5, 5)     # besar = noise berkurang, tapi objek berdekatan bisa menyatu
    mog2_history: int = 500         # jumlah frame untuk model background; kecil = cepat beradaptasi, objek diam cepat hilang
    mog2_var_threshold: float = 50  # kecil = lebih sensitif (noise ikut jadi foreground)
    binary_threshold: int = 200     # di atas 127 agar bayangan (nilai 127 dari MOG2) terbuang
    morph_kernel: tuple = (5, 5)    # besar = lubang tertutup & blob tergabung, objek kecil bisa hilang
    morph_iterations: int = 2       # jumlah pengulangan closing; besar = blob makin menyatu
    min_contour_area: int = 800     # luas minimum (piksel) agar contour dianggap kendaraan
    warmup_frames: int = 30         # frame awal untuk melatih background, belum dihitung

    # ---------- Centroid tracker (mode klasik) ----------
    max_distance: float = 60        # jarak maks (piksel) centroid lama-baru agar dianggap objek sama
    max_disappeared: int = 15       # berapa frame objek boleh hilang sebelum ID-nya dihapus

    # ---------- Garis hitung ----------
    line_pos: float = 0.6           # posisi garis horizontal (rasio tinggi frame)
    line_points: tuple | None = None  # garis custom ((x1, y1), (x2, y2)) relatif 0-1; menggantikan line_pos
