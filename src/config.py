"""게임 설정 및 상수"""

# 화면 해상도
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60

# 카메라 해상도
CAM_WIDTH = 640
CAM_HEIGHT = 480

# 색상 (RGB)
COLOR_BG = (20, 24, 40)
COLOR_WHITE = (245, 245, 250)
COLOR_BLACK = (15, 15, 20)
COLOR_PRIMARY = (70, 140, 240)       # 파랑
COLOR_ACCENT = (255, 180, 60)        # 주황 (다음 점 강조)
COLOR_SUCCESS = (90, 200, 110)       # 초록 (연결됨)
COLOR_DANGER = (235, 80, 90)         # 빨강 (오답)
COLOR_HIGHLIGHT = (255, 240, 100)    # 노랑 (호버)
COLOR_LINE = (180, 220, 255)         # 연결선
COLOR_DIM = (90, 100, 130)
COLOR_OVERLAY = (0, 0, 0, 140)

# 점(Dot) 설정
DOT_RADIUS = 50
DOT_HIT_RADIUS = 70                 # 코 커서 충돌 판정용 (시각 반경보다 넉넉)
DOT_FONT_SIZE = 38
DOT_MIN_DISTANCE = 160              # 점 사이 최소 거리 (HIT 반경 고려)
DOT_MARGIN = 90                     # 화면 가장자리 여백

# 코 커서
CURSOR_RADIUS = 14
CURSOR_OUTER_RADIUS = 28

# 홀드 게이지 (점 위에 머무는 시간)
HOLD_DURATION = 0.7                 # 초
UI_HOLD_DURATION = 0.8              # UI 메뉴 선택용 홀드 시간 (초)
HOLD_RING_THICKNESS = 6

# 폰트 크기
FONT_TITLE = 64
FONT_HEADER = 48
FONT_BODY = 28
FONT_SMALL = 22
FONT_HUD = 32

# 한글 폰트 후보 (Windows 기준)
KOREAN_FONT_CANDIDATES = [
    "malgungothic",
    "malgun",
    "nanumgothic",
    "applegothic",
    "arial",
]

# 게임 상태
STATE_MENU = "menu"
STATE_LEVEL_SELECT = "level_select"
STATE_HELP = "help"
STATE_COUNTDOWN = "countdown"
STATE_PLAYING = "playing"
STATE_PAUSED = "paused"
STATE_LEVEL_CLEAR = "level_clear"
STATE_GAME_OVER = "game_over"
STATE_NO_FACE = "no_face"
STATE_QUIZ = "quiz"
STATE_QUIZ_CLEAR = "quiz_clear"

# 레벨 정의
# mode: "asc" (오름차순), "desc" (내림차순)
# range_type: "single" (한 자리), "double" (두 자리), "triple" (세 자리)
# step: 1 = 연속, 10 = 10씩, 100 = 100씩
LEVELS = [
    {
        "id": 1,
        "name": "1단계: 따라하기",
        "description": "1부터 차례대로 5개 점을 이어보세요.",
        "count": 5,
        "range_type": "single",
        "mode": "asc",
        "step": 1,
        "time_limit": None,
    },
    {
        "id": 2,
        "name": "2단계: 두 자리 수",
        "description": "두 자리 수를 작은 수부터 큰 수까지 이어보세요.",
        "count": 5,
        "range_type": "double",
        "mode": "asc",
        "step": 1,
        "time_limit": None,
    },
    {
        "id": 3,
        "name": "3단계: 세 자리 수 차례대로",
        "description": "세 자리 수를 차례대로 이어보세요.",
        "count": 7,
        "range_type": "triple",
        "mode": "asc",
        "step": 1,
        "time_limit": None,
    },
    {
        "id": 4,
        "name": "4단계: 시간 도전! (60초)",
        "description": "60초 안에 세 자리 수를 차례대로 이어보세요.",
        "count": 7,
        "range_type": "triple",
        "mode": "asc",
        "step": 1,
        "time_limit": 60.0,
    },
    {
        "id": 5,
        "name": "5단계: 거꾸로 세기 (45초)",
        "description": "큰 수부터 작은 수까지 거꾸로 이어보세요.",
        "count": 8,
        "range_type": "triple",
        "mode": "desc",
        "step": 1,
        "time_limit": 45.0,
    },
    {
        "id": 6,
        "name": "6단계: 뛰어 세기 (30초)",
        "description": "10씩 또는 100씩 뛰어 세며 이어보세요.",
        "count": 10,
        "range_type": "triple",
        "mode": "asc",
        "step": 10,            # 10 또는 100 중 랜덤
        "time_limit": 30.0,
    },
]

# 별점 기준 (전체 시간 대비 사용 비율)
STAR_THRESHOLDS = [0.5, 0.75, 1.0]   # 50% 이하 = 3별, 75% 이하 = 2별, 그 외 = 1별
