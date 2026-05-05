---
name: x-posting
description: Work with the connected X account, including posting, DMs, lookups, followers, and follows after explicit user instructions for write actions.
---

# X Account Connector

Use this skill when the user wants to work with their connected X account.

## Rules

- Do not call `post_tweet` unless the user explicitly asks to publish, post, or tweet.
- Do not call `send_direct_message` unless the user explicitly asks to send a DM to a specific person/account.
- Do not call `follow_user`, `unfollow_user`, or `delete_tweet` unless the user explicitly asks for that exact action.
- If the user is still brainstorming or revising wording, stay in draft mode.
- If post or DM wording is ambiguous, show the proposed final text before sending.
- Treat the connected X account as sensitive. Do not invent credentials or claim the plugin is connected unless the tool succeeds.
- Do not assist with spam, deceptive engagement, bulk unsolicited DMs, or evading X platform limits.

## Available tools

- `post_tweet`
  - Required: `text`
  - Optional: `reply_to_id`, `quote_tweet_id`, `media_ids`, `poll_options`, `poll_duration_minutes`
- `delete_tweet`
  - Required: `tweet_id`
- `send_direct_message`
  - Required: `participant_id`, `text`
  - Optional: `media_ids`
- `get_authenticated_user`
- `check_x_connection`
- `get_user_by_username`
- `get_users_by_usernames`
- `get_followers`
- `get_following`
- `follow_user`
- `unfollow_user`

## Credential expectations

The local MCP server reads credentials from environment variables:

- OAuth 1.0a user context: `X_API_KEY`, `X_API_KEY_SECRET`, `X_ACCESS_TOKEN`, `X_ACCESS_TOKEN_SECRET`
- OAuth 2.0 user context: `X_USER_ACCESS_TOKEN`
- App-only read fallback: `X_BEARER_TOKEN`

For full account actions, the OAuth 2.0 token should include `tweet.read`, `tweet.write`, `users.read`, `follows.read`, `follows.write`, `dm.read`, and `dm.write` as needed.

## Suggested workflow

1. Use lookup and follower tools for research or network planning.
2. Draft or refine posts and DMs with the user.
3. Confirm final wording when needed.
4. Call write tools only after an explicit action instruction.
5. Report returned post, DM, or follow status IDs back to the user.
