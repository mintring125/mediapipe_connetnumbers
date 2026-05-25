"""MediaPipe Face Mesh로 코끝 좌표를 추적."""
from __future__ import annotations

from typing import Optional, Tuple

import numpy as np

try:
    import mediapipe as mp
except ImportError:  # pragma: no cover
    mp = None  # 런타임에 안내 메시지 제공


# Face Mesh의 코끝 landmark 인덱스 (468 모델 기준)
NOSE_TIP_INDEX = 1


class NoseTracker:
    """MediaPipe FaceMesh 기반 코끝 추적기.

    `track(frame_rgb)`은 (normalized_xy_or_None, face_detected_bool) 튜플을 반환한다.
    얼굴이 미검출이면 `normalized_xy_or_None`은 마지막 위치를 유지하되
    `face_detected_bool`은 False가 되어 호출자가 안내 오버레이를 띄울 수 있다.
    """

    def __init__(self, smoothing: float = 0.35):
        if mp is None:
            raise ImportError(
                "mediapipe가 설치되어 있지 않습니다. `pip install mediapipe`를 실행하세요."
            )
        self._mp_face_mesh = mp.solutions.face_mesh
        self._face_mesh = self._mp_face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=1,
            refine_landmarks=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self._smoothing = float(smoothing)
        self._last: Optional[Tuple[float, float]] = None

    def track(
        self, frame_rgb: np.ndarray
    ) -> Tuple[Optional[Tuple[float, float]], bool]:
        """RGB 프레임에서 (코끝 정규화 좌표, 얼굴 검출 여부)를 반환."""
        if frame_rgb is None:
            return self._last, False
        frame_rgb.flags.writeable = False
        try:
            result = self._face_mesh.process(frame_rgb)
        finally:
            frame_rgb.flags.writeable = True

        if not result.multi_face_landmarks:
            return self._last, False

        landmarks = result.multi_face_landmarks[0].landmark
        nose = landmarks[NOSE_TIP_INDEX]
        x, y = float(nose.x), float(nose.y)
        x = max(0.0, min(1.0, x))
        y = max(0.0, min(1.0, y))

        if self._last is None:
            self._last = (x, y)
        else:
            a = self._smoothing
            lx, ly = self._last
            self._last = (lx * (1 - a) + x * a, ly * (1 - a) + y * a)

        return self._last, True

    def reset(self) -> None:
        self._last = None

    def close(self) -> None:
        if hasattr(self, "_face_mesh") and self._face_mesh is not None:
            self._face_mesh.close()
