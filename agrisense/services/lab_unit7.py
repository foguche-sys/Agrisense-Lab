"""Unit 5 (file named after the old Unit 7): The Internet of Things on the farm (Dec 2026). Six labs that use the kit as a complete IoT system: devices,
networks (I2C, RS485, Wi-Fi, LoRa), the cloud (website feeds and the team API), apps (dashboards, rules, alerts) and security.

The team API (routes/api.py): GET /api/v1/feeds, GET/POST /api/v1/feeds/<feed>/data, GET /api/v1/feeds/<feed>/data/last,
with the team key in the X-Team-Key header (or ?x-team-key= for a quick browser test). Outputs need the teacher's unlock.
UNO R4 WiFi code uses WiFiS3 (built in) and ArduinoHttpClient (Library Manager).
"""
from .lab_unit6 import UPLOAD

SITE = "agrisense-lab.onrender.com"
SECRETS = '''// secrets.h  (a second tab in your sketch: the arrow menu > New Tab > secrets.h)
// Never share this file or paste it in chat. Your teacher can revoke the key if it leaks.
#define WIFI_SSID "school-wifi-name"
#define WIFI_PASS "school-wifi-password"
#define TEAM_KEY  "paste-your-team-key-here"
'''

CODE = {}
CODE["5.3"] = r'''// Lesson 5.3 Send your own data to the cloud: the UNO R4 works out VPD from the AIR pod and posts it
// to your team's "vpd" feed every 60 s over Wi-Fi. Needs: secrets.h (WIFI_SSID, WIFI_PASS, TEAM_KEY),
// the ArduinoHttpClient library (Library Manager) and a feed called "vpd" (Field Studio > Feeds > New feed).
#include <WiFiS3.h>
#include <ArduinoHttpClient.h>
#include <AgriSenseStudent.h>
#include <math.h>
#include "secrets.h"

const char HOST[] = "agrisense-lab.onrender.com";
const char FEED[] = "vpd";                    // the feed's short name
const unsigned long EVERY_MS = 60000;         // one value a minute

WiFiSSLClient tls;                            // secure (https) connection
HttpClient http(tls, HOST, 443);
AgriSenseStudent trainer;

void connectWiFi() {
  while (WiFi.status() != WL_CONNECTED) {
    Serial.println("Joining Wi-Fi...");
    WiFi.begin(WIFI_SSID, WIFI_PASS);
    delay(5000);
  }
  Serial.print("Wi-Fi OK, signal "); Serial.print(WiFi.RSSI()); Serial.println(" dBm");
}

float vpd(float tempC, float humidity) {
  float svp = 0.6108 * exp(17.27 * tempC / (tempC + 237.3));
  return svp * (1.0 - humidity / 100.0);
}

int sendValue(const char* feed, float value) {
  String path = String("/api/v1/feeds/") + feed + "/data";
  String body = String("{\"value\":") + String(value, 2) + "}";
  http.beginRequest();
  http.post(path);
  http.sendHeader("Content-Type", "application/json");
  http.sendHeader("X-Team-Key", TEAM_KEY);
  http.sendHeader("Content-Length", body.length());
  http.beginBody();
  http.print(body);
  http.endRequest();
  int code = http.responseStatusCode();
  String reply = http.responseBody();
  Serial.print("Sent "); Serial.print(value, 2); Serial.print(" -> HTTP "); Serial.print(code);
  Serial.print("  "); Serial.println(reply);
  return code;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  trainer.begin();
  connectWiFi();
}

void loop() {
  connectWiFi();                              // rejoins if Wi-Fi dropped
  if (trainer.update() && trainer.hasAir()) {
    sendValue(FEED, vpd(trainer.airTemp(), trainer.humidity()));
  } else {
    Serial.println("No AIR pod reading; nothing sent.");
  }
  delay(EVERY_MS);
}
'''
CODE["5.4"] = r'''// Lesson 5.4 Control from the cloud: the UNO reads a set point from your "refill-point" feed on the website,
// so anyone on the team can change it from a browser. It shows DRY or OK and the LED bar, and checks every 30 s.
#include <WiFiS3.h>
#include <ArduinoHttpClient.h>
#include <AgriSenseStudent.h>
#include "secrets.h"

const char HOST[] = "agrisense-lab.onrender.com";
WiFiSSLClient tls;
HttpClient http(tls, HOST, 443);
AgriSenseStudent trainer;
float refillPoint = 20.0;                     // used until the cloud answers

void connectWiFi() {
  while (WiFi.status() != WL_CONNECTED) { Serial.println("Joining Wi-Fi..."); WiFi.begin(WIFI_SSID, WIFI_PASS); delay(5000); }
}

// GET the latest value of a feed. Returns true and puts the number in out if it worked.
bool readFeed(const char* feed, float &out) {
  String path = String("/api/v1/feeds/") + feed + "/data/last";
  http.beginRequest();
  http.get(path);
  http.sendHeader("X-Team-Key", TEAM_KEY);
  http.endRequest();
  int code = http.responseStatusCode();
  String reply = http.responseBody();         // like {"ok":true,"value":"21.5",...}
  if (code != 200) { Serial.print("HTTP "); Serial.println(code); return false; }
  int i = reply.indexOf("\"value\":");
  if (i < 0) return false;
  i += 8;
  while (i < (int)reply.length() && (reply[i] == ' ' || reply[i] == '"')) i++;
  String number = reply.substring(i);
  if (number.startsWith("null")) return false;
  out = number.toFloat();
  return true;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  trainer.begin();
  connectWiFi();
}

void loop() {
  connectWiFi();
  float fromCloud;
  if (readFeed("refill-point", fromCloud)) refillPoint = fromCloud;
  if (trainer.update() && trainer.probeOk()) {
    float m = trainer.moisture();
    int segments = (int)(m / 5.0 + 0.5);
    trainer.ledBar(segments > 10 ? 10 : segments);
    Serial.print("Moisture "); Serial.print(m, 1);
    Serial.print(" %  refill point (from the cloud) "); Serial.print(refillPoint, 1);
    Serial.println(m < refillPoint ? "  DRY" : "  OK");
  }
  delay(30000);
}
'''
CODE["5.5"] = r'''// Lesson 5.5 How far does Wi-Fi reach? Print the Wi-Fi signal strength (RSSI) every second while you walk.
// Needs only secrets.h with WIFI_SSID and WIFI_PASS (TEAM_KEY can stay as it is).
#include <WiFiS3.h>
#include "secrets.h"

void setup() {
  Serial.begin(115200);
  pinMode(LED_BUILTIN, OUTPUT);
  delay(1500);
  while (WiFi.status() != WL_CONNECTED) { Serial.println("Joining Wi-Fi..."); WiFi.begin(WIFI_SSID, WIFI_PASS); delay(5000); }
  Serial.println("seconds,rssi_dBm");
}

void loop() {
  long rssi = WiFi.RSSI();                    // about -30 (very close) to -90 (about to drop)
  Serial.print(millis() / 1000); Serial.print(","); Serial.println(rssi);
  int bars = rssi > -55 ? 4 : rssi > -67 ? 3 : rssi > -75 ? 2 : rssi > -85 ? 1 : 0;
  digitalWrite(LED_BUILTIN, bars <= 1 ? HIGH : LOW);   // board LED on = weak signal
  delay(1000);
}
'''


