"""Local MCP server for X account actions."""

from __future__ import annotations

import os
from typing import Any

import requests
from mcp.server.fastmcp import FastMCP
from requests_oauthlib import OAuth1

API_BASE_URL = "https://api.x.com/2"
DEFAULT_TIMEOUT_SECONDS = 30
DEFAULT_USER_FIELDS = (
    "created_at,description,location,profile_image_url,protected,"
    "public_metrics,url,verified,verified_type"
)
PLUGIN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL_ENV_FILE = os.path.join(PLUGIN_DIR, ".env")


server = FastMCP(
    name="x-posting",
    instructions=(
        "Use this server for X account work. Publish posts, send Direct Messages, "
        "follow users, and unfollow users only after the user explicitly asks for "
        "that exact action. Drafting, strategy, or outreach planning alone is not "
        "permission to perform write actions."
    ),
)


def _read_env(*names: str) -> str | None:
    env_file_values = _read_local_env_file()
    for name in names:
        value = env_file_values.get(name)
        if value:
            return value

    for name in names:
        value = os.getenv(name)
        if value:
            return value

    # Codex child processes may not inherit freshly written user env vars
    # until the app restarts, so fall back to the Windows user registry.
    if os.name == "nt":
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Environment") as key:
                for name in names:
                    try:
                        value, _ = winreg.QueryValueEx(key, name)
                    except FileNotFoundError:
                        continue
                    if value:
                        return value
        except OSError:
            pass
    return None


def _read_local_env_file() -> dict[str, str]:
    values: dict[str, str] = {}
    try:
        with open(LOCAL_ENV_FILE, "r", encoding="utf-8") as handle:
            lines = handle.readlines()
    except FileNotFoundError:
        return values

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        name, value = stripped.split("=", 1)
        values[name.strip()] = value.strip().strip('"').strip("'")
    return values


def _oauth1_user_auth() -> OAuth1 | None:
    api_key = _read_env("X_API_KEY", "TWITTER_API_KEY")
    api_secret = _read_env("X_API_KEY_SECRET", "TWITTER_API_KEY_SECRET")
    access_token = _read_env("X_ACCESS_TOKEN", "TWITTER_ACCESS_TOKEN")
    access_secret = _read_env("X_ACCESS_TOKEN_SECRET", "TWITTER_ACCESS_TOKEN_SECRET")

    if api_key and api_secret and access_token and access_secret:
        return OAuth1(api_key, api_secret, access_token, access_secret)
    return None


def _auth_for_user_context() -> tuple[str, OAuth1 | None, dict[str, str]]:
    user_access_token = _read_env("X_USER_ACCESS_TOKEN", "TWITTER_USER_ACCESS_TOKEN")
    if user_access_token:
        return "oauth2_user_context", None, {"Authorization": f"Bearer {user_access_token}"}

    oauth1 = _oauth1_user_auth()
    if oauth1:
        return "oauth1_user_context", oauth1, {}

    raise RuntimeError(
        "Missing X user credentials. Set X_USER_ACCESS_TOKEN for an OAuth 2.0 "
        "user token, or set X_API_KEY, X_API_KEY_SECRET, X_ACCESS_TOKEN, and "
        "X_ACCESS_TOKEN_SECRET for OAuth 1.0a user context."
    )


def _auth_for_read() -> tuple[str, OAuth1 | None, dict[str, str]]:
    try:
        return _auth_for_user_context()
    except RuntimeError:
        app_bearer_token = _read_env("X_BEARER_TOKEN", "TWITTER_BEARER_TOKEN")
        if app_bearer_token:
            return "oauth2_app_bearer", None, {"Authorization": f"Bearer {app_bearer_token}"}
        raise


