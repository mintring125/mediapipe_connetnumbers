"""MediaPipe Hands로 양손의 검지 끝 좌표를 추적."""
from __future__ import annotations

from typing import List, Optional, Tuple

import numpy as np

try:
    import mediapipe as mp
except ImportError:
    mp = None


class HandTracker:
    """MediaPipe Hands 기반 양손 추적기.

    `track(frame_rgb)`는 ([(normalized_xy, hand_side), ...], hand_detected_bool) 튜플을 반환한다.
    """

    def __init__(self, smoothing: float = 0.35):
        if mp is None:
            raise ImportError(
                "mediapipe가 설치되어 있지 않습니다. `pip install mediapipe`를 실행하세요."
            )
        self._mp_hands = mp.solutions.hands
        self._hands = self._mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self._smoothing = float(smoothing)
        self._last_left: Optional[Tuple[float, float]] = None
        self._last_right: Optional[Tuple[float, float]] = None

    def track(
        self, frame_rgb: np.ndarray
    ) -> Tuple[List[Tuple[Tuple[float, float], str]], bool]:
        """RGB 프레임에서 (정규화 좌표, 손 구분) 리스트와 검출 여부를 반환.
        반환 형식: ([( (x, y), "left"|"right" ), ...], hands_visible_bool)
        """
        if frame_rgb is None:
            res = []
            if self._last_left is not None:
                res.append((self._last_left, "left"))
            if self._last_right is not None:
                res.append((self._last_right, "right"))
            return res, False

        frame_rgb.flags.writeable = False
        try:
            result = self._hands.process(frame_rgb)
        finally:
            frame_rgb.flags.writeable = True

        if not result.multi_hand_landmarks:
            res = []
            if self._last_left is not None:
                res.append((self._last_left, "left"))
            if self._last_right is not None:
                res.append((self._last_right, "right"))
            return res, False

        detected_left = None
        detected_right = None

        for landmarks, handedness in zip(
            result.multi_hand_landmarks, result.multi_handedness
        ):
            # MediaPipe의 handedness classification label ("Left" / "Right")
            # 거울 모드이므로 방향을 뒤집어 화면 배치 방향과 일치시킨다.
            label = handedness.classification[0].label
            display_side = "right" if label == "Left" else "left"

            # 검지 끝(Index Finger Tip) landmark = 8
            idx_tip = landmarks.landmark[8]
            x, y = float(idx_tip.x), float(idx_tip.y)
            x = max(0.0, min(1.0, x))
            y = max(0.0, min(1.0, y))

            if display_side == "left":
                detected_left = (x, y)
            else:
                detected_right = (x, y)

        res = []
        a = self._smoothing

        if detected_left is not None:
            if self._last_left is None:
                self._last_left = detected_left
            else:
                lx, ly = self._last_left
                dx, dy = detected_left
                self._last_left = (lx * (1 - a) + dx * a, ly * (1 - a) + dy * a)
            res.append((self._last_left, "left"))
        else:
            self._last_left = None

        if detected_right is not None:
            if self._last_right is None:
                self._last_right = detected_right
            else:
                rx, ry = self._last_right
                dx, dy = detected_right
                self._last_right = (rx * (1 - a) + dx * a, ry * (1 - a) + dy * a)
            res.append((self._last_right, "right"))
        else:
            self._last_right = None

        return res, len(res) > 0

    def reset(self) -> None:
        self._last_left = None
        self._last_right = None

    def close(self) -> None:
        if hasattr(self, "_hands") and self._hands is not None:
            self._hands.close()
