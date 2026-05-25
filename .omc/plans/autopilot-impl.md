# Implementation Plan: 코로 잇는 수의 순서

## Phase A: 기반 설정
- [x] `requirements.txt` 생성 (mediapipe, opencv-python, pygame, numpy)
- [x] 디렉토리 구조 생성 (src/, assets/)
- [x] `src/__init__.py` 생성
- [x] `src/config.py` 작성 (해상도, 색상, 폰트 크기, 게임 상수)

## Phase B: 코어 모듈
- [x] `src/camera.py` - OpenCV 카메라 래퍼 (mirror, BGR→RGB)
- [x] `src/nose_tracker.py` - MediaPipe Face Mesh, 코끝 landmark
- [x] `src/utils.py` - 거리 계산, 한글 텍스트 렌더링
- [x] `src/dot.py` - Dot 클래스 (위치, 숫자, 상태, 그리기)

## Phase C: 레벨 시스템
- [x] `src/level.py` - 레벨 정의, 점 무작위 배치(겹침 방지), 숫자 시퀀스 생성

## Phase D: 게임 로직
- [x] `src/game.py` - 상태 머신 (메뉴/플레이/일시정지/완료)
  - 코 커서 위치 트래킹
  - 홀드 게이지(점 위 0.7s)
  - 정/오답 판정
  - 타이머 (레벨 4+)
  - 별점 계산

## Phase E: UI/렌더링
- [x] `src/ui.py` - 메뉴, HUD, 결과 화면, 도움말
  - 한글 폰트 로딩 (시스템 폰트 fallback)
  - 펄스 애니메이션
  - 연결 선 그리기
  - 타이머 바

## Phase F: 진입점
- [x] `main.py` - pygame 초기화, 게임 루프, 종료 처리
- [x] `README.md` - 설치/실행 방법

## Phase G: 검증
- [x] 구문 오류 검사 (`python -m py_compile`)
- [x] import 점검 (의존성 설치 후 `python -c "import main"`)
- [x] 30 FPS 이상 유지 (논리적 검증)

## 의존성
- Python 3.11.9 (pyenv 환경)
- mediapipe ≥ 0.10.0
- opencv-python ≥ 4.8
- pygame ≥ 2.5
- numpy ≥ 1.24

## 위험 요소
1. **mediapipe 설치 실패**: pip가 Python 3.13에 연결 → `C:\Users\mintk\.pyenv\pyenv-win\versions\3.11.9\python.exe -m pip` 명시 사용
2. **한글 폰트**: Windows 기본 'malgun.ttf' 사용, 없으면 pygame 기본
3. **카메라 미연결**: 우아한 에러 메시지 출력 후 종료
