# 코로 잇는 수의 순서 (Nose Number Connect) - Web Version

이 프로젝트는 웹캠 및 브라우저 기반으로 동작하도록 변환된 **코로 잇는 수의 순서** 게임입니다. 기존 파이썬 데스크톱 버전의 모든 게임 기능과 레벨이 브라우저용으로 완벽하게 이식되었습니다.

## 주요 특징
- **브라우저 네이티브**: 추가적인 프로그램 설치 없이 크롬이나 사파리 등 현대적인 웹 브라우저에서 바로 동작합니다.
- **MediaPipe WebAssembly**: Google MediaPipe Tasks-Vision 라이브러리를 CDN에서 다운로드하여 웹브라우저에서 직접 실시간 얼굴(코끝) 및 양손(검지끝) 인식을 수행합니다.
- **LocalStorage 기록 저장**: 플레이 결과(이름, 날짜, 클리어 시간, 별점, 실수 횟수)는 브라우저 내부 LocalStorage에 안전하게 보관되며 관리자 모드에서 확인할 수 있습니다.
- **마우스 & 터치 폴백 지원**: 카메라가 없는 환경에서도 마우스나 터치스크린 움직임으로 게임을 직접 테스트하고 플레이할 수 있습니다.

---

## 로컬 실행 방법

브라우저의 보안 정책상 웹캠 API(getUserMedia)는 **localhost** 또는 **HTTPS 보안 연결** 상태에서만 작동합니다. 따라서 단순히 `index.html` 파일을 더블클릭해서 열지 않고, 가벼운 로컬 웹 서버를 실행하여 접속해야 합니다.

### 방법 1: Python 사용 (가장 간단함)
PowerShell 또는 터미널을 열고 프로젝트의 `/web` 디렉토리로 이동한 뒤 아래 명령을 실행합니다:

```bash
cd web
python -m http.server 8000
```
웹 브라우저를 열고 `http://localhost:8000`에 접속합니다.

### 방법 2: Node.js (npx) 사용
Node.js가 설치되어 있는 경우:

```bash
npx serve web
```
화면에 출력되는 주소(`http://localhost:3000` 등)로 접속합니다.

---

## Vercel 배포 방법

이 웹 어플리케이션은 순수 정적 파일(HTML, CSS, JS)로만 이루어져 있어 Vercel에 단 몇 초 만에 무료로 배포할 수 있습니다.

1. **GitHub 저장소에 푸시**: 이 프로젝트(SequenceNumber)를 본인의 GitHub 저장소에 푸시합니다.
2. **Vercel 로그인 및 프로젝트 생성**: [Vercel](https://vercel.com)에 로그인한 뒤 **Add New > Project**를 누르고 해당 GitHub 저장소를 가져옵니다.
3. **루트 디렉토리 설정 (중요)**:
   - Configure Project 설정 화면에서 **Root Directory**를 `web`으로 설정합니다.
   - (Vercel이 전체 프로젝트 루트가 아닌 `web` 폴더 내부의 `index.html`을 기준으로 빌드하고 서빙할 수 있도록 해줍니다.)
4. **배포**: **Deploy** 버튼을 누릅니다.
5. Vercel이 배포 완료 후 자동으로 HTTPS 주소를 생성해 주며, 해당 주소로 접속하면 즉시 웹캠을 활용해 플레이할 수 있습니다!
