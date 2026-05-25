"""OpenCV 카메라 래퍼"""
from __future__ import annotations

import sys
import time

import cv2
import numpy as np

from . import config


# Windows에서 시도해 볼 백엔드 순서. MSMF는 일부 머신에서 매우 느리거나
# 수십 초간 멈춰서 마지막 폴백으로만 둔다.
_BACKEND_ATTEMPTS = [
    ("DSHOW", cv2.CAP_DSHOW),
    ("ANY", cv2.CAP_ANY),
    ("MSMF", cv2.CAP_MSMF),
]


class Camera:
    """웹캠 입력을 캡처하는 클래스 (mirror 처리 포함)."""

    def __init__(self, device_index: int = 0):
        self.device_index = device_index
        self.cap: cv2.VideoCapture | None = None
        self._opened = False

    def open(self, max_indices: int = 3) -> bool:
        """카메라를 연다. 여러 디바이스 인덱스와 백엔드를 순차 시도한다.

        max_indices: 시도할 디바이스 인덱스 수 (0..max_indices-1).
        """
        # 사용자에게 진행을 알리기 위해 stdout으로 즉시 출력 (run.bat 콘솔에 보임)
        indices = [self.device_index] + [
            i for i in range(max_indices) if i != self.device_index
        ]
        for idx in indices:
            for name, backend in _BACKEND_ATTEMPTS:
                t0 = time.monotonic()
                print(
                    f"  [camera] trying device {idx} via {name}...",
                    flush=True,
                )
                try:
                    cap = cv2.VideoCapture(idx, backend)
                except Exception as exc:
                    print(f"  [camera] {name} exception: {exc}", flush=True)
                    continue
                ok = cap.isOpened()
                # 일부 백엔드는 isOpened가 True여도 첫 프레임 읽기에서 실패한다.
                if ok:
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAM_WIDTH)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAM_HEIGHT)
                    cap.set(cv2.CAP_PROP_FPS, 30)
                    # 첫 프레임 확인 (최대 1.5초 시도)
                    deadline = time.monotonic() + 1.5
                    frame_ok = False
                    while time.monotonic() < deadline:
                        ret, frame = cap.read()
                        if ret and frame is not None:
                            frame_ok = True
                            break
                    if frame_ok:
                        elapsed = time.monotonic() - t0
                        print(
                            f"  [camera] OK device={idx} backend={name} "
                            f"in {elapsed:.1f}s",
                            flush=True,
                        )
                        self.cap = cap
                        self.device_index = idx
                        self._opened = True
                        return True
                cap.release()
                print(
                    f"  [camera] {name} failed in "
                    f"{time.monotonic() - t0:.1f}s",
                    flush=True,
                )
        self._opened = False
        return False

    @property
    def is_opened(self) -> bool:
        return self._opened and self.cap is not None and self.cap.isOpened()

    def read(self) -> np.ndarray | None:
        """미러링된 RGB 프레임을 반환 (없으면 None)."""
        if not self.is_opened or self.cap is None:
            return None
        ok, frame = self.cap.read()
        if not ok or frame is None:
            return None
        # 좌우반전 (거울 모드)
        frame = cv2.flip(frame, 1)
        # BGR → RGB
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        return frame

    def release(self) -> None:
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self._opened = False
