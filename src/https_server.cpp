#include "https_server.h"

#include "web_ui.h"

#if defined(ESP8266)

#include <ESP8266WebServerSecure.h>

#include <cctype>
#include <cstdlib>
#include <cstring>

#include "device.h"
#include "settings_store.h"

namespace {

BearSSL::X509List* ownedCert = nullptr;
BearSSL::PrivateKey* ownedKey = nullptr;
BearSSL::ESP8266WebServerSecure secureServer(443);
bool started = false;

void sendResult(const WebResult& result) {
  secureServer.sendHeader("Cache-Control", "no-store");
  secureServer.send(result.code, result.type.c_str(), result.body);
  if (result.restart) {
    deviceRequestRestart();
  }
}

bool authorized() {
  const Settings settings = settingsCopy();
  return secureServer.authenticate(settings.authUser, settings.authPassword);
}

void require(const char* method, const char* path, const char* body) {
  if (std::strcmp(path, "/favicon.ico") != 0 && !authorized()) {
    secureServer.requestAuthentication(BASIC_AUTH, "ESP-PowerOn", "Authentication required");
    return;
  }
  sendResult(webDispatch(method, path, body));
}

// Form posts are parsed into arguments, so "plain" is empty. Rebuild the body
// the settings parser already understands.
String urlEncode(const String& value) {
  String out;
  const char* hex = "0123456789ABCDEF";
  for (unsigned i = 0; i < value.length(); ++i) {
    const unsigned char ch = static_cast<unsigned char>(value[i]);
    if (std::isalnum(ch) || ch == '-' || ch == '_' || ch == '.' || ch == '~') {
      out += static_cast<char>(ch);
    } else if (ch == ' ') {
      out += '+';
    } else {
      out += '%';
      out += hex[ch >> 4];
      out += hex[ch & 0x0F];
    }
  }
  return out;
}

String formBody() {
  String body;
  const char* keys[] = {"restAngle", "pushAngle", "pushSeconds", "authUser", "authPassword",
                        "wifiSsid", "wifiPassword", "haHost", "cfAccessId", "cfAccessSecret",
                        "mqttUser", "mqttPassword"};
  for (const char* key : keys) {
    if (!secureServer.hasArg(key)) {
      continue;
    }
    if (body.length()) {
      body += '&';
    }
    body += key;
    body += '=';
    body += urlEncode(secureServer.arg(key));
  }
  if (secureServer.hasArg("sslEnabled")) {
    if (body.length()) {
      body += '&';
    }
    body += "sslEnabled=1";
  }
  return body;
}

}  // namespace

bool httpsBegin(uint8_t* cert, size_t certLen, uint8_t* key, size_t keyLen) {
  (void)certLen;
  (void)keyLen;
  BearSSL::X509List* parsedCert = new BearSSL::X509List(reinterpret_cast<const char*>(cert));
  BearSSL::PrivateKey* parsedKey = new BearSSL::PrivateKey(reinterpret_cast<const char*>(key));
  if (!parsedCert || parsedCert->getCount() == 0 || !parsedKey || (!parsedKey->isRSA() && !parsedKey->isEC())) {
    delete parsedCert;
    delete parsedKey;
    return false;
  }
  // BearSSL copies the PEM. Drop the originals; this function owns them.
  free(cert);
  free(key);
  ownedCert = parsedCert;
  ownedKey = parsedKey;

  // Default BearSSL buffers are larger than the D1 mini heap can spare next to Wi-Fi.
  secureServer.getServer().setBufferSizes(4096, 1024);
  if (ownedKey->isEC()) {
    secureServer.getServer().setECCert(ownedCert, BR_KEYTYPE_KEYX | BR_KEYTYPE_SIGN, ownedKey);
  } else {
    secureServer.getServer().setRSACert(ownedCert, ownedKey);
  }

  secureServer.on("/", HTTP_GET, []() { require("GET", "/", nullptr); });
  secureServer.on("/settings", HTTP_GET, []() { require("GET", "/settings", nullptr); });
  secureServer.on("/logs", HTTP_GET, []() { require("GET", "/logs", nullptr); });
  secureServer.on("/style.css", HTTP_GET, []() { require("GET", "/style.css", nullptr); });
  secureServer.on("/favicon.ico", HTTP_GET, []() { require("GET", "/favicon.ico", nullptr); });
  secureServer.on("/api/status", HTTP_GET, []() { require("GET", "/api/status", nullptr); });
  secureServer.on("/api/settings", HTTP_GET, []() { require("GET", "/api/settings", nullptr); });
  secureServer.on("/api/logs", HTTP_GET, []() { require("GET", "/api/logs", nullptr); });
  secureServer.on("/api/settings", HTTP_POST, []() {
    const String body = formBody();
    require("POST", "/api/settings", body.c_str());
  });
  secureServer.on("/api/enable", HTTP_POST, []() { require("POST", "/api/enable", nullptr); });
  secureServer.on("/api/cert", HTTP_POST, []() { require("POST", "/api/cert", secureServer.arg("plain").c_str()); });
  secureServer.on("/api/key", HTTP_POST, []() { require("POST", "/api/key", secureServer.arg("plain").c_str()); });
  secureServer.onNotFound([]() {
    const char* method = secureServer.method() == HTTP_POST ? "POST" : "GET";
    require(method, secureServer.uri().c_str(), nullptr);
  });
  secureServer.begin();
  started = true;
  return true;
}

void httpsLoop() {
  if (started) {
    secureServer.handleClient();
  }
}

#else

#include <esp_http_server.h>

#include <cstdlib>
#include <cstring>

#include "config.h"
#include "device.h"
#include "settings_store.h"
#include "ssl_config.h"

#include "mbedtls/base64.h"

