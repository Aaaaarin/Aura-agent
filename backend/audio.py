import pyaudio
import asyncio

INPUT_SAMPLE_RATE = 16000
OUTPUT_SAMPLE_RATE = 24000
CHANNELS = 1
CHUNK_SIZE = 512
FORMAT = pyaudio.paInt16


class AudioCapture:
    def __init__(self):
        self.pa = pyaudio.PyAudio()
        self.stream = None

    def start(self):
        self.stream = self.pa.open(
            format=FORMAT,
            channels=CHANNELS,
            rate=INPUT_SAMPLE_RATE,
            input=True,
            frames_per_buffer=CHUNK_SIZE
        )
        print("🎤 Microphone started")

    async def get_chunks(self):
        while True:
            if self.stream:
                data = self.stream.read(CHUNK_SIZE, exception_on_overflow=False)
                yield data
            await asyncio.sleep(0)

    def stop(self):
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        self.pa.terminate()
        print("🎤 Microphone stopped")


class AudioPlayback:
    def __init__(self):
        self.pa = pyaudio.PyAudio()
        self.stream = self.pa.open(
            format=pyaudio.paInt16,
            channels=CHANNELS,
            rate=OUTPUT_SAMPLE_RATE,
            output=True
        )

    def play_chunk(self, pcm_data: bytes):
        self.stream.write(pcm_data)

    def stop(self):
        self.stream.stop_stream()
        self.stream.close()
        self.pa.terminate()