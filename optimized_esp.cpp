#include <Wire.h>
#include <Adafruit_MLX90640.h>

Adafruit_MLX90640 mlx;
float frame[768];

void setup() {
  Serial.begin(921600);

  Wire.begin(21, 22, 1000000);

  if (!mlx.begin(0x33, &Wire)) while (1);

  mlx.setMode(MLX90640_CHESS);
  mlx.setResolution(MLX90640_ADC_18BIT);
  mlx.setRefreshRate(MLX90640_32_HZ);
}

void loop() {
  if (mlx.getFrame(frame)) return;

  Serial.write(0x01);
  Serial.write(0xEF);
  Serial.write(0xCD);
  Serial.write(0xAB);

  for (int i = 0; i < 768; i++) {
    uint16_t temp = (uint16_t)(frame[i] * 100);
    Serial.write((uint8_t*)&temp, 2);
  }
}
