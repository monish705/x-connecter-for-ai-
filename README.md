# X Connector for AI

X Connector for AI is a local MCP/Codex plugin that lets an AI agent work with your own X account credentials.

It can draft and, after explicit approval, publish posts, send Direct Messages, look up users, inspect followers/following, and follow or unfollow accounts. It is designed for account-owner-approved workflows, not spam or automation abuse.

## What it includes

- `post_tweet` and `delete_tweet` tools for managing posts
- `send_direct_message` for one-to-one DMs by X user ID
- `get_authenticated_user`, `get_user_by_username`, and `get_users_by_usernames`
- `get_followers` and `get_following` for network research
- `follow_user` and `unfollow_user` for explicit follow actions
- guardrail skill that keeps planning/drafting separate from writes
- local plugin manifest and MCP wiring for Codex

## Quick start

```powershell
git clone https://github.com/monish705/x-connecter-for-ai-.git
cd x-connecter-for-ai-
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python .\scripts\setup_x_oauth1_env.py
python .\scripts\check_x_connection.py
```

See [docs/SETUP.md](docs/SETUP.md) for the full setup guide.

## Setup

Create an X developer app at [console.x.com](https://console.x.com/), then set credentials in the environment used by Codex before loading the plugin.

### Recommended: OAuth 2.0 user token

Set:

- `X_USER_ACCESS_TOKEN`

The token must be for your own X account, not app-only auth. Configure the X app for user authentication and grant only the scopes you actually want:

- `tweet.read`
- `tweet.write`
- `users.read`
- `follows.read`
- `follows.write`
- `dm.read`
- `dm.write`
- `offline.access` if you want refresh-token based long-running access outside a short session

### OAuth 1.0a user context

For posting and some legacy user-context actions, you can set:

- `X_API_KEY`
- `X_API_KEY_SECRET`
- `X_ACCESS_TOKEN`
- `X_ACCESS_TOKEN_SECRET`

On Windows, you can run:

```powershell
python .\scripts\setup_x_oauth1_env.py
```

The helper prompts for the values and stores them as user environment variables.

### App bearer token for read-only lookup

For public user/follower lookup only, you can set:

- `X_BEARER_TOKEN`

This is app-only and will not work for posting, DMs, follows, or account-specific actions.

## X Developer Console checklist

1. Go to [console.x.com](https://console.x.com/) and create or open a Project and App.
2. In the App authentication settings, enable user authentication.
3. Choose permissions matching your intended use. For DMs, X requires read/write and Direct Message access.
4. Add a callback/redirect URI if the console asks for one. For local/manual OAuth testing, a localhost callback such as `http://127.0.0.1:3000/callback` is typical.
5. Generate or complete the OAuth flow for a user access token.
6. Put the token into `X_USER_ACCESS_TOKEN` in the environment used by Codex, then restart/reload Codex so the MCP server inherits it.

## Test without posting

Run:

```powershell
python .\scripts\check_x_connection.py
```

If credentials are valid, it prints the connected username and user ID.

## Files

- `.codex-plugin/plugin.json`
- `.mcp.json`
- `scripts/x_mcp_server.py`
- `skills/x-posting/SKILL.md`

## Notes

- Post creation uses `POST https://api.x.com/2/tweets`.
- DM sending uses `POST https://api.x.com/2/dm_conversations/with/:participant_id/messages`.
- Follows use `POST /2/users/:id/following` and `DELETE /2/users/:source_user_id/following/:target_user_id`.
- It supports text posts plus optional reply, quote, media ids, and poll fields.
- Media upload is not implemented in this plugin.
- The connector does not automate spam, bulk messaging, or growth hacks. Use it for explicit, account-owner-approved actions.
- X can return `402 CreditsDepleted` when your developer account or API tier has no credits for a write endpoint. That means authentication works, but the X account needs API credits or a plan that allows the endpoint.
