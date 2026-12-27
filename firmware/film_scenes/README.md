# Filming scenes (product video)

`FilmScenes/FilmScenes.ino` runs every hardware scene of the video from one sketch on the student UNO R4 WiFi.
Open the Serial Monitor (115200), type a number, press Enter.

| Key | Scene | Video shots |
|---|---|---|
| 1 | LED grid shows soil moisture as rising bars (also runs between scenes) | V28 |
| 2 | LED bar sweep + beep (no Wi-Fi) | V7 |
| 3 | Fan ON 10 s | V7, V17 |
| 4 | Grow light 0 → 100 % | V7, V20 |
| 5 | Vent 0 → 90° | V7 |
| 6 | Ask the Trainer for 5 s of water | V4, V7 |
| 7 | Outputs montage: bar, fan, grow light, vent, pump, hold 8 s, all off | V7, V13 |
| 8 | Send moisture to the `film-test` feed | V18 |
| 0 | Everything off | |
| a | Montage every 60 s without the pump (any key stops) | V13 |

Before filming
1. Website: Teach > Unlock controls (otherwise outputs answer "locked").
2. `secrets.h` tab: Wi-Fi name, password, team key (Field Studio > team > Team key). Never in the .ino, never shared.
3. Library Manager: install ArduinoHttpClient.
4. Field Studio > Feeds > New feed `film-test` (for key 8).
5. Pump shots: tank full, tray soil below 40 % (wetter soil is refused), 60 s between runs.

Scenes that need no code: dashboard fan toggle (V17), rules (V19, V20), approve (V4, V27), AI Lab (V21–V24),
pump node countdown and BLOCKED (V5, V16: fit the 30 psi pressure sensor first, `SENSOR_FULL_KPA = 206.8`).
Wi-Fi range walk (V25): the `Lesson7_5` example.
