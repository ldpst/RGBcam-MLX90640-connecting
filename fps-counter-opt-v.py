import serial
import time

SERIAL_PORT = "COM4"
BAUD = 921600

WIDTH = 32
HEIGHT = 24
PIXELS = WIDTH * HEIGHT
FRAME_BYTES = PIXELS * 2

HEADER = b"\x01\xEF\xCD\xAB"


def read_frames_and_measure_fps():
    ser = serial.Serial(SERIAL_PORT, BAUD, timeout=0)
    ser.reset_input_buffer()

    buffer = bytearray()

    frame_count = 0
    start_time = time.time()

    print("Считаю FPS... Нажмите Ctrl+C для остановки.")

    while True:
        chunk = ser.read(4096)
        if chunk:
            buffer.extend(chunk)

        while True:
            pos = buffer.find(HEADER)
            if pos == -1:
                break

            if len(buffer) < pos + 4 + FRAME_BYTES:
                break

            payload = buffer[pos + 4 : pos + 4 + FRAME_BYTES]
            buffer = buffer[pos + 4 + FRAME_BYTES:]

            frame_count += 1

            elapsed = time.time() - start_time
            if elapsed >= 1.0:
                fps = frame_count / elapsed
                print(f"FPS: {fps:.2f}")
                frame_count = 0
                start_time = time.time()


if __name__ == "__main__":
    read_frames_and_measure_fps()
