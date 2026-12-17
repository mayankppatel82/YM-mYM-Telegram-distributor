# Yuvak–Yuvati Telegram message copier

This bot copies Swami's standalone text, audio and voice messages from one Telegram group to another. It uses Telegram's `copyMessage` method, so media is not downloaded/re-uploaded and copied messages do not show a forwarded-from header.

## Files
- `main.py` — bot
- `requirements.txt` — Python dependency
- `render.yaml` — optional Render background-worker blueprint

## 1. Create the bot
1. In Telegram, open `@BotFather`.
2. Send `/newbot` and follow the prompts.
3. Save the token securely. Never share it in a group or commit it to source control.
4. In `@BotFather`, send `/setprivacy`, select the bot, and choose **Disable**.
5. Remove the bot from the source group and add it again so the privacy change takes effect.

## 2. Add it to groups
- Source Yuvak group: add the bot as a member. It does not need admin rights if privacy mode is disabled.
- Destination Yuvati group: add the bot and ensure it is allowed to send messages. Making it an admin with only the necessary send-message permission is a straightforward option.

The source group should be informed and its administrators should approve the bot. With privacy mode disabled, the bot can receive all ordinary group messages; the code only copies messages from the configured Swami user ID.

## 3. Deploy once to discover IDs
1. Deploy this project as a continuously running **worker/background service** (not a web-only service).
2. Set `BOT_TOKEN` to the token from BotFather.
3. Temporarily set `SOURCE_CHAT_ID=0`, `DESTINATION_CHAT_ID=0`, and `SWAMI_USER_ID=0`.
4. Start the service.
5. In the source group, send `/identify` to log the source group's `chat_id`.
6. In the destination group, send `/identify` to log the destination group's `chat_id`.
7. Set `SOURCE_CHAT_ID` to the source group's ID, leave `SWAMI_USER_ID=0`, and restart the service. The bot will now log the sender IDs of messages arriving in the source group. Wait for Swami's next ordinary message and identify his `user_id` in the service logs. This does not require Swami to do anything extra.
8. Set `SWAMI_USER_ID` to that exact ID and set `DESTINATION_CHAT_ID` to the destination group's ID, then restart/redeploy the worker.

You can remove the `/identify` command handler from `main.py` after setup if you no longer need it.

## 4. Test before relying on it
Ask Swami (or use an authorised test account configured temporarily as `SWAMI_USER_ID`) to post:
1. a text message;
2. an audio file;
3. a Telegram voice note;
4. another text/audio pair in quick succession.

Confirm the destination receives all supported messages in the same order. Also confirm messages from other members are not copied.

## 5. Hosting
Use a continuously running worker/background service. For Render, the included `render.yaml` describes a worker; create a Blueprint from the repository and enter the four environment variables in the service settings. A paid always-on worker may be required depending on the host's current plan. A small VPS or another always-on worker host also works.

Do not use a sleeping/free web service for a time-sensitive relay. If the worker stops, messages posted while it is offline may not be relayed automatically.

## Behaviour and limitations
- Copies only standalone text, Telegram audio, voice notes, and audio files sent as documents.
- Preserves arrival order because updates are processed sequentially.
- If text and audio are separate messages, they are copied as separate messages, in the same order. No pairing window is used.
- Messages posted before the bot is added are not copied.
- If Swami posts while the bot is offline, test recovery behaviour before production; this basic version does not maintain a separate durable retry queue.
- Protected content, or content Telegram does not permit bots to copy, may fail. Errors appear in service logs.
- The bot does not copy edits/deletions, albums, or non-audio media.
- Telegram bot messages are not end-to-end encrypted. Get appropriate approval before adding it to a karyakar group, and keep the token and hosting access restricted.

## Security
- Keep `BOT_TOKEN` in the host's secret/environment-variable settings.
- Limit hosting dashboard access to the designated technical owners.
- Do not paste bot tokens or private IDs into public chats.
