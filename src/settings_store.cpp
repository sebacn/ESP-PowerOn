#include "settings_store.h"

#if !defined(ESP8266)
#include <Preferences.h>
#endif

#include <cstdlib>
#include <cstring>

#include "config.h"
#include "lock.h"
#include "storage.h"

namespace {

Lock mutex = {};
Settings current = {};
#if !defined(ESP8266)
Preferences preferences;
#endif

#if defined(ESP8266)
// The ESP8266 Arduino core has no Preferences/NVS. The same fields are stored
// as one blob on LittleFS. The D1 mini filesystem is the region in
// eagle.flash.4m1m.ld.
constexpr uint32_t kSettingsMagic = 0x314E4F50;
constexpr uint16_t kSettingsVersion = 1;
constexpr char kSettingsPath[] = "/settings.bin";

struct StoredSettings {
  uint32_t magic;
  uint16_t version;
  uint16_t bytes;
  Settings body;
};

void loadFromFile() {
  uint8_t* data = nullptr;
  size_t size = 0;
  if (!storageRead(kSettingsPath, &data, &size)) {
    return;
  }
  if (size >= sizeof(StoredSettings) + 1) {
    StoredSettings stored = {};
    std::memcpy(&stored, data, sizeof(stored));
    if (stored.magic == kSettingsMagic && stored.version == kSettingsVersion &&
        stored.bytes == sizeof(Settings)) {
      current = stored.body;
    }
  }
  free(data);
}

void saveToFile(const Settings& stored) {
  StoredSettings blob = {};
  blob.magic = kSettingsMagic;
  blob.version = kSettingsVersion;
  blob.bytes = sizeof(Settings);
  blob.body = stored;
  storageWrite(kSettingsPath, reinterpret_cast<const uint8_t*>(&blob), sizeof(blob));
}
#endif

void copyDefaultStrings() {
  std::strncpy(current.wifiSsid, WIFI_SSID, sizeof(current.wifiSsid) - 1);
  std::strncpy(current.wifiPassword, WIFI_PASSWORD, sizeof(current.wifiPassword) - 1);
  std::strncpy(current.authUser, AUTH_USER, sizeof(current.authUser) - 1);
  std::strncpy(current.authPassword, AUTH_PASSWORD, sizeof(current.authPassword) - 1);
  std::strncpy(current.haHost, HA_HOST, sizeof(current.haHost) - 1);
  std::strncpy(current.cfAccessId, CF_ACCESS_CLIENT_ID, sizeof(current.cfAccessId) - 1);
  std::strncpy(current.cfAccessSecret, CF_ACCESS_CLIENT_SECRET, sizeof(current.cfAccessSecret) - 1);
  std::strncpy(current.mqttUser, MQTT_USER, sizeof(current.mqttUser) - 1);
  std::strncpy(current.mqttPassword, MQTT_PASSWORD, sizeof(current.mqttPassword) - 1);
}

#if !defined(ESP8266)
void loadString(const char* key, char* dest, size_t destLen) {
  if (!preferences.isKey(key)) {
    return;
  }
  preferences.getString(key, dest, destLen);
  dest[destLen - 1] = '\0';
}
#endif

}  // namespace

void settingsBegin() {
  lockCreate(&mutex);
  current.restAngle = kDefaultRestAngle;
  current.pushAngle = kDefaultPushAngle;
  current.pushSeconds = kDefaultPushSeconds;
  current.sslEnabled = false;
  copyDefaultStrings();

#if defined(ESP8266)
  loadFromFile();
#else
  if (!preferences.begin("poweron", false)) {
    return;
  }
  current.restAngle = preferences.getInt("rest", current.restAngle);
  current.pushAngle = preferences.getInt("push", current.pushAngle);
  current.pushSeconds = preferences.getInt("hold", current.pushSeconds);
  current.sslEnabled = preferences.getBool("ssl", current.sslEnabled);
  loadString("ssid", current.wifiSsid, sizeof(current.wifiSsid));
  loadString("pass", current.wifiPassword, sizeof(current.wifiPassword));
  loadString("user", current.authUser, sizeof(current.authUser));
  loadString("apass", current.authPassword, sizeof(current.authPassword));
  loadString("ha_host", current.haHost, sizeof(current.haHost));
  loadString("cf_id", current.cfAccessId, sizeof(current.cfAccessId));
  loadString("cf_sec", current.cfAccessSecret, sizeof(current.cfAccessSecret));
  loadString("mqtt_user", current.mqttUser, sizeof(current.mqttUser));
  loadString("mqtt_pass", current.mqttPassword, sizeof(current.mqttPassword));
  preferences.end();
#endif
}

Settings settingsCopy() {
  lockTake(&mutex);
  Settings copy = current;
  lockGive(&mutex);
  return copy;
}

void settingsSave(const Settings& next) {
  lockTake(&mutex);
  current = next;
  Settings stored = current;
  lockGive(&mutex);

#if defined(ESP8266)
  saveToFile(stored);
#else
  if (!preferences.begin("poweron", false)) {
    return;
  }
  preferences.putInt("rest", stored.restAngle);
  preferences.putInt("push", stored.pushAngle);
  preferences.putInt("hold", stored.pushSeconds);
  preferences.putBool("ssl", stored.sslEnabled);
  preferences.putString("ssid", stored.wifiSsid);
  preferences.putString("pass", stored.wifiPassword);
  preferences.putString("user", stored.authUser);
  preferences.putString("apass", stored.authPassword);
  preferences.putString("ha_host", stored.haHost);
  preferences.putString("cf_id", stored.cfAccessId);
  preferences.putString("cf_sec", stored.cfAccessSecret);
  preferences.putString("mqtt_user", stored.mqttUser);
  preferences.putString("mqtt_pass", stored.mqttPassword);
  preferences.end();
#endif
}