namespace {

uint8_t* ownedCert = nullptr;
uint8_t* ownedKey = nullptr;
httpd_handle_t server = nullptr;

bool headerMatchesBasic(const char* header, const Settings& settings) {
  if (!header) {
    return false;
  }
  if (strncasecmp(header, "Basic ", 6) != 0) {
    return false;
  }
  const char* encoded = header + 6;
  char expected[100];
  std::snprintf(expected, sizeof(expected), "%s:%s", settings.authUser, settings.authPassword);
  unsigned char decoded[100];
  size_t decodedLen = 0;
  if (mbedtls_base64_decode(decoded, sizeof(decoded) - 1, &decodedLen,
                            reinterpret_cast<const unsigned char*>(encoded), std::strlen(encoded)) != 0) {
    return false;
  }
  decoded[decodedLen] = 0;
  const size_t expectedLen = std::strlen(expected);
  return decodedLen == expectedLen && std::memcmp(decoded, expected, expectedLen) == 0;
}

void reply(httpd_req_t* request, const WebResult& result) {
  if (result.code == 401) {
    httpd_resp_set_status(request, "401 Unauthorized");
    httpd_resp_set_hdr(request, "WWW-Authenticate", "Basic realm=\"ESP-PowerOn\"");
  } else if (result.code == 400) {
    httpd_resp_set_status(request, "400 Bad Request");
  } else if (result.code == 404) {
    httpd_resp_set_status(request, "404 Not Found");
  } else if (result.code == 204) {
    httpd_resp_set_status(request, "204 No Content");
  }
  httpd_resp_set_type(request, result.type.c_str());
  httpd_resp_set_hdr(request, "Cache-Control", "no-store");
  if (result.code == 204) {
    httpd_resp_send(request, nullptr, 0);
  } else {
    httpd_resp_send(request, result.body.c_str(), HTTPD_RESP_USE_STRLEN);
  }
  if (result.restart) {
    deviceRequestRestart();
  }
}

void discardBody(httpd_req_t* request) {
  char scratch[128];
  int remaining = request->content_len;
  while (remaining > 0) {
    const int chunk = remaining > static_cast<int>(sizeof(scratch)) ? static_cast<int>(sizeof(scratch)) : remaining;
    const int read = httpd_req_recv(request, scratch, chunk);
    if (read == HTTPD_SOCK_ERR_TIMEOUT) {
      continue;
    }
    if (read <= 0) {
      break;
    }
    remaining -= read;
  }
}

esp_err_t dispatch(httpd_req_t* request) {
  if (std::strcmp(request->uri, "/favicon.ico") != 0) {
    char header[200];
    const esp_err_t headerResult = httpd_req_get_hdr_value_str(request, "Authorization", header, sizeof(header));
    const Settings settings = settingsCopy();
    if (headerResult != ESP_OK || !headerMatchesBasic(header, settings)) {
      WebResult denied;
      denied.code = 401;
      denied.body = "Authentication required";
      reply(request, denied);
      return ESP_OK;
    }
  }

  char* body = nullptr;
  if (request->content_len > 0) {
    if (request->content_len > static_cast<int>(kPemMaxBytes)) {
      discardBody(request);
      WebResult tooLarge;
      tooLarge.code = 400;
      tooLarge.type = "application/json";
      tooLarge.body = "{\"ok\":false,\"restart\":false,\"message\":\"Upload is too large.\"}";
      reply(request, tooLarge);
      return ESP_OK;
    }
    body = static_cast<char*>(malloc(request->content_len + 1));
    if (!body) {
      httpd_resp_send_err(request, HTTPD_500_INTERNAL_SERVER_ERROR, "Out of memory");
      return ESP_OK;
    }
    int got = 0;
    while (got < request->content_len) {
      const int read = httpd_req_recv(request, body + got, request->content_len - got);
      if (read == HTTPD_SOCK_ERR_TIMEOUT) {
        continue;
      }
      if (read <= 0) {
        free(body);
        return ESP_FAIL;
      }
      got += read;
    }
    body[got] = '\0';
  }

  const char* method = request->method == HTTP_GET ? "GET" : "POST";
  WebResult result = webDispatch(method, request->uri, body);
  free(body);
  reply(request, result);
  return ESP_OK;
}

void registerRoute(const char* uri, httpd_method_t method) {
  httpd_uri_t route = {};
  route.uri = uri;
  route.method = method;
  route.handler = dispatch;
  httpd_register_uri_handler(server, &route);
}

}  // namespace

bool httpsBegin(uint8_t* cert, size_t certLen, uint8_t* key, size_t keyLen) {
  httpd_ssl_config_t config = {};
  espPoweronSslConfig(&config);
  config.cacert_pem = cert;
  config.cacert_len = certLen;
  config.prvtkey_pem = key;
  config.prvtkey_len = keyLen;

  const esp_err_t started = httpd_ssl_start(&server, &config);
  if (started != ESP_OK) {
    Serial.printf("HTTPS start failed: %d\n", started);
    server = nullptr;
    return false;
  }
  ownedCert = cert;
  ownedKey = key;

  registerRoute("/", HTTP_GET);
  registerRoute("/settings", HTTP_GET);
  registerRoute("/logs", HTTP_GET);
  registerRoute("/style.css", HTTP_GET);
  registerRoute("/favicon.ico", HTTP_GET);
  registerRoute("/api/status", HTTP_GET);
  registerRoute("/api/settings", HTTP_GET);
  registerRoute("/api/logs", HTTP_GET);
  registerRoute("/api/settings", HTTP_POST);
  registerRoute("/api/enable", HTTP_POST);
  registerRoute("/api/cert", HTTP_POST);
  registerRoute("/api/key", HTTP_POST);
  return true;
}

void httpsLoop() {}

#endif
