/*
 * OUI Lookup for ESP32
 * Uses the OUI Master Database static API
 *
 * Repository: https://github.com/dagnazty/OUI-Master-Database
 * API Base: https://dagnazty.github.io/OUI-Master-Database/api/
 *
 * Original database by Ringmast4r:
 * https://github.com/Ringmast4r/OUI-Master-Database
 *
 * Required Libraries:
 * - ArduinoJson (install via Library Manager)
 * - WiFi (built-in for ESP32)
 * - HTTPClient (built-in for ESP32)
 */

#include <ArduinoJson.h>
#include <HTTPClient.h>
#include <WiFi.h>

// ========== CONFIGURATION ==========
const char *WIFI_SSID = "YOUR_WIFI_SSID";
const char *WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";

// API Base URL
const char *API_BASE = "https://dagnazty.github.io/OUI-Master-Database/api/";

// ========== DATA STRUCTURES ==========
struct OUIResult {
  bool found;
  String manufacturer;
  String shortName;
  String deviceType;
  String country;
  String oui;
};

// ========== HELPER FUNCTIONS ==========

/**
 * Normalize MAC address to OUI format (XX:XX:XX)
 * Accepts: 00:00:0C:12:34:56, 00-00-0C-12-34-56, 00000C123456
 */
String macToOUI(const String &mac) {
  String clean = "";

  // Extract only hex characters
  for (unsigned int i = 0; i < mac.length() && clean.length() < 6; i++) {
    char c = mac.charAt(i);
    if (isxdigit(c)) {
      clean += (char)toupper(c);
    }
  }

  // Format as XX:XX:XX
  if (clean.length() >= 6) {
    return clean.substring(0, 2) + ":" + clean.substring(2, 4) + ":" +
           clean.substring(4, 6);
  }

  return "";
}

/**
 * Get first byte prefix (first 2 hex chars) for API lookup
 */
String getPrefix(const String &mac) {
  String clean = "";

  for (unsigned int i = 0; i < mac.length() && clean.length() < 2; i++) {
    char c = mac.charAt(i);
    if (isxdigit(c)) {
      clean += (char)toupper(c);
    }
  }

  return clean;
}

// ========== MAIN LOOKUP FUNCTION ==========

/**
 * Look up manufacturer information for a MAC address
 *
 * @param mac MAC address in any format
 * @return OUIResult struct with lookup results
 */
OUIResult lookupOUI(const String &mac) {
  OUIResult result = {false, "", "", "", "", ""};

  String prefix = getPrefix(mac);
  String oui = macToOUI(mac);

  if (prefix.length() < 2 || oui.length() < 8) {
    Serial.println("[OUI] Invalid MAC address format");
    return result;
  }

  result.oui = oui;

  // Build API URL
  String url = String(API_BASE) + prefix + ".json";

  Serial.print("[OUI] Fetching: ");
  Serial.println(url);

  HTTPClient http;
  http.begin(url);
  http.setTimeout(10000); // 10 second timeout

  int httpCode = http.GET();

  if (httpCode == HTTP_CODE_OK) {
    String payload = http.getString();

    // Parse JSON
    // Allocate enough memory for the prefix file (~30-80KB typical)
    // Using DynamicJsonDocument to handle variable sizes
    DynamicJsonDocument doc(65536); // 64KB - adjust if needed

    DeserializationError error = deserializeJson(doc, payload);

    if (!error) {
      // Look up our specific OUI in the prefix data
      JsonObject entry = doc[oui];

      if (!entry.isNull()) {
        result.found = true;
        result.manufacturer = entry["m"].as<String>();

        // These fields may be null
        if (!entry["s"].isNull()) {
          result.shortName = entry["s"].as<String>();
        }
        if (!entry["t"].isNull()) {
          result.deviceType = entry["t"].as<String>();
        }
        if (!entry["c"].isNull()) {
          result.country = entry["c"].as<String>();
        }

        Serial.println("[OUI] Found!");
      } else {
        Serial.println("[OUI] OUI not in database");
      }
    } else {
      Serial.print("[OUI] JSON parse error: ");
      Serial.println(error.c_str());
    }
  } else if (httpCode == HTTP_CODE_NOT_FOUND) {
    Serial.println("[OUI] Prefix file not found (no OUIs with this prefix)");
  } else {
    Serial.print("[OUI] HTTP error: ");
    Serial.println(httpCode);
  }

  http.end();
  return result;
}

/**
 * Print OUI result to Serial
 */
void printOUIResult(const String &mac, const OUIResult &result) {
  Serial.println("\n========================================");
  Serial.print("MAC Address:  ");
  Serial.println(mac);
  Serial.print("OUI:          ");
  Serial.println(result.oui);
  Serial.println("----------------------------------------");

  if (result.found) {
    Serial.print("Manufacturer: ");
    Serial.println(result.manufacturer);

    if (result.shortName.length() > 0) {
      Serial.print("Short Name:   ");
      Serial.println(result.shortName);
    }

    if (result.deviceType.length() > 0) {
      Serial.print("Device Type:  ");
      Serial.println(result.deviceType);
    }

    if (result.country.length() > 0) {
      Serial.print("Country:      ");
      Serial.println(result.country);
    }
  } else {
    Serial.println("Status:       NOT FOUND");
  }

  Serial.println("========================================\n");
}

// ========== ARDUINO SETUP & LOOP ==========

void setup() {
  Serial.begin(115200);
  delay(1000);

  Serial.println("\n\n");
  Serial.println("==============================================");
  Serial.println("  OUI Master Database Lookup - ESP32 Example");
  Serial.println("==============================================\n");

  // Connect to WiFi
  Serial.print("Connecting to WiFi: ");
  Serial.println(WIFI_SSID);

  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 30) {
    delay(500);
    Serial.print(".");
    attempts++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\n✓ WiFi Connected!");
    Serial.print("  IP Address: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("\n✗ WiFi Connection Failed!");
    Serial.println("  Check your SSID and password");
    return;
  }

  Serial.println("\n--- Running Test Lookups ---\n");

  // Test MAC addresses
  String testMACs[] = {
      "00:00:0C:12:34:56", // Cisco
      "3C:D9:2B:AA:BB:CC", // HP
      "AC:DE:48:11:22:33", // Private/Apple range
      "24:18:C6:44:55:66", // Espressif (ESP32)
      "B8:27:EB:AA:BB:CC", // Raspberry Pi
      "DC:A6:32:11:22:33", // Raspberry Pi (Pi 4)
  };

  int numTests = sizeof(testMACs) / sizeof(testMACs[0]);

  for (int i = 0; i < numTests; i++) {
    OUIResult result = lookupOUI(testMACs[i]);
    printOUIResult(testMACs[i], result);
    delay(500); // Be nice to the API
  }

  Serial.println("\n--- Test Complete ---");
  Serial.println("You can now use lookupOUI() in your projects!");
}

void loop() {
  // Example: Read MAC from Serial and look it up
  if (Serial.available() > 0) {
    String input = Serial.readStringUntil('\n');
    input.trim();

    if (input.length() >= 6) {
      Serial.print("\nLooking up: ");
      Serial.println(input);

      OUIResult result = lookupOUI(input);
      printOUIResult(input, result);
    }
  }

  delay(100);
}
