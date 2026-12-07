// T.H.I.R.D. Eye - door unit firmware
//
// ESP32 -> opto-isolated relay -> 12 V fail-secure solenoid, plus a buzzer.
// Serial commands from the bench sketch are kept; HTTP is added on top so the
// Raspberry Pi detector can drive it over the local network.
//
// HARDWARE FACTS THIS CODE DEPENDS ON (measured on the bench, 3 Dec 2026):
//   relay jumper is on H, so the input is ACTIVE HIGH
//     GPIO26 HIGH -> coil energised -> COM-NO closed -> bolt RETRACTED -> open
//     GPIO26 LOW  -> coil off       -> contacts open -> bolt EXTENDED  -> locked
//   relay DC+ = ESP32 VIN (5 V), DC- = ESP32 GND, IN = GPIO26
//   buzzer + = GPIO27, buzzer - = GND, active buzzer, driven directly
//   solenoid 11.75 ohm, 1.10 A, 14.1 W at the measured 12.88 V
//   the 12 V loop shares NO ground with the ESP32; isolation is the relay contacts
//
// THE COIL IS THE THING AT RISK. 14.1 W is intermittent duty. Every path that
// can energise the relay runs through applyOutputs(), which is the only function
// in this file that writes RELAY_PIN, and it derives the pin from a deadline
// that is clamped to UNLOCK_MAX_MS. There is deliberately no endpoint that can
// hold the relay closed.

#include <WiFi.h>
#include <WebServer.h>
#include <ESPmDNS.h>

// ---------------------------------------------------------------- configure
const char *WIFI_SSID = "PUT_YOUR_SSID_HERE";
const char *WIFI_PASS = "PUT_YOUR_PASSWORD_HERE";

// Must match LOCK_TOKEN on the Pi. Set to "" to disable the check entirely,
// which is worth doing only if authentication is getting in the way at the
// bench; leave it set for the demonstration.
const char *TOKEN = "thirdeye";

const char *HOSTNAME = "thirdeye-lock";   // reachable as thirdeye-lock.local

// Optional fixed address. Leave USE_STATIC_IP false to take DHCP; set it true
// and fill the four addresses if the Pi keeps losing the lock on the network.
const bool USE_STATIC_IP = false;
IPAddress STATIC_IP(192, 168, 1, 50);
IPAddress GATEWAY(192, 168, 1, 1);
IPAddress SUBNET(255, 255, 255, 0);
IPAddress DNS1(192, 168, 1, 1);

// ------------------------------------------------------------------- pins
const int RELAY_PIN  = 26;                // ACTIVE HIGH, jumper on H
const int BUZZER_PIN = 27;

// ------------------------------------------------------------- safety limits
const unsigned long UNLOCK_DEFAULT_MS = 5000;   // what the dashboard asks for
const unsigned long UNLOCK_MAX_MS     = 5000;   // hard ceiling, thermal
const unsigned long UNLOCK_MIN_MS     = 200;
const unsigned long COOLDOWN_MS       = 15000;  // after the coil de-energises
const unsigned long ALARM_MS          = 20000;

WebServer server(80);

// ------------------------------------------------------------- live state
unsigned long unlockStart = 0;      // 0 when the bolt is out
unsigned long unlockUntil = 0;
unsigned long lastUnlockEnd = 0;    // 0 until the first unlock has completed
unsigned long alarmStart = 0;       // 0 when silent
unsigned long alarmUntil = 0;
String alarmKind = "none";          // "fall" or "fire", for /status
unsigned long unlockCount = 0;

// ISO 8201 T3 evacuation pattern: three 0.5 s blasts, 1.5 s silence, 4 s cycle.
static bool t3(unsigned long t) {
  unsigned long p = t % 4000;
  return (p < 500) || (p >= 1000 && p < 1500) || (p >= 2000 && p < 2500);
}

