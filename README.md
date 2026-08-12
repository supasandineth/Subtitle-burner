# Telegram Subtitle Burner Bot

A Telegram bot that accepts a video and an `.srt` subtitle file, burns the subtitles permanently into the video using FFmpeg, and sends the processed video back.

## Railway deployment

1. Create a Telegram bot with `@BotFather` and copy the bot token.
2. Create a new Railway project and deploy this folder/repository.
3. Add a Railway environment variable:
   - `BOT_TOKEN` = your Telegram bot token
4. Railway uses `nixpacks.toml` to install Python and FFmpeg.
5. Start the worker. Send `/start` to the bot.

## Usage

1. Send a video.
2. Send the matching `.srt` file.
3. Wait for FFmpeg to finish.
4. The bot sends back the video with subtitles burned in.

## Notes

- Burning subtitles requires re-encoding the video, so processing can take time.
- Telegram's file-size limits and your Railway resources can limit how large/long a video can be processed.
- Temporary files are deleted after processing.
