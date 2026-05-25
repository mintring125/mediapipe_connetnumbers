"""유틸리티 함수: 한글 폰트 로딩, 거리 계산 등"""
from __future__ import annotations

import math
import os
from functools import lru_cache
from typing import Optional, Tuple

import pygame

from . import config


def distance(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def find_korean_font_path() -> Optional[str]:
    """시스템에서 한글 폰트 파일 경로를 찾는다."""
    # 1) 명시 후보
    for name in config.KOREAN_FONT_CANDIDATES:
        try:
            path = pygame.font.match_font(name)
            if path:
                return path
        except Exception:
            continue

    # 2) Windows 시스템 폰트 경로 직접 탐색
    win_fonts = os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts")
    if os.path.isdir(win_fonts):
        candidates = [
            "malgun.ttf",
            "malgunbd.ttf",
            "MalgunGothic.ttf",
            "NanumGothic.ttf",
            "gulim.ttc",
            "batang.ttc",
        ]
        for fname in candidates:
            full = os.path.join(win_fonts, fname)
            if os.path.isfile(full):
                return full
    return None


@lru_cache(maxsize=32)
def get_font(size: int, bold: bool = False) -> pygame.font.Font:
    """크기별 한글 폰트 캐시.

    각 (size, bold) 조합마다 별도의 Font 객체를 만들어서, 이후에 외부에서
    bold를 토글해도 다른 캐시 항목에 영향을 주지 않도록 한다.
    """
    path = find_korean_font_path()
    if path:
        font = pygame.font.Font(path, size)
    else:
        font = pygame.font.SysFont(None, size)
    # 캐시 키와 1:1로 묶이므로 set_bold가 캐시 외부에 누설되지 않는다.
    font.set_bold(bold)
    return font


def render_text(
    surface: pygame.Surface,
    text: str,
    pos: Tuple[int, int],
    size: int,
    color: Tuple[int, int, int],
    bold: bool = False,
    center: bool = False,
    shadow: bool = False,
) -> pygame.Rect:
    font = get_font(size, bold=bold)
    if shadow:
        shadow_surf = font.render(text, True, (0, 0, 0))
        shadow_rect = shadow_surf.get_rect()
        if center:
            shadow_rect.center = (pos[0] + 2, pos[1] + 2)
        else:
            shadow_rect.topleft = (pos[0] + 2, pos[1] + 2)
        surface.blit(shadow_surf, shadow_rect)

    text_surf = font.render(text, True, color)
    rect = text_surf.get_rect()
    if center:
        rect.center = pos
    else:
        rect.topleft = pos
    surface.blit(text_surf, rect)
    return rect


def pulse(time_seconds: float, freq: float = 2.0, lo: float = 0.85, hi: float = 1.15) -> float:
    """0~1 사이를 부드럽게 진동하는 값을 [lo, hi]로 매핑."""
    s = (math.sin(time_seconds * math.tau * freq) + 1) * 0.5
    return lo + (hi - lo) * s


def lerp_color(
    c1: Tuple[int, int, int], c2: Tuple[int, int, int], t: float
) -> Tuple[int, int, int]:
    t = clamp(t, 0.0, 1.0)
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )
