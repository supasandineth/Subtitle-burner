import os
import asyncio
import subprocess
import uuid
from pathlib import Path

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

BOT_TOKEN = os.getenv("BOT_TOKEN")
BASE_DIR = Path("downloads")
BASE_DIR.mkdir(exist_ok=True)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "🎬 Subtitle Burner Bot\n\n"
        "1️⃣ මුලින් video එක upload කරන්න.\n"
        "2️⃣ ඊට පස්සේ .srt subtitle file එක upload කරන්න.\n\n"
        "Subtitle එක video එකට permanently burn කරලා ආපහු එවන්නම්."
    )


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("❌ Processing cancelled.")


async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    file_obj = message.video or message.document
    if not file_obj:
        return

    filename = file_obj.file_name or "video.mp4"
    if not filename.lower().endswith((".mp4", ".mkv", ".mov", ".avi", ".webm")):
        await message.reply_text("❌ Video file එකක් upload කරන්න.")
        return

    job_id = str(uuid.uuid4())
    video_path = BASE_DIR / f"{job_id}_video{Path(filename).suffix}"

    telegram_file = await file_obj.get_file()
    await telegram_file.download_to_drive(video_path)

    context.user_data["job_id"] = job_id
    context.user_data["video"] = str(video_path)

    await message.reply_text(
        "✅ Video received!\n\n"
        "දැන් `.srt` subtitle file එක upload කරන්න."
    )


async def handle_subtitle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    if not message.document:
        return

    filename = message.document.file_name or ""
    if not filename.lower().endswith(".srt"):
        await message.reply_text("❌ `.srt` subtitle file එකක් upload කරන්න.")
        return

    if "video" not in context.user_data:
        await message.reply_text("⚠️ මුලින් video file එක upload කරන්න.")
        return

    job_id = context.user_data["job_id"]
    video_path = Path(context.user_data["video"])
    subtitle_path = BASE_DIR / f"{job_id}.srt"
    output_path = BASE_DIR / f"{job_id}_subtitled.mp4"

    await message.reply_text(
        "⏳ Subtitle received!\n\n"
        "🎬 Video processing ආරම්භ කළා.\n"
        "Video size එක අනුව ටික වේලාවක් ගතවිය හැක."
    )

    telegram_file = await message.document.get_file()
    await telegram_file.download_to_drive(subtitle_path)

    subtitle_for_ffmpeg = str(subtitle_path).replace("\\", "/")
    subtitle_for_ffmpeg = subtitle_for_ffmpeg.replace(":", "\\:")
    subtitle_for_ffmpeg = subtitle_for_ffmpeg.replace("'", "\\'")

    command = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-vf", f"subtitles='{subtitle_for_ffmpeg}'",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        str(output_path),
    ]

    try:
        process = await asyncio.create_subprocess_exec(
            *command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate()

        if process.returncode != 0:
            error = stderr.decode(errors="ignore")[-2000:]
            await message.reply_text(
                "❌ Video processing failed.\n\n"
                f"{error}"
            )
            return

        await message.reply_text("✅ Processing complete! 📤 Upload කරනවා...")

        with open(output_path, "rb") as video:
            await message.reply_video(
                video=video,
                caption="🎬 Subtitle added successfully!",
                supports_streaming=True,
            )

    except Exception as e:
        await message.reply_text(f"❌ Error: {e}")

    finally:
        for file in (video_path, subtitle_path, output_path):
            try:
                if file.exists():
                    file.unlink()
            except Exception:
                pass
        context.user_data.clear()


def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is missing.")

    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(
        MessageHandler(filters.VIDEO | filters.Document.VIDEO, handle_video)
    )
    app.add_handler(
        MessageHandler(filters.Document.ALL, handle_subtitle)
    )

    print("Subtitle Burner Bot started...")
    app.run_polling()


if __name__ == "__main__":
    main()
