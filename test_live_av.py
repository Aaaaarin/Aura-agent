import asyncio
from google.genai import types
from backend.session import client, MODEL, LIVE_CONFIG
from backend.audio import AudioCapture, AudioPlayback
from backend.vision import CameraCapture

async def run():
    print("Connecting...")
    capture = AudioCapture()
    playback = AudioPlayback()
    camera = CameraCapture(camera_index=0)

    async with client.aio.live.connect(model=MODEL, config=LIVE_CONFIG) as session:
        print("AURA online — camera + mic active. Ctrl+C to stop.")
        capture.start()
        camera.start()

        async def send_audio():
            async for chunk in capture.get_chunks():
                await session.send_realtime_input(
                    audio=types.Blob(data=chunk, mime_type="audio/pcm;rate=16000")
                )

        async def send_video():
            async for frame_b64 in camera.get_frames():
                import base64
                frame_bytes = base64.b64decode(frame_b64)
                await session.send_realtime_input(
                    video=types.Blob(data=frame_bytes, mime_type="image/jpeg")
                )

        async def receive_response():
            async for message in session.receive():
                if message.server_content and message.server_content.model_turn:
                    for part in message.server_content.model_turn.parts:
                        if hasattr(part, "inline_data") and part.inline_data:
                            playback.play_chunk(part.inline_data.data)
                        if hasattr(part, "text") and part.text:
                            print(f"AURA: {part.text}")

        try:
            await asyncio.gather(send_audio(), send_video(), receive_response())
        except KeyboardInterrupt:
            print("Stopped.")
        finally:
            capture.stop()
            playback.stop()
            camera.stop()

if __name__ == "__main__":
    asyncio.run(run())