def _request(
    method: str,
    path: str,
    *,
    auth_kind: str,
    json_body: dict[str, Any] | None = None,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if auth_kind == "user":
        auth_name, auth, headers = _auth_for_user_context()
    elif auth_kind == "read":
        auth_name, auth, headers = _auth_for_read()
    else:
        raise ValueError(f"Unknown auth kind: {auth_kind}")

    url = f"{API_BASE_URL}{path}"
    response = requests.request(
        method,
        url,
        json=json_body,
        params=params,
        headers=headers,
        auth=auth,
        timeout=DEFAULT_TIMEOUT_SECONDS,
    )

    if not response.ok:
        detail = response.text.strip() or "<empty response body>"
        raise RuntimeError(
            f"X API request failed with status {response.status_code} using {auth_name}: {detail}"
        )

    return response.json()


def _get_me() -> dict[str, Any]:
    result = _request(
        "GET",
        "/users/me",
        auth_kind="user",
        params={"user.fields": DEFAULT_USER_FIELDS},
    )
    return result.get("data", {})


def _clean_username(username: str) -> str:
    cleaned = username.strip().lstrip("@")
    if not cleaned:
        raise ValueError("Username must not be empty.")
    return cleaned


def _pagination_params(
    *,
    max_results: int,
    pagination_token: str | None,
    user_fields: str | None = None,
) -> dict[str, Any]:
    if max_results < 1 or max_results > 1000:
        raise ValueError("max_results must be between 1 and 1000.")

    params: dict[str, Any] = {
        "max_results": max_results,
        "user.fields": user_fields or DEFAULT_USER_FIELDS,
    }
    if pagination_token:
        params["pagination_token"] = pagination_token
    return params


@server.tool(
    name="check_x_connection",
    description="Check whether the configured X credentials can access the authenticated user.",
)
def check_x_connection() -> dict[str, Any]:
    me = _get_me()
    return {
        "ok": True,
        "authenticated_user": me,
    }


@server.tool(
    name="get_authenticated_user",
    description="Get the connected X account profile.",
)
def get_authenticated_user() -> dict[str, Any]:
    return {
        "ok": True,
        "user": _get_me(),
    }


@server.tool(
    name="get_user_by_username",
    description="Look up an X user by username. Accepts usernames with or without @.",
)
def get_user_by_username(username: str) -> dict[str, Any]:
    cleaned = _clean_username(username)
    result = _request(
        "GET",
        f"/users/by/username/{cleaned}",
        auth_kind="read",
        params={"user.fields": DEFAULT_USER_FIELDS},
    )
    return {
        "ok": True,
        "user": result.get("data"),
        "raw": result,
    }


@server.tool(
    name="get_users_by_usernames",
    description="Look up multiple X users by username. Accepts usernames with or without @.",
)
def get_users_by_usernames(usernames: list[str]) -> dict[str, Any]:
    cleaned = [_clean_username(username) for username in usernames]
    if len(cleaned) > 100:
        raise ValueError("X supports looking up at most 100 usernames per request.")

    result = _request(
        "GET",
        "/users/by",
        auth_kind="read",
        params={
            "usernames": ",".join(cleaned),
            "user.fields": DEFAULT_USER_FIELDS,
        },
    )
    return {
        "ok": True,
        "users": result.get("data", []),
        "raw": result,
    }


@server.tool(
    name="get_followers",
    description="Get followers for a user ID, with optional pagination token.",
)
def get_followers(
    user_id: str,
    max_results: int = 100,
    pagination_token: str | None = None,
) -> dict[str, Any]:
    result = _request(
        "GET",
        f"/users/{user_id}/followers",
        auth_kind="read",
        params=_pagination_params(
            max_results=max_results,
            pagination_token=pagination_token,
        ),
    )
    return {
        "ok": True,
        "followers": result.get("data", []),
        "meta": result.get("meta", {}),
        "raw": result,
    }


@server.tool(
    name="get_following",
    description="Get accounts a user ID follows, with optional pagination token.",
)
def get_following(
    user_id: str,
    max_results: int = 100,
    pagination_token: str | None = None,
) -> dict[str, Any]:
    result = _request(
        "GET",
        f"/users/{user_id}/following",
        auth_kind="read",
        params=_pagination_params(
            max_results=max_results,
            pagination_token=pagination_token,
        ),
    )
    return {
        "ok": True,
        "following": result.get("data", []),
        "meta": result.get("meta", {}),
        "raw": result,
    }


@server.tool(
    name="post_tweet",
    description=(
        "Publish a post to X from the configured account. "
        "Only use this after the user explicitly asks to post."
    ),
)
def post_tweet(
    text: str,
    reply_to_id: str | None = None,
    quote_tweet_id: str | None = None,
    media_ids: list[str] | None = None,
    poll_options: list[str] | None = None,
    poll_duration_minutes: int | None = None,
) -> dict[str, Any]:
    cleaned_text = text.strip()
    if not cleaned_text:
        raise ValueError("Post text must not be empty.")

    payload: dict[str, Any] = {"text": cleaned_text}

    if reply_to_id:
        payload["reply"] = {"in_reply_to_tweet_id": reply_to_id}

    if quote_tweet_id:
        payload["quote_tweet_id"] = quote_tweet_id

    if media_ids:
        payload["media"] = {"media_ids": media_ids}

    if poll_options:
        if len(poll_options) < 2 or len(poll_options) > 4:
            raise ValueError("poll_options must contain between 2 and 4 entries.")
        if poll_duration_minutes is None:
            raise ValueError("poll_duration_minutes is required when poll_options are provided.")
        payload["poll"] = {
            "options": poll_options,
            "duration_minutes": poll_duration_minutes,
        }

    result = _request("POST", "/tweets", auth_kind="user", json_body=payload)
    data = result.get("data", {})
    return {
        "ok": True,
        "tweet_id": data.get("id"),
        "text": data.get("text"),
        "raw": result,
    }


@server.tool(
    name="delete_tweet",
    description=(
        "Delete a post from the connected X account. "
        "Only use this after the user explicitly asks to delete the post."
    ),
)
def delete_tweet(tweet_id: str) -> dict[str, Any]:
    result = _request("DELETE", f"/tweets/{tweet_id}", auth_kind="user")
    return {
        "ok": True,
        "deleted": result.get("data", {}).get("deleted"),
        "raw": result,
    }


@server.tool(
    name="send_direct_message",
    description=(
        "Send a Direct Message to an X user by participant/user ID. "
        "Only use this after the user explicitly asks to send that DM."
    ),
)
def send_direct_message(
    participant_id: str,
    text: str,
    media_ids: list[str] | None = None,
) -> dict[str, Any]:
    cleaned_text = text.strip()
    if not cleaned_text:
        raise ValueError("DM text must not be empty.")

    payload: dict[str, Any] = {"text": cleaned_text}
    if media_ids:
        payload["attachments"] = [{"media_id": media_id} for media_id in media_ids]

    result = _request(
        "POST",
        f"/dm_conversations/with/{participant_id}/messages",
        auth_kind="user",
        json_body=payload,
    )
    data = result.get("data", {})
    return {
        "ok": True,
        "dm_conversation_id": data.get("dm_conversation_id"),
        "dm_event_id": data.get("dm_event_id"),
        "raw": result,
    }


@server.tool(
    name="follow_user",
    description=(
        "Follow an X user from the connected account by target user ID. "
        "Only use this after the user explicitly asks to follow that account."
    ),
)
def follow_user(target_user_id: str) -> dict[str, Any]:
    me = _get_me()
    source_user_id = me.get("id")
    if not source_user_id:
        raise RuntimeError("Could not determine authenticated X user ID.")

    result = _request(
        "POST",
        f"/users/{source_user_id}/following",
        auth_kind="user",
        json_body={"target_user_id": target_user_id},
    )
    data = result.get("data", {})
    return {
        "ok": True,
        "source_user_id": source_user_id,
        "target_user_id": target_user_id,
        "following": data.get("following"),
        "pending_follow": data.get("pending_follow"),
        "raw": result,
    }


@server.tool(
    name="unfollow_user",
    description=(
        "Unfollow an X user from the connected account by target user ID. "
        "Only use this after the user explicitly asks to unfollow that account."
    ),
)
def unfollow_user(target_user_id: str) -> dict[str, Any]:
    me = _get_me()
    source_user_id = me.get("id")
    if not source_user_id:
        raise RuntimeError("Could not determine authenticated X user ID.")

    result = _request(
        "DELETE",
        f"/users/{source_user_id}/following/{target_user_id}",
        auth_kind="user",
    )
    data = result.get("data", {})
    return {
        "ok": True,
        "source_user_id": source_user_id,
        "target_user_id": target_user_id,
        "following": data.get("following"),
        "raw": result,
    }


if __name__ == "__main__":
    server.run(transport="stdio")
