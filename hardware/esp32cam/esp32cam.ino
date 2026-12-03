/*
 * ESP32-CAM (AI-Thinker) -> server: har N soniyada JPEG kadr yuboradi.
 *
 * Arduino IDE: Board = "AI Thinker ESP32-CAM", PSRAM = Enabled.
 * Yuklash uchun: IO0 ni GND ga ulang, reset, yuklang, IO0 ni uzing, reset.
 *
 * Ixtiyoriy GPS (NEO-6M): TX -> GPIO 13, RX -> GPIO 12 (TinyGPSPlus kutubxonasi).
 * GPS bo'lmasa — kamera serverda statsionar joylashuv bilan ro'yxatdan o'tkaziladi
 * (POST /api/cameras) va server shu koordinatani ishlatadi.
 */
#include "esp_camera.h"
#include <WiFi.h>
#include <HTTPClient.h>

// #define USE_GPS
#ifdef USE_GPS
#include <TinyGPSPlus.h>
TinyGPSPlus gps;
HardwareSerial GPSSerial(1);
#endif

// ======= SOZLAMALAR =======
const char* WIFI_SSID = "YOUR_WIFI";
const char* WIFI_PASS = "YOUR_PASS";
const char* SERVER    = "http://192.168.1.100:8000";   // server IP manzili
const char* CAMERA_ID = "esp32-cam-01";
const char* API_KEY   = "hakaton-secret";
const uint32_t INTERVAL_MS = 10000;                     // 10 soniyada bir kadr
// ==========================

// AI-Thinker pinlari
#define PWDN_GPIO_NUM 32
#define RESET_GPIO_NUM -1
#define XCLK_GPIO_NUM 0
#define SIOD_GPIO_NUM 26
#define SIOC_GPIO_NUM 27
#define Y9_GPIO_NUM 35
#define Y8_GPIO_NUM 34
#define Y7_GPIO_NUM 39
#define Y6_GPIO_NUM 36
#define Y5_GPIO_NUM 21
#define Y4_GPIO_NUM 19
#define Y3_GPIO_NUM 18
#define Y2_GPIO_NUM 5
#define VSYNC_GPIO_NUM 25
#define HREF_GPIO_NUM 23
#define PCLK_GPIO_NUM 22
#define FLASH_LED 4

bool initCamera() {
  camera_config_t c;
  c.ledc_channel = LEDC_CHANNEL_0;
  c.ledc_timer = LEDC_TIMER_0;
  c.pin_d0 = Y2_GPIO_NUM; c.pin_d1 = Y3_GPIO_NUM; c.pin_d2 = Y4_GPIO_NUM; c.pin_d3 = Y5_GPIO_NUM;
  c.pin_d4 = Y6_GPIO_NUM; c.pin_d5 = Y7_GPIO_NUM; c.pin_d6 = Y8_GPIO_NUM; c.pin_d7 = Y9_GPIO_NUM;
  c.pin_xclk = XCLK_GPIO_NUM; c.pin_pclk = PCLK_GPIO_NUM; c.pin_vsync = VSYNC_GPIO_NUM;
  c.pin_href = HREF_GPIO_NUM; c.pin_sccb_sda = SIOD_GPIO_NUM; c.pin_sccb_scl = SIOC_GPIO_NUM;
  c.pin_pwdn = PWDN_GPIO_NUM; c.pin_reset = RESET_GPIO_NUM;
  c.xclk_freq_hz = 20000000;
  c.pixel_format = PIXFORMAT_JPEG;
  c.grab_mode = CAMERA_GRAB_LATEST;
  c.fb_location = CAMERA_FB_IN_PSRAM;
  if (psramFound()) { c.frame_size = FRAMESIZE_UXGA; c.jpeg_quality = 12; c.fb_count = 2; }  // 1600x1200
  else              { c.frame_size = FRAMESIZE_SVGA; c.jpeg_quality = 14; c.fb_count = 1; c.fb_location = CAMERA_FB_IN_DRAM; }
  return esp_camera_init(&c) == ESP_OK;
}

void connectWifi() {
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("WiFi");
  while (WiFi.status() != WL_CONNECTED) { delay(500); Serial.print("."); }
  Serial.printf("\nIP: %s\n", WiFi.localIP().toString().c_str());
}

void setup() {
  Serial.begin(115200);
  pinMode(FLASH_LED, OUTPUT);
  digitalWrite(FLASH_LED, LOW);
  if (!initCamera()) { Serial.println("Kamera ishga tushmadi"); delay(3000); ESP.restart(); }
#ifdef USE_GPS
  GPSSerial.begin(9600, SERIAL_8N1, 13, 12);
#endif
  connectWifi();
}

void sendFrame() {
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) { Serial.println("Kadr olinmadi"); return; }

  String url = String(SERVER) + "/api/v1/frames/raw?camera_id=" + CAMERA_ID;
#ifdef USE_GPS
  if (gps.location.isValid()) {
    url += "&lat=" + String(gps.location.lat(), 6) + "&lon=" + String(gps.location.lng(), 6);
  }
#endif

  HTTPClient http;
  http.begin(url);
  http.setTimeout(20000);
  http.addHeader("Content-Type", "image/jpeg");
  http.addHeader("X-API-Key", API_KEY);
  int code = http.POST(fb->buf, fb->len);
  Serial.printf("POST %u bayt -> %d\n", fb->len, code);
  if (code > 0) Serial.println(http.getString().substring(0, 300));
  http.end();
  esp_camera_fb_return(fb);
}

uint32_t lastShot = 0;
void loop() {
#ifdef USE_GPS
  while (GPSSerial.available()) gps.encode(GPSSerial.read());
#endif
  if (WiFi.status() != WL_CONNECTED) connectWifi();
  if (millis() - lastShot > INTERVAL_MS) {
    lastShot = millis();
    sendFrame();
  }
}
