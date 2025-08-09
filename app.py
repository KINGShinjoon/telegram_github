import hashlib
import hmac
import os
import html
from typing import Any, Dict, Optional

from flask import Flask, Request, abort, jsonify, request
from dotenv import load_dotenv

from telegram_client import send_telegram_message


load_dotenv()

app = Flask(__name__)


def _get_env_set(name: str) -> set[str]:
    raw: Optional[str] = os.getenv(name)
    if not raw:
        return set()
    return {item.strip() for item in raw.split(",") if item.strip()}


def _verify_github_signature(req: Request) -> bool:
    secret = os.getenv("GITHUB_WEBHOOK_SECRET")
    if not secret:
        # 보안을 위해 secret 설정을 권장. 미설정 시 서명 검증을 건너뜀
        return True

    signature_header = req.headers.get("X-Hub-Signature-256", "")
    if not signature_header.startswith("sha256="):
        return False

    digest = hmac.new(secret.encode("utf-8"), req.data, hashlib.sha256).hexdigest()
    expected = f"sha256={digest}"
    return hmac.compare_digest(signature_header, expected)


def _esc(value: Optional[str]) -> str:
    return html.escape(value or "", quote=False)


@app.get("/")
@app.get("/health" )
def health_check():
    return jsonify({"ok": True}), 200


@app.route("/github/webhook", methods=["POST", "GET"])
def github_webhook():
    if request.method == "GET":
        return jsonify({"ok": True, "message": "GitHub webhook endpoint"}), 200

    if not _verify_github_signature(request):
        abort(401, description="Invalid signature")

    event = request.headers.get("X-GitHub-Event", "unknown")
    payload: Dict[str, Any] = request.get_json(silent=True) or {}

    repository = payload.get("repository", {})
    repo_full_name = repository.get("full_name") or ""

    allowed_repos = _get_env_set("ALLOWED_REPOS")
    if allowed_repos and repo_full_name not in allowed_repos:
        # 허용되지 않은 저장소는 무시 (200으로 응답하여 재시도 방지)
        return jsonify({"ok": True, "skipped": True, "reason": "repo_not_allowed"}), 200

    text = _format_message(event, payload)
    if not text:
        return jsonify({"ok": True, "skipped": True, "reason": "event_not_supported"}), 200

    sent = send_telegram_message(text)
    return jsonify({"ok": bool(sent)}), 200 if sent else 500


def _format_message(event: str, payload: Dict[str, Any]) -> Optional[str]:
    if event == "push":
        return _format_push(payload)
    if event == "pull_request":
        return _format_pull_request(payload)
    if event == "issues":
        return _format_issue(payload)
    if event == "release":
        return _format_release(payload)

    # 필요시 다른 이벤트 추가 가능
    return _format_generic(event, payload)


def _format_push(payload: Dict[str, Any]) -> Optional[str]:
    commits = payload.get("commits", [])

    # 요청사항: '업로드 한 사람', '업로드 제목', '수정된 개수'만 전송 (주소/레포/브랜치 제거)
    lines: list[str] = []

    for commit in commits[:10]:  # 너무 길어지지 않도록 최대 10개로 제한
        title = _esc((commit.get("message") or "").strip().split("\n")[0])
        author = _esc(((commit.get("author") or {}) or {}).get("name", ""))

        added = commit.get("added", []) or []
        removed = commit.get("removed", []) or []
        modified = commit.get("modified", []) or []
        # 변경된 파일 수(추가/삭제/수정 포함, 중복 제거)
        changed_files = {*(added or []), *(removed or []), *(modified or [])}
        changed_count = len(changed_files)

        lines.append(
            "\n".join(
                [
                    f"• 업로드 한 사람: <b>{author}</b>",
                    f"• 업로드 제목: {title}",
                    f"• 수정된 개수: <b>{changed_count}</b>",
                ]
            )
        )

        # 커밋 블록 간 구분을 위해 빈 줄 추가
        lines.append("")

    # 마지막에 추가된 빈 줄 제거
    if lines and lines[-1] == "":
        lines.pop()

    return "\n".join(lines)


def _format_pull_request(payload: Dict[str, Any]) -> Optional[str]:
    repo = payload.get("repository", {})
    repo_name = _esc(repo.get("full_name", ""))

    pr = payload.get("pull_request", {})
    action = _esc(payload.get("action", ""))
    number = _esc(str(pr.get("number") or payload.get("number") or ""))
    title = _esc(pr.get("title", ""))
    user = _esc((pr.get("user", {}) or {}).get("login", ""))
    url = _esc(pr.get("html_url", ""))

    return (
        f"<b>PR</b> {action} in <b>{repo_name}</b>\n"
        f"#{number} {title} — by {user}\n"
        f"{url}"
    )


def _format_issue(payload: Dict[str, Any]) -> Optional[str]:
    repo = payload.get("repository", {})
    repo_name = _esc(repo.get("full_name", ""))

    issue = payload.get("issue", {})
    action = _esc(payload.get("action", ""))
    number = _esc(str(issue.get("number") or payload.get("number") or ""))
    title = _esc(issue.get("title", ""))
    user = _esc((issue.get("user", {}) or {}).get("login", ""))
    url = _esc(issue.get("html_url", ""))

    return (
        f"<b>Issue</b> {action} in <b>{repo_name}</b>\n"
        f"#{number} {title} — by {user}\n"
        f"{url}"
    )


def _format_release(payload: Dict[str, Any]) -> Optional[str]:
    repo = payload.get("repository", {})
    repo_name = _esc(repo.get("full_name", ""))

    release = payload.get("release", {})
    action = _esc(payload.get("action", ""))
    tag = _esc(release.get("tag_name", ""))
    name = _esc(release.get("name") or release.get("tag_name", ""))
    url = _esc(release.get("html_url", ""))

    return (
        f"<b>Release</b> {action} in <b>{repo_name}</b>\n"
        f"{name} ({tag})\n"
        f"{url}"
    )


def _format_generic(event: str, payload: Dict[str, Any]) -> Optional[str]:
    repo = payload.get("repository", {})
    repo_name = _esc(repo.get("full_name", ""))
    sender = _esc((payload.get("sender", {}) or {}).get("login", ""))
    url = _esc(payload.get("html_url") or repo.get("html_url") or "")

    if not repo_name:
        return None

    return (
        f"<b>{_esc(event)}</b> in <b>{repo_name}</b> — by {sender}\n"
        f"{url}"
    )


if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "6000"))
    app.run(host=host, port=port)
