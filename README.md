## GitHub → Telegram 알림 웹훅 서버

Flask 기반 웹훅 서버로 GitHub 이벤트를 받아 텔레그램으로 전달합니다.

### 1) 준비물
- Python 3.10+
- 텔레그램 봇 토큰, 채팅 ID
- GitHub Webhook Secret

### 2) 설치 및 실행
```bash
# Windows PowerShell 예시
python -m venv venv
./venv/Scripts/Activate.ps1
pip install -r requirements.txt

# 환경변수 파일 작성
copy .env.example .env  # 또는 수동으로 .env 생성 후 값 채우기

# 서버 실행
python app.py
# 기본: http://localhost:5000
```

### 3) .env 설정
`.env.example` 참고
- `TELEGRAM_BOT_TOKEN`: BotFather로 생성한 봇 토큰
- `TELEGRAM_CHAT_ID`: 수신할 채팅 ID (개인/그룹)
- `GITHUB_WEBHOOK_SECRET`: GitHub 웹훅 생성 시 동일하게 입력할 비밀키
- `ALLOWED_REPOS`: 허용할 저장소 `owner/repo` 목록 (없으면 모든 저장소 허용)
- `HOST`, `PORT`: 바인딩 옵션

채팅 ID 얻는 법(간단): 텔레그램에서 `@userinfobot` 사용 또는 봇에 메시지 전송 후 `getUpdates`를 사용해 chat.id 확인.

### 4) GitHub Webhook 설정
- Repository → Settings → Webhooks → Add webhook
- Payload URL: `http://YOUR_PUBLIC_HOST:5000/github/webhook`
- Content type: `application/json`
- Secret: `.env`의 `GITHUB_WEBHOOK_SECRET`와 동일
- 이벤트: `Just the push event` 또는 `Let me select individual events` 후 `push`, `pull_request`, `issues`, `release` 선택

### 5) 동작 개요
- 서명 검증: `X-Hub-Signature-256`를 `GITHUB_WEBHOOK_SECRET`으로 HMAC-SHA256 검증
- 저장소 필터: `ALLOWED_REPOS`에 지정된 `owner/repo`만 전송
- 지원 이벤트: push, pull_request, issues, release (기타는 요약 전송)

### 6) 배포 팁
- 로컬 테스트 후 포트 포워딩 또는 ngrok/Cloudflare Tunnel로 공개 주소 확보
- 운영 환경에서는 `GITHUB_WEBHOOK_SECRET` 필수 설정 권장

---
License: MIT
