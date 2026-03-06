import asyncio
from google.genai import types
from backend.session import client, MODEL, LIVE_CONFIG
from backend.audio import AudioCapture, AudioPlayback

async def run():
    print("Connecting...")
    capture = AudioCapture()
    playback = AudioPlayback()
    async with client.aio.live.connect(model=MODEL, config=LIVE_CONFIG) as session:
        print("AURA online. Speak now. Ctrl+C to stop.")
        capture.start()

        async def send_audio():
            async for chunk in capture.get_chunks():
                await session.send_realtime_input(
                    audio=types.Blob(data=chunk, mime_type="audio/pcm;rate=16000")
                )

        async def receive_audio():
            async for message in session.receive():
                if message.server_content and message.server_content.model_turn:
                    for part in message.server_content.model_turn.parts:
                        if hasattr(part, "inline_data") and part.inline_data:
                            playback.play_chunk(part.inline_data.data)

        try:
            await asyncio.gather(send_audio(), receive_audio())
        except KeyboardInterrupt:
            print("Stopped.")
        finally:
            capture.stop()
            playback.stop()

if __name__ == "__main__":
    asyncio.run(run())