// The ONLY writer of RELAY_PIN. Called every loop pass and after every change.
static void applyOutputs() {
  unsigned long now = millis();

  if (unlockUntil && (long)(now - unlockUntil) >= 0) {
    unlockUntil = 0;
    unlockStart = 0;
    lastUnlockEnd = now ? now : 1;
    Serial.println("locked");
  }
  if (alarmUntil && (long)(now - alarmUntil) >= 0) {
    alarmUntil = 0;
    alarmStart = 0;
    alarmKind = "none";
    Serial.println("alarm ended");
  }

  digitalWrite(RELAY_PIN, unlockUntil ? HIGH : LOW);
  digitalWrite(BUZZER_PIN,
               (alarmUntil && t3(now - alarmStart)) ? HIGH : LOW);
}

static unsigned long cooldownLeft() {
  if (!lastUnlockEnd) return 0;
  unsigned long gone = millis() - lastUnlockEnd;
  return gone >= COOLDOWN_MS ? 0 : COOLDOWN_MS - gone;
}

static unsigned long msLeft(unsigned long until) {
  if (!until) return 0;
  long d = (long)(until - millis());
  return d > 0 ? (unsigned long)d : 0;
}

// Returns an HTTP status and fills msg. Never holds the coil past the ceiling.
static int startUnlock(unsigned long want, String &msg) {
  if (unlockUntil) {
    msg = "already unlocked, " + String(msLeft(unlockUntil)) + " ms left";
    return 409;
  }
  unsigned long cd = cooldownLeft();
  if (cd) {
    msg = "cooldown, " + String(cd) + " ms left";
    return 429;
  }
  if (want < UNLOCK_MIN_MS) want = UNLOCK_MIN_MS;
  if (want > UNLOCK_MAX_MS) want = UNLOCK_MAX_MS;

  unlockStart = millis();
  unlockUntil = unlockStart + want;
  unlockCount++;
  applyOutputs();
  Serial.print("UNLOCKED for ");
  Serial.print(want);
  Serial.println(" ms");
  msg = "unlocked for " + String(want) + " ms";
  return 200;
}

static void startAlarm(const char *kind) {
  alarmStart = millis();
  alarmUntil = alarmStart + ALARM_MS;
  alarmKind = kind;
  applyOutputs();
  Serial.print("--- ");
  Serial.print(kind);
  Serial.println(" ALARM ---");
}

static void stopAll(const char *why) {
  if (unlockUntil) {
    unlockUntil = 0;
    unlockStart = 0;
    lastUnlockEnd = millis();
  }
  alarmUntil = 0;
  alarmStart = 0;
  alarmKind = "none";
  applyOutputs();                      // drives the relay LOW
  Serial.print("--- stopped: ");
  Serial.println(why);
}

// ------------------------------------------------------------------- http
static bool authorised() {
  if (!TOKEN || !TOKEN[0]) return true;          // check disabled
  String a = server.header("Authorization");
  if (a.startsWith("Bearer ") && a.substring(7) == TOKEN) return true;
  if (server.header("X-Token") == TOKEN) return true;
  return false;
}

static bool guard() {
  if (authorised()) return true;
  digitalWrite(BUZZER_PIN, HIGH);                // short audible reject
  delay(120);
  applyOutputs();
  server.send(401, "text/plain", "bad or missing token\n");
  Serial.println("401 rejected");
  return false;
}

static void handleStatus() {                     // deliberately unauthenticated
  String j = "{";
  j += "\"lock\":\"" + String(unlockUntil ? "unlocked" : "locked") + "\"";
  j += ",\"unlock_ms_left\":" + String(msLeft(unlockUntil));
  j += ",\"alarm\":" + String(alarmUntil ? "true" : "false");
  j += ",\"alarm_kind\":\"" + alarmKind + "\"";
  j += ",\"alarm_ms_left\":" + String(msLeft(alarmUntil));
  j += ",\"cooldown_ms_left\":" + String(cooldownLeft());
  j += ",\"unlock_count\":" + String(unlockCount);
  j += ",\"uptime_s\":" + String(millis() / 1000);
  j += ",\"rssi\":" + String(WiFi.RSSI());
  j += ",\"ip\":\"" + WiFi.localIP().toString() + "\"";
  j += "}\n";
  server.send(200, "application/json", j);
}

