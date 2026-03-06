import asyncio
import base64
import cv2

FRAME_WIDTH = 768
FRAME_HEIGHT = 768


class CameraCapture:
    def __init__(self, camera_index=0):
        self.camera_index = camera_index
        self.cap = None
        self.running = False

    def start(self):
        self.cap = cv2.VideoCapture(self.camera_index)
        if not self.cap.isOpened():
            raise RuntimeError("Cannot open camera. Check camera_index.")
        self.running = True
        print(f"📷 Camera started")

    async def get_frames(self):
        while self.running:
            ret, frame = self.cap.read()
            if not ret:
                await asyncio.sleep(1.0)
                continue
            frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
            _, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            b64 = base64.b64encode(buffer.tobytes()).decode()
            yield b64
            await asyncio.sleep(1.0)  # 1 FPS

    def stop(self):
        self.running = False
        if self.cap:
            self.cap.release()
        print("📷 Camera stopped")