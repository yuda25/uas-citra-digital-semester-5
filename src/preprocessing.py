"""Tahap preprocessing: resize, CLAHE, masking ROI, grayscale, dan Gaussian blur."""
import cv2
import numpy as np


def resize_frame(frame, target_width):
    """Ubah lebar frame ke ``target_width`` dengan rasio aspek tetap."""
    height, width = frame.shape[:2]
    if width == target_width:
        return frame
    scale = target_width / width
    # INTER_AREA memberi hasil paling halus saat memperkecil gambar.
    interpolation = cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR
    return cv2.resize(frame, (target_width, round(height * scale)), interpolation=interpolation)


def create_clahe(clip_limit, tile_grid):
    return cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tuple(tile_grid))


def apply_clahe(frame, clahe):
    """CLAHE hanya pada kanal L (kecerahan) ruang warna LAB agar warna tidak bergeser."""
    lab_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
    lightness, channel_a, channel_b = cv2.split(lab_frame)
    equalized_lightness = clahe.apply(lightness)
    return cv2.cvtColor(cv2.merge((equalized_lightness, channel_a, channel_b)), cv2.COLOR_LAB2BGR)


def relative_to_pixels(points, frame_shape):
    """Konversi titik relatif (0-1) ke koordinat piksel."""
    height, width = frame_shape[:2]
    return np.array([(round(x * (width - 1)), round(y * (height - 1))) for x, y in points], dtype=np.int32)


def build_roi_mask(frame_shape, roi_points):
    """Mask biner: 255 di dalam poligon ROI, 0 di luar."""
    mask = np.zeros(frame_shape[:2], dtype=np.uint8)
    cv2.fillPoly(mask, [relative_to_pixels(roi_points, frame_shape)], 255)
    return mask


def apply_roi_mask(image, roi_mask):
    return cv2.bitwise_and(image, image, mask=roi_mask)


def to_grayscale(frame):
    return cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)


def apply_gaussian_blur(gray_frame, kernel_size):
    # sigma=0 berarti OpenCV menghitung sigma otomatis dari ukuran kernel.
    return cv2.GaussianBlur(gray_frame, tuple(kernel_size), 0)


class Preprocessor:
    """Menjalankan resize → CLAHE (opsional) → ROI secara berurutan untuk setiap frame."""

    def __init__(self, config):
        self.config = config
        self.clahe = create_clahe(config.clahe_clip_limit, config.clahe_tile) if config.use_clahe else None
        self.roi_mask = None

    def process(self, frame):
        """Mengembalikan (frame_tampilan, frame_untuk_deteksi).

        Frame tampilan sudah di-resize dan di-CLAHE, tetapi tidak dihitamkan ROI-nya
        supaya pengguna tetap melihat seluruh jalan.
        """
        resized_frame = resize_frame(frame, self.config.frame_width)
        if self.roi_mask is None:
            self.roi_mask = build_roi_mask(resized_frame.shape, self.config.roi_points)
        enhanced_frame = apply_clahe(resized_frame, self.clahe) if self.clahe else resized_frame
        return enhanced_frame, apply_roi_mask(enhanced_frame, self.roi_mask)