static void handleUnlock() {
  if (!guard()) return;
  unsigned long want = UNLOCK_DEFAULT_MS;
  if (server.hasArg("ms")) want = (unsigned long)server.arg("ms").toInt();
  String msg;
  int code = startUnlock(want, msg);
  server.send(code, "text/plain", msg + "\n");
}

// The alarm does NOT unlock. Section 3.2.6 of the report: the bolt is released
// when the caregiver confirms on the dashboard, which then calls /unlock.
static void handleAlarm() {
  if (!guard()) return;
  startAlarm("fall");
  server.send(200, "text/plain", "fall alarm started, awaiting confirmation\n");
}

static void handleFire() {
  if (!guard()) return;
  startAlarm("fire");
  server.send(200, "text/plain", "fire alarm started\n");
}

static void handleLock() {
  if (!guard()) return;
  stopAll("locked by request");
  server.send(200, "text/plain", "locked, alarm silenced\n");
}

static void handleRoot() {
  server.send(200, "text/plain",
              "T.H.I.R.D. Eye door unit\n"
              "GET  /status           no token, JSON\n"
              "POST /unlock?ms=5000   token, timed pulse, max 5000 ms\n"
              "POST /alarm            token, fall alarm, no unlock\n"
              "POST /fire             token, fire alarm, no unlock\n"
              "POST /lock             token, relock and silence now\n");
}

static void route(const char *path, void (*fn)()) {
  server.on(path, HTTP_GET, fn);                 // GET is allowed for bench use
  server.on(path, HTTP_POST, fn);
}

// ------------------------------------------------------------------ setup
void setup() {
  pinMode(RELAY_PIN, OUTPUT);
  digitalWrite(RELAY_PIN, LOW);        // locked, before anything else can run
  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(BUZZER_PIN, LOW);

  Serial.begin(115200);
  delay(300);
  Serial.println("\nT.H.I.R.D. Eye - door unit");

  if (USE_STATIC_IP) WiFi.config(STATIC_IP, GATEWAY, SUBNET, DNS1);
  WiFi.mode(WIFI_STA);
  WiFi.setHostname(HOSTNAME);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("joining ");
  Serial.print(WIFI_SSID);
  for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) {
    delay(500);
    Serial.print(".");
  }
  Serial.println();
  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("  LOCK_URL=http://");
    Serial.print(WiFi.localIP());
    Serial.println("   <- set this on the Pi");
    if (MDNS.begin(HOSTNAME)) {
      MDNS.addService("http", "tcp", 80);
      Serial.printf("  also http://%s.local\n", HOSTNAME);
    }
  } else {
    Serial.println("  no wifi. serial commands still work, HTTP does not.");
  }

  const char *hdrs[] = {"Authorization", "X-Token"};
  server.collectHeaders(hdrs, 2);
  route("/unlock", handleUnlock);
  route("/alarm", handleAlarm);
  route("/fall", handleAlarm);          // alias, same handler
  route("/fire", handleFire);
  route("/lock", handleLock);
  server.on("/status", HTTP_GET, handleStatus);
  server.on("/", HTTP_GET, handleRoot);
  server.begin();

  Serial.println("  serial: f = fall alarm  u = unlock  b = buzzer  x = stop");
}

// ------------------------------------------------------------------- loop
void loop() {
  server.handleClient();
  applyOutputs();                       // relay and buzzer derived every pass

  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') continue;
    if (c == 'f') {
      startAlarm("fall");
    } else if (c == 'u') {
      String msg;
      startUnlock(UNLOCK_DEFAULT_MS, msg);
      Serial.println(msg);
    } else if (c == 'b') {
      startAlarm("fire");
    } else if (c == 'x') {
      stopAll("serial x");
    } else if (c == 's') {
      Serial.printf("lock=%s unlock_left=%lu alarm_left=%lu cooldown=%lu\n",
                    unlockUntil ? "unlocked" : "locked",
                    msLeft(unlockUntil), msLeft(alarmUntil), cooldownLeft());
    }
  }
}
