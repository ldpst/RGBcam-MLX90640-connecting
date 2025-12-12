#include <Wire.h>
#include <Adafruit_MLX90640.h>

Adafruit_MLX90640 mlx;
float frame[768];   // 32×24 пикселя

void setup() {
  Serial.begin(115200);
  while(!Serial);

  Wire.begin(21, 22, 1000000);

  if(!mlx.begin(0x33, &Wire)) {
    Serial.println("MLX90640 not found!");
    while (1);
  }

  mlx.setMode(MLX90640_CHESS);
  mlx.setResolution(MLX90640_ADC_18BIT);
  mlx.setRefreshRate(MLX90640_16_HZ);

  Serial.println("MLX90640 initialized");
}

void loop() {
  if (mlx.getFrame(frame)) return;

  String json;
  json.reserve(6000); 

  json = "{\"frame\":[";
  for (int i = 0; i < 768; i++) { 
    json = json + String(frame[i], 1);
    if (i < 767) json = json + ",";
  }
  json += "]}";

  Serial.println(json);
}
