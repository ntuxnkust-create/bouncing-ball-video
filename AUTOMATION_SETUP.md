# OddlyFlow daily Shorts — setup and limitations

Status: automation source code only. It will NOT publish until the workflow is merged into the repository default branch, configured with credentials, and permitted by YouTube.

## Schedule

GitHub Actions cron runs at **09:00 UTC = 17:00 Asia/Taipei**. Rendering and upload must finish **before 11:00 UTC = 19:00 Asia/Taipei**. The YouTube API uploads privately with `status.publishAt` set to the same day's 11:00 UTC, at which point YouTube may publish it automatically.

GitHub scheduled workflows run only from the repository's **default branch** and can be delayed or skipped. A timer is not a guaranteed exact-time delivery SLA. This repository's default branch is currently `main`. Merge this branch into `main` only after inspecting the proposed changes. The workflow checkout specifically reads the automation branch so it can use the stable renderers; if the feature branch is deleted later, update the checkout ref.

## What is automatic

- Rotation of three existing renderers: space emoji, ocean emoji and rainbow marble. With OPENAI_API_KEY present, AI chooses among these approved renderers; without it the schedule rotates deterministically.
- Changing random seeds for emoji scenarios; optional AI-assisted **English title and description** when `OPENAI_API_KEY` is present. Without it, metadata uses a safe template.
- Video render (30s, 1080x1920, 30fps), H.264/AAC verification and full decode.
- Upload as private with scheduled-public time (19:00 Taipei).
- Fail closed on missing video, failed tests, missing YouTube credentials, or missed publication time.

**Not implemented**: AI coding brand-new animation engines every day. Three rotating templates are NOT guaranteed to be sufficiently different or original for YouTube monetization; keep expanding genuine designs and review channel quality periodically. The program may fail for some seed values or exceed runner time; failed jobs publish nothing. AI-generated metadata is optional, not AI video creation.

## Google Cloud / YouTube OAuth (user action required)

1. Open https://console.cloud.google.com/ and create/select a Google Cloud project.
2. Enable **YouTube Data API v3**, configure OAuth consent screen, and create an OAuth **Desktop** client. If in Testing mode, authorize a test user; note Testing refresh-token restrictions can cause scheduled jobs to stop working, so review OAuth publishing and production requirements.
3. Download the OAuth client JSON to your own computer. **Never commit it.**
4. Local setup: `python -m pip install -r requirements-automation.txt`, then:
   `python -m oddlyflow_auto.oauth_setup --client-secret /path/to/client_secret.json`.
5. In the opened browser, choose the Google account that owns the **OddlyFlow** channel, verify the account/channel, and approve uploading. The script prints OAuth authorized-user JSON including a refresh token.
6. Under GitHub Repository → **Settings → Secrets and variables → Actions**, add the full JSON as repository secret named `YOUTUBE_OAUTH_TOKEN_JSON`. Never share the token in chats or screenshots.
7. Optionally add `OPENAI_API_KEY` for AI-generated metadata. Obtain an API key from https://platform.openai.com/api-keys, set API billing/usage limits, and put the key in a GitHub Actions Secret. ChatGPT Plus subscription does not include API usage. Without it, video creation still works with preset text.
8. In GitHub → Actions, check the **OddlyFlow daily Shorts** workflow. Run once manually (`workflow_dispatch`) before relying on its schedule. Manual runs also compute today's 19:00; a run after that time correctly aborts publishing.
9. According to current YouTube API documentation, uploads from unverified API projects are not restricted to private viewing. OAuth consent may still require a verification process, and YouTube may delay/reject processing. A successful upload is **not** proof the scheduled public release occurred.
10. Monitor GitHub Actions status and YouTube Studio for actual visibility. Use a dedicated project and revoke access immediately if compromised.

## Security

Use only GitHub Actions Secrets for credentials. Never commit `client_secret.json`, `token.json`, or credentials printed by the authorization script. Do not allow AI-generated shell code from metadata to execute. The AI only supplies short title/description fields.

## Important operational caveats

- **Do not merge/enable the public schedule until OAuth is configured and Google API project permissions are adequate.**
- Public publishing remains subject to Google OAuth consent and YouTube platform policies; verify a scheduled upload with your channel before relying on fully autonomous publishing.
- The workflow has 110-minute timeout; costly 1080p rendering may not complete before the publication time.
- YouTube upload API has quota and rate limits and OAuth tokens can expire or be revoked. Retry must be carefully managed to avoid duplicate uploads.
- `selfDeclaredMadeForKids: false` reflects this channel's general-audience positioning; review and change if you target children.
- Each successful job stores non-sensitive diagnostics in Actions artifacts. Media itself is **not** stored as a GitHub artifact by default.
- The existing repository is **public**: please review its contents and avoid placing any secrets in files or logs.

## Local smoke-test without uploading

```bash
python -m unittest tests.test_oddlyflow_auto -v
python -m oddlyflow_auto.daily
# When a validated manifest exists, the following only prints scheduled metadata:
python -m oddlyflow_auto.youtube --manifest outputs/daily/manifest.json --dry-run
```
