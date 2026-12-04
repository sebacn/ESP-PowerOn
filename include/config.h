#pragma once

#if __has_include("secrets.h")
#include "secrets.h"
#endif

// Station credentials used on first boot, before anything is saved on the device.
// An empty SSID starts the setup access point instead.
#ifndef WIFI_SSID
#define WIFI_SSID ""
#endif

#ifndef WIFI_PASSWORD
#define WIFI_PASSWORD ""
#endif

// Login used on first boot. Change it on the settings page after that.
#ifndef AUTH_USER
#define AUTH_USER "admin"
#endif

#ifndef AUTH_PASSWORD
#define AUTH_PASSWORD "esp-poweron"
#endif

// Access point used when station Wi-Fi is not configured or does not connect.
#ifndef AP_SSID
#define AP_SSID "ESP-PowerOn"
#endif

#ifndef AP_PASSWORD
#define AP_PASSWORD "esp-poweron"
#endif

// SG90 (or similar) signal pin. Power the servo from 5 V and share ground
// with the module. The signal is 3.3 V logic.
#if defined(ESP8266)
// D1 mini D5. GPIO14 is a PWM pin and is not a boot strap (GPIO0, GPIO2, and
// GPIO15 are). GPIO15 must be low at boot, GPIO0 and GPIO2 must be high.
constexpr int kServoPin = 14;
constexpr char kDeviceModel[] = "D1 mini";
#else
// GPIO 18 is a normal PWM pin on the classic ESP32.
constexpr int kServoPin = 18;
constexpr char kDeviceModel[] = "ESP32";
#endif
// hardware/enclosure reads the two default angles below. Its pusher presses
// when the servo turns clockwise seen from the horn, which on a typical SG90
// is a smaller angle: 70 -> 20 is 25 degrees to reach the button plus 25
// degrees of spring compression. Re-run hardware/enclosure/make_stl.py after
// changing them, and swap them on the Settings page if your servo turns the
// other way (the finger moves away from the button on Enable PC).
constexpr int kDefaultRestAngle = 70;
constexpr int kDefaultPushAngle = 20;
constexpr int kDefaultPushSeconds = 1;
constexpr int kMinPushSeconds = 1;
constexpr int kMaxPushSeconds = 30;

// Pulse range for a typical SG90. Widen these if the arm does not reach.
constexpr int kServoMinPulseUs = 500;
constexpr int kServoMaxPulseUs = 2400;

// Photoresistor divider, aimed at the power LED.
// More light raises the ADC reading. Wiring:
//   3V3 -- photoresistor -- ADC pin -- 10k -- GND
#if defined(ESP8266)
// A0 is the only ADC, and the core numbers it 17. The D1 mini divides the
// header down to the ESP-12F's 0-1 V input. 375 is the ESP32 threshold of
// 1500 scaled from 12 bits to 10 bits (1500 * 1023 / 4095); calibrate it.
constexpr int kPhotoresistorPin = 17;
constexpr int kPowerOnThreshold = 375;
#else
// ADC1 channel 6. ADC2 pins do not work while Wi-Fi is on.
constexpr int kPhotoresistorPin = 34;
constexpr int kPowerOnThreshold = 1500;
#endif
constexpr bool kPowerOnWhenAbove = true;

// POSIX TZ string. UTC0 is UTC. Change this and rebuild for another zone.
constexpr char kTimeZone[] = "UTC0";

// Home Assistant MQTT through Cloudflare is MQTT-over-WebSocket on port 443.
// A host without a path uses this path. Override it by saving host/path.
constexpr char kMqttWebSocketPath[] = "/mqtt";
constexpr uint16_t kMqttWebSocketPort = 443;

#ifndef HA_HOST
#define HA_HOST ""
#endif
#ifndef CF_ACCESS_CLIENT_ID
#define CF_ACCESS_CLIENT_ID ""
#endif
#ifndef CF_ACCESS_CLIENT_SECRET
#define CF_ACCESS_CLIENT_SECRET ""
#endif
#ifndef MQTT_USER
#define MQTT_USER ""
#endif
#ifndef MQTT_PASSWORD
#define MQTT_PASSWORD ""
#endif

constexpr size_t kEventLogCapacity = 48;
constexpr size_t kPemMaxBytes = 8192;
