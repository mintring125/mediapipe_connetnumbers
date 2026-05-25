"""숫자 점(Dot) 엔티티"""
from __future__ import annotations

import math
from typing import Tuple

import pygame

from . import config
from .utils import get_font, pulse, lerp_color


class Dot:
    """화면에 그려지는 숫자 점."""

    STATE_PENDING = "pending"      # 아직 연결 안 됨
    STATE_NEXT = "next"            # 다음 차례
    STATE_CONNECTED = "connected"  # 연결 완료
    STATE_WRONG = "wrong"          # 오답 표시 중

    def __init__(self, number: int, position: Tuple[float, float], order_index: int):
        self.number = number
        self.position = position           # (x, y) 화면 좌표
        self.order_index = order_index     # 0부터 시작하는 정답 순서
        self.state = Dot.STATE_PENDING
        self.hold_progress = 0.0           # 0~1
        self.hold_wrong = False            # 오답 홀드 중인지

    @property
    def x(self) -> float:
        return self.position[0]

    @property
    def y(self) -> float:
        return self.position[1]

    def contains(self, point: Tuple[float, float]) -> bool:
        dx = point[0] - self.x
        dy = point[1] - self.y
        # 시각 반경보다 넓은 HIT_RADIUS를 사용해 아동의 코 떨림을 보정한다.
        return (dx * dx + dy * dy) <= (config.DOT_HIT_RADIUS * config.DOT_HIT_RADIUS)

    def draw(self, surface: pygame.Surface, elapsed: float) -> None:
        radius = config.DOT_RADIUS
        # 펄스 효과 (다음 차례인 점만)
        if self.state == Dot.STATE_NEXT:
            radius = int(radius * pulse(elapsed, freq=1.6, lo=0.95, hi=1.12))

        # 본체 색상
        if self.state == Dot.STATE_CONNECTED:
            fill = config.COLOR_SUCCESS
            ring = (40, 120, 60)
        elif self.state == Dot.STATE_NEXT:
            fill = config.COLOR_ACCENT
            ring = (200, 130, 30)
        elif self.state == Dot.STATE_WRONG:
            fill = config.COLOR_DANGER
            ring = (160, 40, 50)
        else:
            fill = config.COLOR_PRIMARY
            ring = (30, 80, 160)

        # 외곽 그림자
        shadow_pos = (int(self.x) + 3, int(self.y) + 4)
        pygame.draw.circle(surface, (0, 0, 0), shadow_pos, radius + 4)
        # 본체
        pygame.draw.circle(surface, fill, (int(self.x), int(self.y)), radius)
        # 링
        pygame.draw.circle(surface, ring, (int(self.x), int(self.y)), radius, 4)

        # 홀드 게이지 (호버 중일 때)
        if 0.0 < self.hold_progress < 1.0:
            self._draw_hold_arc(surface, radius)

        # 숫자 표시
        if self.state == Dot.STATE_CONNECTED:
            text_color = (255, 255, 255)
        else:
            text_color = (255, 255, 255)
        font_size = config.DOT_FONT_SIZE
        # 숫자가 길면 살짝 줄여서
        if self.number >= 100:
            font_size = int(font_size * 0.85)
        font = get_font(font_size, bold=True)
        text_surf = font.render(str(self.number), True, text_color)
        text_rect = text_surf.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(text_surf, text_rect)

    def _draw_hold_arc(self, surface: pygame.Surface, radius: int) -> None:
        # 호버 게이지를 원형 진행 바로 그림
        thickness = config.HOLD_RING_THICKNESS
        arc_radius = radius + 10
        rect = pygame.Rect(
            int(self.x - arc_radius),
            int(self.y - arc_radius),
            arc_radius * 2,
            arc_radius * 2,
        )
        # 시작 각도 -π/2 (위쪽), 시계 방향
        start = -math.pi / 2
        end = start + 2 * math.pi * self.hold_progress
        color = (
            config.COLOR_DANGER if self.hold_wrong else config.COLOR_HIGHLIGHT
        )
        try:
            pygame.draw.arc(surface, color, rect, start, end, thickness)
        except Exception:
            # 매우 작은 각도에서 pygame이 예외를 던질 수 있음 → 무시
            pass

    def reset_hold(self) -> None:
        self.hold_progress = 0.0
        self.hold_wrong = False
