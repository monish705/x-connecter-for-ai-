# Setup

This project is a local MCP connector for X. It lets an AI agent use your own X account credentials for guarded actions such as posting, sending Direct Messages, looking up users, and researching followers.

Write actions are intentionally explicit. The connector is built so an agent should draft first and only post, DM, follow, unfollow, or delete after the account owner clearly asks for that action.

## 1. Create an X developer app

1. Open https://console.x.com/.
2. Create a Project and App.
3. Enable user authentication.
4. Set app permissions to the minimum you need:
   - Read for lookups only.
   - Read and write for posting/following.
   - Read and write and Direct message for DMs.
5. If asked for a callback URL, use a local callback while testing:

```text
http://127.0.0.1:3000/callback
```

6. Add a website URL. For local testing you can use:

```text
http://127.0.0.1:3000
```

## 2. Install dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 3. Configure credentials

For OAuth 1.0a user context, run:

```powershell
python .\scripts\setup_x_oauth1_env.py
```

Paste:

- Consumer/API Key
- Consumer/API Key Secret
- Access Token
- Access Token Secret

The helper writes `plugins/x/.env` when run from this repository layout, or `.env` inside this connector folder when run standalone. `.env` is ignored by git.

You can also copy `.env.example` to `.env` and fill the values manually.

## 4. Test read access

This does not post anything:

```powershell
python .\scripts\check_x_connection.py
```

If it prints your username and user ID, authentication works.

## 5. Enable in Codex

This repository is structured as a Codex plugin:

- `.codex-plugin/plugin.json`
- `.mcp.json`
- `skills/x-posting/SKILL.md`
- `scripts/x_mcp_server.py`

Load or install the plugin in Codex, then ask the agent to draft, research, post, DM, follow, or unfollow. The skill file tells the agent not to perform write actions without explicit permission.

## Notes

- X API write calls can fail if your developer account has no credits or the app tier does not allow the endpoint.
- Do not use OCR for secrets. Use the X console Copy buttons.
- Rotate any token that was pasted into chat, screenshots, or shared documents.
- This project does not implement spam, bulk unsolicited DMs, or platform-limit evasion.
