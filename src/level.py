"""레벨/숫자 시퀀스 생성기"""
from __future__ import annotations

import random
from typing import List, Tuple

from . import config
from .dot import Dot


def _generate_number_sequence(count: int, range_type: str, mode: str, step: int) -> List[int]:
    """레벨 설정에 따라 숫자 시퀀스를 생성한다.

    반환되는 리스트는 "정답 순서"대로 정렬된 상태.
    """
    if range_type == "single":
        lo, hi = 1, 9
        max_step = 1
    elif range_type == "double":
        lo, hi = 10, 99
        max_step = 1
    else:  # triple
        lo, hi = 100, 999
        max_step = step

    if max_step >= 10:
        # 10/100 중 실제로 count 개를 담을 수 있는 step만 후보로 둔다.
        all_candidates = [10, 100] if step == 10 else [step]
        usable = [s for s in all_candidates if hi - (count - 1) * s >= lo]
        if not usable:
            # 어떤 step도 range를 채울 수 없으면 안전하게 step=1로 fallback.
            usable = [1]
        chosen_step = random.choice(usable)
        max_start = hi - (count - 1) * chosen_step
        # 시작 값을 chosen_step의 배수에 맞춰 깔끔하게 정렬
        # (예: step=10 → 110, 120, ... / step=100 → 100, 200, ...)
        # 가능한 시작값들의 리스트를 만들고 그 중 선택
        min_start = ((lo + chosen_step - 1) // chosen_step) * chosen_step
        max_start_aligned = (max_start // chosen_step) * chosen_step
        if max_start_aligned < min_start:
            min_start = lo
            max_start_aligned = max_start
        start = random.randint(min_start, max_start_aligned)
        # chosen_step이 10 이상이면 정확히 배수에 맞춤
        if chosen_step >= 10:
            start = (start // chosen_step) * chosen_step
            if start < lo:
                start += chosen_step
        numbers = [start + i * chosen_step for i in range(count)]
        # 안전 검증 — 범위를 벗어나면 step=1 fallback으로 재생성
        if numbers[0] < lo or numbers[-1] > hi:
            max_start = hi - (count - 1)
            start = random.randint(lo, max_start)
            numbers = list(range(start, start + count))
    else:
        # 연속된 정수 시퀀스 (step=1)
        max_start = hi - (count - 1)
        start = random.randint(lo, max_start)
        numbers = list(range(start, start + count))

    numbers_sorted = sorted(numbers)
    if mode == "desc":
        return list(reversed(numbers_sorted))
    return numbers_sorted


def _place_dots_random(
    count: int,
    bounds: Tuple[int, int, int, int],
    min_distance: int,
    max_attempts: int = 2000,
) -> List[Tuple[float, float]]:
    """겹치지 않게 점 위치를 무작위로 배치한다.

    bounds = (left, top, right, bottom)
    """
    left, top, right, bottom = bounds
    positions: List[Tuple[float, float]] = []
    attempts = 0
    while len(positions) < count and attempts < max_attempts:
        attempts += 1
        x = random.uniform(left, right)
        y = random.uniform(top, bottom)
        ok = True
        for px, py in positions:
            if (px - x) ** 2 + (py - y) ** 2 < min_distance * min_distance:
                ok = False
                break
        if ok:
            positions.append((x, y))

    # 부족하면 거리를 점차 줄이며 채움
    if len(positions) < count:
        shrink = min_distance
        while len(positions) < count and shrink > 40:
            shrink = int(shrink * 0.85)
            for _ in range(500):
                if len(positions) >= count:
                    break
                x = random.uniform(left, right)
                y = random.uniform(top, bottom)
                ok = all(
                    (px - x) ** 2 + (py - y) ** 2 >= shrink * shrink
                    for px, py in positions
                )
                if ok:
                    positions.append((x, y))
    return positions


def create_level_dots(level_def: dict) -> List[Dot]:
    """레벨 정의로부터 Dot 리스트를 생성한다.

    반환 Dot 리스트는 정답 순서(order_index) 순으로 정렬되어 있다.
    """
    count = level_def["count"]
    range_type = level_def["range_type"]
    mode = level_def["mode"]
    step = level_def.get("step", 1)

    numbers_in_order = _generate_number_sequence(count, range_type, mode, step)

    # 화면 배치 영역 (HUD 영역 제외)
    margin = config.DOT_MARGIN
    bounds = (
        margin,
        margin + 80,  # 상단 HUD 공간
        config.SCREEN_WIDTH - margin,
        config.SCREEN_HEIGHT - margin,
    )
    positions = _place_dots_random(count, bounds, config.DOT_MIN_DISTANCE)
    random.shuffle(positions)

    dots = [
        Dot(number=num, position=positions[i], order_index=i)
        for i, num in enumerate(numbers_in_order)
    ]
    return dots


def get_level_definition(level_id: int) -> dict | None:
    for lv in config.LEVELS:
        if lv["id"] == level_id:
            return lv
    return None
