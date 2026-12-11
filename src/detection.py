"""Detektor kendaraan untuk kedua mode. Keduanya mengembalikan list ``Detection``
yang sudah memiliki track_id, sehingga counter dan visualisasi tidak perlu tahu
mode mana yang dipakai."""
from dataclasses import dataclass

import cv2

from config import CLASSIC_CLASS_NAME, COCO_VEHICLE_CLASSES
from preprocessing import apply_gaussian_blur, to_grayscale
from tracker import CentroidTracker


@dataclass
class Detection:
    track_id: int
    class_name: str
    confidence: float | None  # None pada mode klasik (tidak ada skor keyakinan)
    bbox: tuple               # (x1, y1, x2, y2) dalam piksel

    @property
    def center(self):
        x1, y1, x2, y2 = self.bbox
        return ((x1 + x2) / 2, (y1 + y2) / 2)


class YoloVehicleDetector:
    """Deteksi YOLOv8 + tracking ByteTrack (bawaan Ultralytics)."""

    def __init__(self, config):
        from ultralytics import YOLO  # diimpor di sini agar mode klasik tidak perlu memuat PyTorch

        self.config = config
        self.model = YOLO(config.model_path)

    def detect(self, frame):
        results = self.model.track(
            frame,
            persist=True,  # simpan state tracker antar frame agar ID konsisten
            tracker=self.config.tracker_config,
            classes=list(COCO_VEHICLE_CLASSES),
            conf=self.config.conf_threshold,
            imgsz=self.config.imgsz,
            verbose=False,
        )
        boxes = results[0].boxes
        if boxes.id is None:  # belum ada objek yang dikonfirmasi tracker
            return []
        detections = []
        for track_id, class_id, confidence, bbox in zip(
            boxes.id.int().tolist(), boxes.cls.int().tolist(), boxes.conf.tolist(), boxes.xyxy.tolist()
        ):
            detections.append(Detection(track_id, COCO_VEHICLE_CLASSES[class_id], confidence,
                                        tuple(round(value) for value in bbox)))
        return detections


class ClassicVehicleDetector:
    """Pipeline klasik: grayscale → blur → MOG2 → threshold → morfologi → contour → centroid tracker."""

    def __init__(self, config):
        self.config = config
        # detectShadows=True: bayangan diberi nilai 127 sehingga bisa dibuang dengan threshold.
        self.background_subtractor = cv2.createBackgroundSubtractorMOG2(
            history=config.mog2_history, varThreshold=config.mog2_var_threshold, detectShadows=True
        )
        self.morph_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, tuple(config.morph_kernel))
        self.tracker = CentroidTracker(config.max_distance, config.max_disappeared)
        self.frames_seen = 0
        self.stage_images = {}  # hasil tiap tahap, untuk jendela mask dan gambar laporan

    def extract_foreground_mask(self, frame):
        gray_frame = to_grayscale(frame)
        blurred_frame = apply_gaussian_blur(gray_frame, self.config.blur_kernel)
        raw_foreground = self.background_subtractor.apply(blurred_frame)
        _, binary_mask = cv2.threshold(raw_foreground, self.config.binary_threshold, 255, cv2.THRESH_BINARY)
        # Opening membuang bintik noise, closing menutup lubang di badan kendaraan,
        # dilasi menyatukan bagian kendaraan yang masih terpisah (kaca, atap).
        # Opening cukup 1 iterasi: lebih dari itu ikut menggerus kendaraan kecil yang maskernya terpecah.
        opened_mask = cv2.morphologyEx(binary_mask, cv2.MORPH_OPEN, self.morph_kernel, iterations=1)
        closed_mask = cv2.morphologyEx(opened_mask, cv2.MORPH_CLOSE, self.morph_kernel,
                                       iterations=self.config.morph_iterations)
        final_mask = cv2.dilate(closed_mask, self.morph_kernel, iterations=1)
        self.stage_images = {
            "gray": gray_frame, "blur": blurred_frame, "mog2": raw_foreground,
            "threshold": binary_mask, "opening": opened_mask, "closing": closed_mask, "final": final_mask,
        }
        return final_mask

    def find_vehicle_boxes(self, foreground_mask):
        contours, _ = cv2.findContours(foreground_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        boxes = []
        for contour in contours:
            if cv2.contourArea(contour) < self.config.min_contour_area:
                continue
            x, y, width, height = cv2.boundingRect(contour)
            boxes.append((x, y, x + width, y + height))
        return boxes

    def detect(self, frame):
        foreground_mask = self.extract_foreground_mask(frame)
        self.frames_seen += 1
        if self.frames_seen <= self.config.warmup_frames:
            return []  # model background belum stabil, hampir seluruh frame masih dianggap foreground
        tracked = self.tracker.update(self.find_vehicle_boxes(foreground_mask))
        return [Detection(track_id, CLASSIC_CLASS_NAME, None, bbox) for track_id, bbox in tracked.items()]
