import cv2
import numpy as np
import serial
import threading
import json

SERIAL_PORT = "COM4"
BAUD = 115200

WIDTH = 32
HEIGHT = 24

RGB_URL = "http://192.168.0.20:8086/video"

latest_thermal = None
thermal_lock = threading.Lock()

ir_clicks = []
rgb_clicks = []
MAX_POINTS = 4

H_matrix = None


def thermal_thread():
    global latest_thermal
    ser = serial.Serial(SERIAL_PORT, BAUD, timeout=1)

    while True:
        line = ser.readline().decode("utf-8", errors="ignore")
        try:
            data = json.loads(line)
            arr = data["frame"]

            if len(arr) != WIDTH * HEIGHT:
                continue

            frame = np.array(arr).reshape((HEIGHT, WIDTH))

            frame = np.flipud(frame)

            with thermal_lock:
                latest_thermal = frame

        except Exception:
            continue


threading.Thread(target=thermal_thread, daemon=True).start()


def on_mouse_ir(event, x, y, flags, param):
    global ir_clicks

    if event == cv2.EVENT_LBUTTONDOWN and len(ir_clicks) < MAX_POINTS:
        scale_x = WIDTH * 20
        scale_y = HEIGHT * 20

        ir_x = int(x / (scale_x / WIDTH))
        ir_y = int(y / (scale_y / HEIGHT))

        ir_clicks.append((ir_x, ir_y))
        print("IR point:", ir_x, ir_y)


def on_mouse_rgb(event, x, y, flags, param):
    global rgb_clicks

    if event == cv2.EVENT_LBUTTONDOWN and len(rgb_clicks) < MAX_POINTS:
        rgb_clicks.append((x, y))
        print("RGB point:", x, y)


cam = cv2.VideoCapture(RGB_URL)

cv2.namedWindow("IR")
cv2.namedWindow("RGB")
cv2.namedWindow("Overlay")

cv2.setMouseCallback("IR", on_mouse_ir)
cv2.setMouseCallback("RGB", on_mouse_rgb)

print("Кликните 4 точки на IR окне и 4 точки на RGB окне.")

while True:
    ret, rgb_frame = cam.read()
    if not ret:
        continue

    with thermal_lock:
        thermo = None if latest_thermal is None else latest_thermal.copy()

    if thermo is not None:
        thermo_norm = cv2.normalize(thermo, None, 0, 255, cv2.NORM_MINMAX)
        thermo_col = cv2.applyColorMap(thermo_norm.astype(np.uint8),
                                       cv2.COLORMAP_INFERNO)
        thermo_big = cv2.resize(thermo_col, (WIDTH * 20, HEIGHT * 20),
                                interpolation=cv2.INTER_NEAREST)

        for (x, y) in ir_clicks:
            cv2.circle(thermo_big,
                       (x * 20, y * 20),
                       5, (255, 255, 255), -1)

        cv2.imshow("IR", thermo_big)

    rgb_disp = rgb_frame.copy()

    for (x, y) in rgb_clicks:
        cv2.circle(rgb_disp, (x, y), 6, (0, 255, 0), -1)

    cv2.imshow("RGB", rgb_disp)

    if len(ir_clicks) == MAX_POINTS and len(rgb_clicks) == MAX_POINTS:

        if H_matrix is None:
            ir_pts = np.array(ir_clicks, dtype=np.float32)
            rgb_pts = np.array(rgb_clicks, dtype=np.float32)

            ir_pts_scaled = ir_pts.copy()
            ir_pts_scaled[:, 0] *= (rgb_frame.shape[1] / WIDTH)
            ir_pts_scaled[:, 1] *= (rgb_frame.shape[0] / HEIGHT)

            H_matrix, _ = cv2.findHomography(ir_pts_scaled, rgb_pts,
                                             cv2.RANSAC)

            print("Homography calculated:\n", H_matrix)

        thermo_color_big = cv2.resize(thermo_col,
                                      (rgb_frame.shape[1], rgb_frame.shape[0]))

        warped = cv2.warpPerspective(thermo_color_big, H_matrix,
                                     (rgb_frame.shape[1], rgb_frame.shape[0]))

        overlay = cv2.addWeighted(rgb_frame, 0.6, warped, 0.6, 0)
        cv2.imshow("Overlay", overlay)

    else:
        cv2.imshow("Overlay", rgb_frame)

    key = cv2.waitKey(1)
    if key == 27:
        break
    if key == ord('c'):
        ir_clicks = []
        rgb_clicks = []
        H_matrix = None
        print("Points cleared!")

cam.release()
cv2.destroyAllWindows()

