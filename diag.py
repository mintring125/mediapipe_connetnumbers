"""진단 스크립트 - 폰트/카메라/Mediapipe 상태를 확인합니다."""
from __future__ import annotations

import os
import sys
import traceback


def main() -> int:
    print("=" * 60)
    print("  Nose Number Connect - Diagnostic")
    print("=" * 60)
    print(f"Python: {sys.version}")
    print(f"Executable: {sys.executable}")
    print(f"CWD: {os.getcwd()}")
    print()

    # 1. pygame
    try:
        import pygame
        print(f"[OK] pygame {pygame.version.ver}")
    except Exception as e:
        print(f"[FAIL] pygame import: {e}")
        return 1

    # 2. opencv
    try:
        import cv2
        print(f"[OK] opencv {cv2.__version__}")
    except Exception as e:
        print(f"[FAIL] opencv import: {e}")
        return 1

    # 3. mediapipe
    try:
        import mediapipe as mp
        print(f"[OK] mediapipe {mp.__version__}")
    except Exception as e:
        print(f"[FAIL] mediapipe import: {e}")
        return 1

    # 4. numpy
    try:
        import numpy as np
        print(f"[OK] numpy {np.__version__}")
    except Exception as e:
        print(f"[FAIL] numpy import: {e}")
        return 1

    # 5. Font detection
    print()
    print("--- Font detection ---")
    pygame.init()
    pygame.display.set_mode((100, 100))
    try:
        from src.utils import find_korean_font_path
        font_path = find_korean_font_path()
        if font_path:
            print(f"[OK] Korean font: {font_path}")
            # Try rendering a Korean char
            font = pygame.font.Font(font_path, 24)
            surf = font.render("가나다", True, (255, 255, 255))
            print(f"     test render size = {surf.get_size()}")
        else:
            print("[WARN] No Korean font found — text will be blank!")
    except Exception as e:
        print(f"[FAIL] font lookup: {e}")
        traceback.print_exc()

    # 6. Windows fonts dir scan
    win_fonts = os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts")
    candidates = ["malgun.ttf", "malgunbd.ttf", "gulim.ttc", "batang.ttc"]
    print()
    print("--- Windows font files ---")
    for c in candidates:
        full = os.path.join(win_fonts, c)
        marker = "[OK]" if os.path.isfile(full) else "[--]"
        print(f"{marker} {full}")

    # 7. Camera
    print()
    print("--- Camera ---")
    try:
        from src.camera import Camera
        cam = Camera()
        opened = cam.open()
        if opened:
            print("[OK] Camera opened")
            frame = cam.read()
            if frame is not None:
                print(f"     frame shape = {frame.shape}")
            else:
                print("[WARN] First frame is None")
            cam.release()
        else:
            print("[FAIL] Camera could not be opened (in use? no permission?)")
    except Exception as e:
        print(f"[FAIL] Camera error: {e}")
        traceback.print_exc()

    # 8. Display modes
    print()
    print("--- Display ---")
    try:
        info = pygame.display.Info()
        print(f"[OK] Current display: {info.current_w}x{info.current_h}")
        modes = pygame.display.list_modes()
        if modes and modes != -1:
            print(f"     Sample modes: {modes[:3]}")
    except Exception as e:
        print(f"[WARN] display info: {e}")

    pygame.quit()
    print()
    print("=" * 60)
    print("Diagnostic complete.")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
