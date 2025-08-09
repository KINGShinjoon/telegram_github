module.exports = {
    apps: [
      {
        name: "github-oundlinks",
        script: "app.py",
        cwd: "/home/cnits/server/github/oundlink",              // 실제 경로
        interpreter: "/home/cnits/server/github/oundlink/.venv/bin/python",
        env: { TELEGRAM_BOT_TOKEN: "8361581906:AAGnyatj3JwQaS7Fyrore3t3QS9ufQjyzlU",
          TELEGRAM_CHAT_ID: "-4844723423",
          HOST: "0.0.0.0", PORT: 6000 }
      }
    ]
  }