def _wifi_upload(key, see):
    return {"title": "Upload the code", "why": "The same five upload steps as Unit 4, plus a secrets tab for Wi-Fi and the key.",
            "do": UPLOAD[:3] + ["Make a second tab called secrets.h (arrow menu at the right of the tabs > New Tab) and paste the secrets template below into it. "
                               "Fill in the Wi-Fi name, password and your team key (from your teacher or the API & keys tab)."] + UPLOAD[3:]
                  + ["IoT lessons also need the ArduinoHttpClient library once: Tools > Manage Libraries, search ArduinoHttpClient, Install."],
            "code": SECRETS + "\n// ---------------- main sketch ----------------\n" + CODE[key], "see": see,
            "fix": ["Joining Wi-Fi... forever: wrong name or password in secrets.h, or the network is 5 GHz only (the UNO R4 needs 2.4 GHz).",
                    "HTTP 401: the team key is wrong or expired; make a new one on API & keys.",
                    "HTTP -1 or -3: the website was asleep; wait a minute and it answers the next time.",
                    "'ArduinoHttpClient.h: No such file': install it in Tools > Manage Libraries."],
            "check": "The Serial Monitor shows HTTP 200."}


LABS = {
    "5.1": {
        "hook": "A connected farm has dozens of devices sending data to the cloud and getting commands back. Your kit is one. "
                "Today you take it apart, on paper, into the four layers of the Internet of Things.",
        "goal": "Identify every device, network, cloud service and app in the kit, and trace how one reading becomes one action.",
        "need": ["The kit, powered", "The website: School > Devices, Field Studio > Feeds and Dashboards", "The four-layer sheet"],
        "safety": [],
        "intro": ["The Internet of Things (IoT) has four layers. THINGS: devices with sensors and outputs (the Trainer, the Build Deck, field nodes, the pump node). "
                  "NETWORKS: how data moves (I2C inside the board, RS485 to the probe, Wi-Fi to the school router, LoRa radio from field nodes to the gateway). "
                  "CLOUD: where data is stored and processed (the AgriSense website's feeds, rules and safety checks). APPS: what people use (dashboards, alerts, the AI Lab).",
                  "Every device has an identity (serial number and key), reports when it was last seen and how strong its signal is (RSSI in dBm: -50 is strong, -85 is weak)."],
        "parts": [
            ("Trainer Board", "Thing", "Sensors, outputs, safety rules", "Wi-Fi: posts every 5 s, checks for commands every 1 s"),
            ("Build Deck node E", "Thing", "Soil sensor station", "Wi-Fi: one reading a minute"),
            ("Field nodes and pump node (Field add-on)", "Thing", "Outdoor soil sensing and valve control", "LoRa radio to the gateway"),
            ("Gateway (Field add-on)", "Network", "Collects LoRa messages and forwards them", "LoRa in, Wi-Fi out"),
            ("Website feeds", "Cloud", "Stores every reading with time", "API with device and team keys"),
            ("Dashboards, rules, alerts", "App", "Show, decide, warn", "Your browser"),
        ],
        "steps": [
            {"title": "Find the things", "why": "Every IoT system starts with its devices.",
             "do": ["Open School > Devices (or ask your teacher to show it). For each device write: name, serial, last seen and signal (dBm)."],
             "see": "The Trainer and the Build Deck listed as Online with a signal number.", "fix": [], "check": "Device table filled."},
            {"title": "Name the networks", "why": "Data changes network several times on its way.",
             "do": ["For one soil reading, write each network it crosses: probe to Trainer (RS485), Trainer to router (Wi-Fi), router to website (internet).",
                    "Do the same for an AIR pod reading (I2C first)."],
             "see": "Two chains of networks.", "fix": [], "check": "Both chains written."},
            {"title": "Explore the cloud", "why": "The cloud stores data so apps can use it.",
             "do": ["Open Field Studio > Feeds. Pick your moisture feed and open it: read the last 10 values and their times.",
                    "How often do new values arrive?"],
             "see": "A new value every few seconds from the Trainer.", "fix": [], "check": "The time gap between values written."},
            {"title": "Draw the four layers", "why": "A layer drawing is how IoT engineers explain a system.",
             "do": ["Draw four horizontal bands: Things, Networks, Cloud, Apps. Put every part of the kit in its band.",
                    "Draw one arrow path: soil probe reading → moisture rule → pump runs."],
             "see": "Every part placed and one full path drawn.", "fix": [], "check": "Drawing in your journal."},
        ],
        "table": ["Device", "Serial", "Last seen", "Signal (dBm)", "Network"],
        "rows": ["Trainer Board", "Build Deck", "Gateway (if any)", "Field node (if any)"],
        "questions": ["Which layer would stop working if the school Wi-Fi went down, and what would still work?",
                      "Why do field nodes use LoRa instead of Wi-Fi?", "What is one benefit and one risk of farm data being in the cloud?"],
        "challenge": "Find out what the Trainer still does safely on its own if the website cannot be reached.",
        "exit": "Name the four layers of IoT with one kit example each.",
        "words": {"IoT": "Internet of Things: devices that sense, connect and act through the internet.", "RSSI": "Received signal strength, in dBm; closer to 0 is stronger.",
                  "Cloud": "Computers on the internet that store and process data.", "Gateway": "A device that passes data between two kinds of network."},
        "ffa": ["CDE practice: ATMS emerging technology (connected systems).", "Career Ready Practices: CRP.11, CRP.04."],
    },
    "5.2": {
        "hook": "Behind every dashboard is an API: a door that programs use to read and write data. Get your team's key and talk to the cloud directly.",
        "goal": "Make a custom feed, add data to it, make a team key and read your feeds through the API in a browser.",
        "need": ["The website: Field Studio > Feeds and API & keys", "A browser tab", "Your teacher (to make or share the team key)"],
        "safety": ["The team key is a password for your team's data. Never post it, share it in chat or put it in shared code. "
                   "Putting it in a link (step 4) is only for a quick test: links are saved in browser history."],
        "intro": ["An API (application programming interface) is a set of web addresses a program can call. Ours: /api/v1/feeds lists your feeds; "
                  "/api/v1/feeds/<feed>/data reads (GET) or adds (POST) values; /api/v1/feeds/<feed>/data/last gives the newest value. "
                  "Answers come back as JSON, text that programs read easily: {\"ok\": true, \"value\": \"23.4\"}.",
                  "Every call must carry your team key in a header called X-Team-Key, so the website knows which team is asking and what it may do. "
                  "Sensor feeds written by the Trainer are read-only; outputs need your teacher's unlock."],
        "parts": [],
        "steps": [
            {"title": "Make a custom feed", "why": "Your own feeds hold data you collect: plant height, a set point, a calculated value.",
             "do": ["Field Studio > Feeds > New feed. Name: plant height. Unit: cm. Create feed.", "Open the feed and add three values (for example 4.5, 5.0, 5.8) with Add."],
             "see": "Three values with times in the feed.", "fix": [], "check": "Feed made with three values."},
            {"title": "Make the team key", "why": "Programs need a key to use the API.",
             "do": ["Open API & keys. Your teacher (or a team member allowed) clicks Make a key.",
                    "Copy the key at once into a safe place your teacher chooses; it is shown only once."],
             "see": "A key, then 'Key ending …' with an expiry date.", "fix": ["No Make a key button: your teacher must make it."], "check": "Key saved safely."},
            {"title": "Read the JSON", "why": "Knowing the answer format lets you write code that uses it.",
             "do": ["On API & keys, read the example calls (Python, Arduino, curl) for your feed.", "Write down the address for your plant height feed's latest value."],
             "see": "An address ending in .plant-height/data/last.", "fix": [], "check": "Address written."},
            {"title": "Call the API from a browser", "why": "Seeing raw JSON shows what your code will receive.",
             "do": ["In a new tab type: https://" + SITE + "/api/v1/feeds/<your team>.plant-height/data/last?x-team-key=YOUR_KEY",
                    "Then try .moisture/data/last instead.", "Close the tab and clear it from history when done."],
             "see": "JSON such as {\"ok\": true, \"feed\": \"…plant-height\", \"value\": \"5.8\", \"created_at\": \"…\"}.",
             "fix": ["401 Unauthorized: the key is wrong, missing or expired.", "404: the feed name is wrong; copy it from the Feeds list."],
             "check": "JSON for both feeds written in the table."},
        ],
        "table": ["Call", "Address (shortened)", "Answer (value)"],
        "rows": ["plant-height last", "moisture last", "list of feeds"],
        "questions": ["What does the X-Team-Key header prove to the website?", "Why can you not write to the Trainer's moisture feed through the API?",
                      "Why is putting a key in a link risky?"],
        "challenge": "Open /api/v1/feeds?x-team-key=… and count how many feeds your team has.",
        "exit": "Write the three parts of an API call: the address, the method (GET or POST) and the key.",
        "words": {"API": "Web addresses programs use to read and write data.", "JSON": "Text format for data: names and values in braces.",
                  "Header": "Extra information sent with a web request, such as a key.", "GET / POST": "Read data / send data."},
        "ffa": ["CDE practice: ATMS emerging technology (data systems).", "Career Ready Practices: CRP.11, CRP.09 (integrity with data)."],
    },
    "5.3": {
        "hook": "Your UNO can calculate something the Trainer does not: VPD. Make it an IoT device that sends that value to the cloud every minute, where your dashboard and rules can use it.",
        "goal": "Connect the UNO R4 to Wi-Fi, post a calculated value to your own feed with the team key, and chart it on a dashboard.",
        "need": ["UNO R4 WiFi with Qwiic to STUDENT QWIIC", "Trainer with the AIR pod", "The team key and the school Wi-Fi name and password (from your teacher)",
                 "A custom feed named vpd (Field Studio > Feeds > New feed, unit kPa)"],
        "safety": ["Keep secrets.h private. Before you share code or a screenshot, remove the Wi-Fi password and key."],
        "intro": ["The UNO R4 WiFi has Wi-Fi built in. WiFiS3 connects it to the network; ArduinoHttpClient sends HTTPS requests; WiFiSSLClient keeps the data encrypted.",
                  "The program does sense (AIR pod), compute (VPD function from 4.6) and send (POST to /api/v1/feeds/vpd/data). Secrets live in a separate secrets.h tab so the main code can be shared safely."],
        "parts": [],
        "steps": [
            {"title": "Make the vpd feed", "why": "The cloud needs somewhere to store your value.", "do": ["Field Studio > Feeds > New feed. Name vpd, unit kPa."],
             "see": "A feed called vpd.", "fix": [], "check": "Feed made."},
            _wifi_upload("5.3", "Wi-Fi OK, signal … dBm, then once a minute: Sent 1.12 -> HTTP 200 {\"ok\":true,…}."),
            {"title": "Chart it", "why": "The cloud makes your data useful to everyone on the team.",
             "do": ["Add a Line chart widget for the vpd feed to your dashboard.", "Breathe on the AIR pod and watch the next point drop."],
             "see": "A line that grows by one point a minute and dips after you breathe on the pod.", "fix": [], "check": "Chart on the dashboard."},
            {"title": "Add an alert", "why": "IoT is most useful when it warns people.",
             "do": ["Field Studio > Rules > New rule: When feed vpd is below 0.6, Then send an alert. Save."], "see": "An alert after a few damp readings.", "fix": [],
             "check": "Rule saved and tested."},
        ],
        "table": ["Time", "VPD sent (kPa)", "HTTP code", "On the chart?"],
        "rows": ["Minute 1", "Minute 2", "Minute 3", "After breathing on the pod"],
        "questions": ["Why is secrets.h kept in a separate tab?", "What does HTTP 200 mean, and what would 401 mean?", "Why is a calculated feed like VPD useful to a grower?"],
        "challenge": "Send a second feed, dew point, from the same program.",
        "exit": "Name the three things your program does every minute.",
        "words": {"HTTPS": "Encrypted web requests.", "HTTP status code": "A number the server answers with: 200 OK, 401 not allowed, 404 not found.",
                  "Endpoint": "One API address, such as /api/v1/feeds/vpd/data."},
        "ffa": ["Research SAE: cloud-logged climate data for a school greenhouse.", "CDE practice: ATMS emerging technology.", "Career Ready Practices: CRP.11, CRP.09."],
    },
    "5.4": {
        "hook": "A grower in town changes the watering set point on a phone and the controller in the field follows. That is cloud-to-device control. Build it.",
        "goal": "Make the UNO read a set point from a cloud feed, use it in its decision, and change it from the website while the program runs.",
        "need": ["UNO R4 WiFi with Qwiic to STUDENT QWIIC", "Trainer with probe in soil", "secrets.h from 5.3", "A custom feed named refill point (unit %)"],
        "safety": ["The program only displays DRY or OK and the LED bar; it does not run the pump. Any watering still goes through askForWater and the Trainer's checks."],
        "intro": ["So far data went up. Now it comes down: the UNO GETs /api/v1/feeds/refill-point/data/last every 30 seconds and uses the value as its set point. "
                  "If the cloud cannot be reached it keeps the last good value, a key idea in IoT called fail-safe behaviour."],
        "parts": [],
        "steps": [
            {"title": "Make the set-point feed", "why": "A feed can hold a setting as well as a reading.",
             "do": ["Field Studio > Feeds > New feed. Name refill point, unit %. Open it and add your tray's refill point (for example 20.5)."],
             "see": "The feed shows 20.5.", "fix": [], "check": "Feed made with one value."},
            _wifi_upload("5.4", "Moisture … %  refill point (from the cloud) 20.5  OK (or DRY), every 30 s."),
            {"title": "Change it from the cloud", "why": "This proves cloud-to-device control works.",
             "do": ["On the refill point feed, Add a value above today's moisture (for example 40).", "Within 30 seconds the Serial Monitor should say DRY.",
                    "Add your real refill point back."],
             "see": "The message changes from OK to DRY within 30 s, and back.", "fix": ["It never changes: check the feed name is exactly refill-point in the code and the key is right."],
             "check": "Both changes seen."},
            {"title": "Test the fail-safe", "why": "Good IoT devices keep working when the network fails.",
             "do": ["Ask your teacher to revoke the team key for a minute (this acts like losing the cloud). What does the program do?", "Make a new key, update secrets.h and upload again."],
             "see": "HTTP 401 printed, but the program keeps using the last refill point.", "fix": [], "check": "Behaviour written."},
        ],
        "table": ["Action on the website", "Time until the UNO changed (s)", "Serial Monitor message"],
        "rows": ["Set 40 %", "Set back to refill point", "Key revoked"],
        "questions": ["Why read the set point every 30 s instead of every second?", "What is fail-safe behaviour, and how does this program show it?",
                      "Who should be allowed to change a set point on a real farm, and why?"],
        "challenge": "Add a second cloud feed, beep on (1 or 0), that turns the dry beep on or off from the website.",
        "exit": "Explain in one sentence the difference between sending data up and receiving a command down.",
        "words": {"Set point": "The target value a controller compares with.", "Fail-safe": "Staying safe when something fails.", "Polling": "Asking again and again at set times."},
        "ffa": ["CDE practice: ATMS (remote control systems).", "Career Ready Practices: CRP.08, CRP.11."],
    },
    "5.5": {
        "hook": "Wi-Fi works in the classroom, but a field can be a mile from the barn. Measure how far Wi-Fi reaches, then see why farms use LoRa radio.",
        "goal": "Measure Wi-Fi signal strength with distance, find where it drops, and compare Wi-Fi with LoRa for farm sensors.",
        "need": ["UNO R4 WiFi on a laptop (battery) with USB", "secrets.h with Wi-Fi name and password", "A tape measure or counted steps",
                 "Field add-on gateway and a field node (optional, for the LoRa comparison)"],
        "safety": ["Stay inside the school building or the area your teacher allows; walk, don't run with the laptop."],
        "intro": ["RSSI (received signal strength) is in dBm: about -30 is right next to the router, -67 is fine for data, -80 is weak and -90 is about to drop. "
                  "Walls, metal and distance weaken Wi-Fi quickly; Wi-Fi in a school reaches tens of metres.",
                  "LoRa sends small messages slowly but very far: often 1 to several kilometres in open fields with a good antenna. That is why the Field add-on's soil nodes "
                  "talk LoRa to a gateway, and the gateway uses Wi-Fi to reach the website."],
        "parts": [
            ("Wi-Fi", "Trainer, Build Deck, UNO", "Fast, short range (tens of metres)", "To the school router"),
            ("LoRa radio", "Field nodes, pump node, gateway", "Slow, small messages, long range (kilometres)", "Node to gateway; needs its antenna fitted before power"),
        ],
        "steps": [
            _wifi_upload("5.5", "seconds,rssi_dBm and a new line every second, such as 12,-48."),
            {"title": "Walk test", "why": "Measuring beats guessing.",
             "do": ["Start next to the router (or the classroom's access point). Every 5 m, stop for 5 seconds and write the distance and RSSI.",
                    "Note walls and doors you pass. Stop when it goes below -85 or the board LED stays on."],
             "see": "RSSI falls with distance and drops faster through walls.", "fix": [], "check": "At least 8 distance points."},
            {"title": "Graph", "why": "A graph shows where the signal becomes unusable.",
             "do": ["Plot RSSI (up) against distance (along). Draw a line at -75 dBm (a safe limit for sensors)."], "see": "The distance where the line crosses -75.", "fix": [],
             "check": "Graph with the -75 line."},
            {"title": "Wi-Fi or LoRa?", "why": "Choosing the network is a real design decision.",
             "do": ["Using your graph, decide: could a Wi-Fi sensor reach the school garden or farm plot? Write why.",
                    "If your school has the Field add-on, read a field node's signal on School > Devices and compare."],
             "see": "A decision with your measured distance.", "fix": [], "check": "Decision written."},
        ],
        "table": ["Distance (m)", "RSSI (dBm)", "Walls or doors in the way"],
        "rows": ["0", "5", "10", "15", "20", "25", "30", "35"],
        "questions": ["At what distance did your signal pass -75 dBm?", "Why does LoRa reach farther than Wi-Fi but send less data?",
                      "Where would you put the gateway on a farm, and why?"],
        "challenge": "Repeat the walk test with the board held high and held low. Does height change the signal?",
        "exit": "Give one reason to use Wi-Fi and one reason to use LoRa on a farm.",
        "words": {"dBm": "A unit of signal power; -50 is stronger than -80.", "LoRa": "Long-range, low-power radio for small messages.", "Range": "How far a signal reaches."},
        "ffa": ["CDE practice: ATMS emerging technology (communications).", "Research SAE: map Wi-Fi coverage of the school farm.", "Career Ready Practices: CRP.07, CRP.11."],
    },
    "5.6": {
        "hook": "In 2021 a ransomware attack shut down a major meat company for days. Farms are connected now too. How do you keep an IoT farm safe?",
        "goal": "Explain how the kit protects devices and data, practise managing keys safely, and write an IoT security checklist for a farm.",
        "need": ["The website (API & keys)", "Your UNO program from 5.3 or 5.4", "The checklist sheet"],
        "safety": [],
        "intro": ["IoT security rests on a few habits: every device and team has its own key; keys are kept secret (secrets.h, never in chat or shared code); "
                  "keys can be revoked and replaced; data travels encrypted (HTTPS); devices only get the permissions they need (student code can ASK for water, not switch the pump); "
                  "and safety rules run on the device itself, so a hacked dashboard cannot run a pump dry.",
                  "Privacy matters too: AgriSense student accounts use picture sign-in with no email or birthday, and schools sign a data privacy agreement."],
        "parts": [
            ("Device key", "Trainer, Build Deck", "Proves the device is yours", "Made in Inventory; shown once"),
            ("Team key", "API & keys", "Lets your team's code use the API", "Expires; revoke and make a new one if leaked"),
            ("HTTPS", "Every call", "Encrypts data in transit", "WiFiSSLClient on the UNO"),
            ("Least privilege", "Student port, API", "Code can only do what it needs", "askForWater, teacher's unlock"),
            ("On-device safety", "Trainer firmware", "Pump limits work even offline", "30 s, rest, tank, pressure"),
        ],
        "steps": [
            {"title": "Spot the risks", "why": "You cannot protect what you have not listed.",
             "do": ["List five ways the kit could be misused (for example a leaked key, a weak Wi-Fi password, someone changing a set point)."],
             "see": "Five risks.", "fix": [], "check": "Risks listed."},
            {"title": "Revoke and replace a key", "why": "Fast key replacement is the first response to a leak.",
             "do": ["With your teacher, revoke the team key on API & keys. Run your 5.3 program: note the HTTP code.",
                    "Make a new key, put it in secrets.h, upload, and check HTTP 200 again."],
             "see": "HTTP 401 after revoking, 200 after the new key.", "fix": [], "check": "Both codes written."},
            {"title": "Match risks to protections", "why": "Each protection answers a risk.",
             "do": ["For each risk, write which protection in the Parts and connections table reduces it."], "see": "Every risk matched.", "fix": [], "check": "Matching done."},
            {"title": "Write the farm checklist", "why": "Checklists turn good habits into routine.",
             "do": ["Write a 6-point IoT security checklist a farmer could follow every season."], "see": "Six clear actions.", "fix": [], "check": "Checklist handed in."},
        ],
        "table": ["Risk", "Protection", "Who is responsible"],
        "rows": ["Leaked key", "Weak Wi-Fi password", "Set point changed by a stranger", "Device stolen", "Dashboard hacked"],
        "questions": ["Why can't a hacked dashboard run the Trainer's pump dry?", "What should you do in the first five minutes after a key leaks?",
                      "Why does AgriSense avoid collecting student emails and birthdays?"],
        "challenge": "Find a real news story about a cyber attack on agriculture or food. What would have reduced the damage?",
        "exit": "Name three habits that keep an IoT farm secure.",
        "words": {"Revoke": "Cancel a key so it stops working.", "Encryption": "Scrambling data so only the right receiver can read it.",
                  "Least privilege": "Giving each user or device only the access it needs."},
        "ffa": ["LDE practice: Agricultural Issues Forum (cybersecurity and data in agriculture).", "Career Ready Practices: CRP.09 (integrity), CRP.01 (responsible citizen)."],
    },
}

