import cv2
import numpy as np
import serial
import threading

SERIAL_PORT = "COM4"
BAUD = 921600

WIDTH = 32
HEIGHT = 24
PIXELS = WIDTH * HEIGHT
FRAME_BYTES = PIXELS * 2

HEADER = b"\x01\xEF\xCD\xAB"

RGB_URL = "http://192.168.0.20:8086/video"

H_matrix = np.array([
    [1.34684470e+00, 2.10303924e-01, -4.58731734e+02],
    [-6.41939332e-02, 1.91134697e+00, -2.27060490e+02],
    [-6.77756866e-05, 2.29188061e-04, 1.00000000e+00]
], dtype=np.float32)


latest_thermal = None
thermal_lock = threading.Lock()


def thermal_thread():
    global latest_thermal

    ser = serial.Serial(SERIAL_PORT, BAUD, timeout=0)
    ser.reset_input_buffer()

    buffer = bytearray()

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

            frame16 = np.frombuffer(payload, dtype="<u2")
            if frame16.size != PIXELS:
                continue

            frame = (frame16.astype(np.float32) / 100.0).reshape((HEIGHT, WIDTH))
            frame = np.flipud(frame)

            with thermal_lock:
                latest_thermal = frame.copy()


threading.Thread(target=thermal_thread, daemon=True).start()

cam = cv2.VideoCapture(RGB_URL)
cv2.namedWindow("Overlay")

while True:
    ret, rgb_frame = cam.read()
    if not ret:
        continue

    with thermal_lock:
        thermo = None if latest_thermal is None else latest_thermal.copy()

    if thermo is not None:
        thermo_big_f = cv2.resize(
            thermo,
            (rgb_frame.shape[1], rgb_frame.shape[0]),
            interpolation=cv2.INTER_LINEAR
        )

        thermo_norm = cv2.normalize(thermo_big_f, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)

        thermo_norm = cv2.GaussianBlur(thermo_norm, (5, 5), 0)

        thermo_col = cv2.applyColorMap(thermo_norm, cv2.COLORMAP_INFERNO)

        warped = cv2.warpPerspective(
            thermo_col,
            H_matrix,
            (rgb_frame.shape[1], rgb_frame.shape[0]),
            flags=cv2.INTER_LINEAR
        )

        overlay = cv2.addWeighted(rgb_frame, 0.6, warped, 0.6, 0)
        cv2.imshow("Overlay", overlay)

    else:
        cv2.imshow("Overlay", rgb_frame)

    if cv2.waitKey(1) == 27:
        break

cam.release()
cv2.destroyAllWindows()
