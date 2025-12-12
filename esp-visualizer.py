import serial
import numpy as np
import matplotlib.pyplot as plt
import json

PORT = "COM4"
BAUD = 115200
WIDTH = 32
HEIGHT = 24

ser = serial.Serial(PORT, BAUD, timeout=1)

plt.ion()
fig, ax = plt.subplots(figsize=(6, 4))
heatmap = ax.imshow(np.zeros((HEIGHT, WIDTH)), cmap="inferno", vmin=20, vmax=40)
plt.colorbar(heatmap)
plt.title("MLX90640 Real-Time Heatmap")

print("Ожидание данных...")


def parse_frame(line):
    line = line.strip()

    if line.startswith("{"):
        try:
            obj = json.loads(line)
            return obj["frame"]
        except:
            return None

    try:
        arr = [float(x) for x in line.split(",") if x]
        return arr if len(arr) == WIDTH * HEIGHT else None
    except:
        return None


while True:
    try:
        line = ser.readline().decode("utf-8", errors="ignore")

        values = parse_frame(line)
        if values is None:
            continue

        frame = np.array(values).reshape((HEIGHT, WIDTH))

	frame = np.flipud(frame)

        heatmap.set_data(frame)
        heatmap.set_clim(np.min(frame), np.max(frame))
        plt.draw()
        plt.pause(0.001)

    except KeyboardInterrupt:
        print("Остановлено пользователем")
        break
    except Exception as e:
        print("Ошибка:", e)