GUIDES = {
    "5.1": {"big_idea": "The kit is a complete IoT system: things, networks, cloud and apps, each with a job.",
            "before": ["Make sure the Trainer and Build Deck show Online on School > Devices.", "Print the four-layer sheet."],
            "plan": [(10, "Find the things."), (10, "Name the networks."), (10, "Explore the cloud."), (15, "Draw the four layers.")],
            "expect": ["Trainer and deck RSSI usually -45 to -70 dBm in a classroom."],
            "answers": ["Cloud and apps stop updating; the Trainer still reads sensors and its safety rules still work, but remote commands and logging pause.",
                        "LoRa reaches kilometres with little power; Wi-Fi reaches tens of metres.",
                        "Benefit: data anywhere, history, alerts. Risk: privacy, outages, hacking."],
            "trouble": [("Devices show Offline", "Check power and Wi-Fi; see the Build Deck guide.")],
            "assess": ["Every part in the right layer.", "Network chains correct."], "support": "Give the four bands pre-drawn with icons.",
            "stretch": "Offline behaviour challenge.", "backup": "No devices online: use the class sample data and the parts table."},
    "5.2": {"big_idea": "APIs let programs read and write cloud data with a key; JSON is the language they speak.",
            "before": ["Decide who may make the team key (you, or one trusted student).", "Plan where students store the key (for example the teacher's shared secure doc, not chat)."],
            "plan": [(10, "Custom feed."), (10, "Team key."), (10, "Read the JSON format."), (15, "Browser API call.")],
            "expect": ["Browser shows JSON with ok, feed, value, created_at."],
            "answers": ["It proves the caller belongs to the team, so the website gives access only to that team's data.",
                        "It is written by the Trainer; letting code overwrite real sensor data would make the data untrustworthy.",
                        "Links are saved in history, shared, and logged by servers; the key could be seen by others."],
            "trouble": [("401", "Key missing, wrong or expired; make a new one."), ("404", "Feed name wrong; copy from the Feeds list.")],
            "assess": ["Custom feed with values.", "Correct JSON read."], "support": "Write the URL pattern on the board.", "stretch": "Count feeds.",
            "backup": "No key allowed: show the API page examples on the projector."},
    "5.3": {"big_idea": "A student device can become a cloud IoT sensor: sense, compute, send securely with a key.",
            "before": ["Install ArduinoHttpClient on every computer.", "Give each team its key and the 2.4 GHz Wi-Fi details privately.", "Check the website is awake."],
            "plan": [(10, "Make the vpd feed."), (20, "secrets.h and upload."), (10, "Chart it."), (5, "Alert rule.")],
            "expect": ["HTTP 200 once a minute; occasional -1 if the server was asleep."],
            "answers": ["So the main code can be shared without the password and key.", "200: accepted; 401: the key was not accepted.",
                        "VPD sums up temperature and humidity in one number that predicts plant stress and disease risk."],
            "trouble": [("Joining Wi-Fi forever", "Wrong password or 5 GHz-only network."), ("HTTP 401", "New key needed.")],
            "assess": ["Values arriving and charted.", "Secrets kept out of shared code."], "support": "Give a filled secrets.h template (without the real values).",
            "stretch": "Dew point feed.", "backup": "No Wi-Fi access for devices: demonstrate with your own device and share the chart."},
    "5.4": {"big_idea": "Cloud-to-device control lets people change settings remotely; good devices keep working when the cloud fails.",
            "before": ["Students have 5.3 working (Wi-Fi, key, library)."],
            "plan": [(5, "Make the set-point feed."), (15, "Upload."), (15, "Change it from the cloud."), (10, "Fail-safe test.")],
            "expect": ["Change shows within 30 s."],
            "answers": ["It saves battery, data and server load; set points change rarely.", "It keeps the last good set point when the cloud fails, as shown after revoking the key.",
                        "Only trained people with their own accounts, because a wrong set point can damage crops."],
            "trouble": [("Value never read", "Feed short name must be refill-point; check spelling.")],
            "assess": ["Remote change demonstrated.", "Fail-safe explained."], "support": "Pair with a team that finished 7.3.", "stretch": "Beep on/off feed.",
            "backup": "Demonstrate from the teacher's device."},
    "5.5": {"big_idea": "Network choice depends on range and data: Wi-Fi for short and fast, LoRa for long and small.",
            "before": ["Plan a safe walking route.", "Charge laptops."],
            "plan": [(10, "Upload."), (20, "Walk test."), (10, "Graph."), (5, "Wi-Fi or LoRa decision.")],
            "expect": ["Signal passes -75 dBm somewhere around 15 to 40 m indoors, depending on walls."],
            "answers": ["Answers vary; from their graph.", "LoRa uses slow, narrow-band signals that travel far with little power, so it can only send small messages.",
                        "High, central, with a clear view of the fields, and where it can reach Wi-Fi or the internet."],
            "trouble": [("Signal drops at once", "The board joined a far access point; start next to the one it uses.")],
            "assess": ["8+ points graphed.", "Decision uses the measured distance."], "support": "Assign roles: walker, reader, recorder.", "stretch": "Height test.",
            "backup": "Use the Trainer's RSSI on the Devices page at different router distances."},
    "5.6": {"big_idea": "IoT security is a set of habits and design choices: secret keys, revocation, encryption, least privilege and on-device safety.",
            "before": ["Be ready to revoke and remake a team key during class."],
            "plan": [(10, "Spot the risks."), (10, "Revoke and replace."), (10, "Match risks to protections."), (15, "Write the checklist.")],
            "expect": ["HTTP 401 after revoke, 200 after a new key."],
            "answers": ["The Trainer's firmware enforces the pump limits itself (30 s, rest, tank, pressure), whatever the website sends.",
                        "Revoke the key, make a new one, update every device, and check logs for misuse.",
                        "Less data collected means less to lose or misuse; it protects students' privacy."],
            "trouble": [("Students paste keys in chat", "Revoke at once and use it as the teaching moment.")],
            "assess": ["Risks matched to protections.", "Checklist with six actions."], "support": "Provide a risk card set.", "stretch": "News story analysis.",
            "backup": "Skip the revoke step if no devices are online; discuss it instead."},
}
