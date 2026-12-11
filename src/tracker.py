"""Centroid tracker sederhana untuk mode klasik."""
from collections import OrderedDict

import numpy as np


def bbox_center(bbox):
    x1, y1, x2, y2 = bbox
    return ((x1 + x2) / 2, (y1 + y2) / 2)


class CentroidTracker:
    """Memberi ID unik ke setiap blob dengan mencocokkan centroid antar frame.

    Pencocokan memakai jarak Euclidean terdekat (greedy): pasangan lama-baru dengan
    jarak terkecil dicocokkan lebih dulu, asalkan jaraknya <= ``max_distance``.
    Objek yang tidak terlihat lebih dari ``max_disappeared`` frame dihapus.
    """

    def __init__(self, max_distance=60, max_disappeared=15):
        self.max_distance = max_distance
        self.max_disappeared = max_disappeared
        self.next_id = 1
        self.centroids = OrderedDict()
        self.bboxes = OrderedDict()
        self.disappeared = OrderedDict()

    def _register(self, bbox):
        self.centroids[self.next_id] = bbox_center(bbox)
        self.bboxes[self.next_id] = bbox
        self.disappeared[self.next_id] = 0
        self.next_id += 1

    def _deregister(self, object_id):
        del self.centroids[object_id]
        del self.bboxes[object_id]
        del self.disappeared[object_id]

    def _mark_missing(self, object_id):
        self.disappeared[object_id] += 1
        if self.disappeared[object_id] > self.max_disappeared:
            self._deregister(object_id)

    def update(self, bboxes):
        """Perbarui tracker dengan bbox frame ini. Mengembalikan {id: bbox} objek yang terlihat."""
        if not self.centroids:
            for bbox in bboxes:
                self._register(bbox)
            return dict(self.bboxes)

        object_ids = list(self.centroids.keys())
        if not bboxes:
            for object_id in object_ids:
                self._mark_missing(object_id)
            return {}

        old_centroids = np.array(list(self.centroids.values()))
        new_centroids = np.array([bbox_center(bbox) for bbox in bboxes])
        # Matriks jarak: baris = objek lama, kolom = deteksi baru.
        distances = np.linalg.norm(old_centroids[:, None, :] - new_centroids[None, :, :], axis=2)

        matched_rows, matched_cols = set(), set()
        visible = {}
        for flat_index in np.argsort(distances, axis=None):
            row, col = np.unravel_index(flat_index, distances.shape)
            if row in matched_rows or col in matched_cols:
                continue
            if distances[row, col] > self.max_distance:
                break  # urutan sudah naik, sisanya pasti lebih jauh
            object_id = object_ids[row]
            self.centroids[object_id] = tuple(new_centroids[col])
            self.bboxes[object_id] = bboxes[col]
            self.disappeared[object_id] = 0
            visible[object_id] = bboxes[col]
            matched_rows.add(row)
            matched_cols.add(col)

        for row, object_id in enumerate(object_ids):
            if row not in matched_rows:
                self._mark_missing(object_id)
        for col, bbox in enumerate(bboxes):
            if col not in matched_cols:
                visible[self.next_id] = bbox
                self._register(bbox)
        return visible
