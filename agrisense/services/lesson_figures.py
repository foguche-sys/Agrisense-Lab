"""Pictures for every lesson: kit renders, wiring figures, labelled diagrams and screenshots of the real website pages.
Each entry: (file under static/img/, caption). Shown on the lab page under "Pictures and diagrams"; click to open full size.
Renders come from the kit's 3D design files; screenshots are from the AgriSense website itself.
"""

K = "kits/"
L = "lessons/"
F = {
    # whole kit
    "trainer": (K + "starter_trainer.jpg", "The Trainer Board: Controller, Coding, Field I/O and Outputs panels on one board (3D render)"),
    "case": (K + "case.jpg", "The Starter kit in its carry case (3D render)"),
    "bench": (K + "bench.jpg", "The whole bench layout, with every part labelled (3D render)"),
    "student_port": (K + "student_port.jpg", "The student Arduino UNO R4 WiFi in its case, plugged into STUDENT QWIIC (3D render)"),
    "field_kit": (K + "field_kit.jpg", "Field add-on: outdoor soil nodes, gateway and pump node (3D render)"),
    "product_look": (L + "product_look.jpg", "Panel faces: Controller, Outputs B, Outputs A, water station and the outdoor boxes"),
    "labels_trainer": (L + "labels_trainer.jpg", "Labels on the Controller and Field I/O, Outputs B and Outputs A panels"),
    "labels_power_coding": (L + "labels_power_coding.jpg", "Labels on the Power, Knobs and Coding panels: every post number"),
    "labels_deck": (L + "labels_deck.jpg", "Build Deck labels: module rail bays, test-jack strip, power cover and radio cover"),
    "render_indoor": (L + "render_indoor.jpg", "Indoor parts in brand colour: panels, Build Deck and water station tray (3D render)"),
    "render_outdoor": (L + "render_outdoor.jpg", "Outdoor boxes: field nodes, gateway and pump node (3D render)"),
    # sensors and sockets
    "plug_probe": (L + "plug_probe.jpg", "Soil probe plug: 4 wires into the GX16 PROBE socket (brown 12 V, black GND, yellow and blue data)"),
    "plug_pressure": (L + "plug_pressure.jpg", "Pressure sensor plug: GX12 3-pin into the PRESSURE socket"),
    "plug_float": (L + "plug_float.jpg", "Float switch plug: GX12 2-pin into the LEVEL socket"),
    "plug_pump": (L + "plug_pump.jpg", "Pump leads: two banana plugs into Outputs B load jacks L1"),
    "pressure_tee": (L + "pressure_tee.jpg", "How the pressure sensor and brass tee go together in the water line"),
    "socket_3d": (L + "socket_3d.jpg", "A student plugs a sensor into Sensor Socket 1, then links it with banana leads (3D render)"),
    "sockets_wiring": (L + "sockets_wiring.jpg", "What is wired to the sensor sockets, and what students link themselves"),
    "coding_under": (L + "coding_under.jpg", "Under the Coding panel: each socket pin is soldered to its own post (3D render)"),
    "coding_pins": (L + "coding_pins.jpg", "Coding panel posts, their fuses and 1k resistors, and the controller pins they reach"),
    # outputs
    "outputs_a": (L + "outputs_a.jpg", "Outputs A: LED bar, buzzer, motor driver, fan and servo, the simple way"),
    "outputs_b": (L + "outputs_b.jpg", "Outputs B: relay 1 (pump), relay 2 (fan) and load jacks L1 to L4"),
    "gx12_link": (L + "gx12_link.jpg", "The GX12 5-pin cable that carries fan and motor power from Outputs B to Outputs A"),
    "tb6612": (L + "tb6612.jpg", "The TB6612 motor driver: speed and direction for the motor on L3"),
    # water station, deck, field
    "waterstation": (L + "waterstation.jpg", "Water station: tank, float, pump, pressure tee and soil cup (3D mockup)"),
    "waterstation_parts": (L + "waterstation_parts.jpg", "Water station tray with every part in place (3D mockup)"),
    "valve_classroom": (L + "valve_classroom.jpg", "Classroom setup: pump → tee → sensor → valve → emitter"),
    "valve_field": (L + "valve_field.jpg", "Field setup: the valve in the water line on a post"),
    "deck_rail": (L + "deck_rail.jpg", "Build Deck module rail: where every pod bay wire goes"),
    "deck_rs485": (L + "deck_rs485.jpg", "Build Deck RS485 wiring: MAX3485 module to the XIAO and the GX16 probe socket"),
    "deck_xiao": (L + "deck_xiao.jpg", "Build Deck XIAO: every pad and what it connects to"),
    "antennas": (L + "antennas.jpg", "Which antenna goes where: Wi-Fi on the XIAO, LoRa on the radio"),
    "antenna_boxes": (L + "antenna_boxes.jpg", "Which box uses Wi-Fi and which uses LoRa"),
    "xiao_boot": (L + "xiao_boot.jpg", "XIAO boot mode: hold B, click R, let go of B"),
    # diagrams
    "data_path": (L + "data_path.png", "How a reading travels up to the website and a command comes back down"),
    "iot_layers": (L + "iot_layers.png", "The four layers of IoT in the AgriSense kit"),
    "loop": (L + "sense_decide_act.png", "The closed control loop: sense, decide, act, check"),
    "meter": (L + "meter.png", "Multimeter: which socket, which dial setting"),
    "texture": (L + "soil_texture.png", "Why soils hold different amounts of water: grain size and gaps"),
    "drying": (L + "drying_curves.png", "Drying curves: sandy soil dries much faster than clay"),
    "bands": (L + "soil_water_bands.png", "Wilting point, refill point and field capacity: when to water"),
    "vpd": (L + "vpd_chart.png", "VPD chart: which air temperature and humidity are good for plants"),
    "zones": (L + "zones_map.png", "A grid sample map coloured by moisture, split into management zones"),
    "pressure": (L + "pressure_chart.png", "Pressure tells the health of the line: normal, blocked, leak, dry pump"),
    "setup_loop": (L + "setup_loop.png", "Every Arduino program: setup() once, loop() forever; the five upload steps"),
    "three": (L + "three_computers.png", "Three computers, three programs: only the UNO is yours to program"),
    "ec": (L + "ec_trays.png", "EC of the five trays compared with what crops can tolerate"),
    "roi": (L + "roi_chart.png", "Payback: when savings catch up with the cost"),
    "calibration": (L + "calibration.png", "Two-point calibration: dry and saturated soil set the correction line"),
    "dead_band": (L + "dead_band.png", "A dead band stops the fan switching on and off too often"),
    "rssi": (L + "rssi.png", "Wi-Fi signal strength falls with distance and walls"),
    "states": (L + "state_machine.png", "The safe watering program's two states"),
    "api": (L + "api_flow.png", "Talking to the cloud API: POST to send, GET to read, with the team key"),
    "careers": (L + "careers.png", "Six precision agriculture careers and what they do"),
    # how it works inside (labelled science diagrams)
    "how_relay": (L + "how_relay.png", "How a relay works: a tiny signal makes the coil a magnet, the arm clicks over and 12 V reaches the load"),
    "how_hbridge": (L + "how_hbridge.png", "How the motor driver (H-bridge) reverses a motor: closing opposite switches flips + and −"),
    "how_pwm": (L + "how_pwm.png", "How PWM sets brightness and speed: 12 V switched on and off fast; the % of time ON sets the average"),
    "how_servo": (L + "how_servo.png", "How a servo knows its angle: a 1 to 2 ms pulse every 20 ms sets 0 to 180 degrees"),
    "how_polyfuse": (L + "how_polyfuse.png", "How a polyfuse protects a post: it heats and cuts the current on overload, then resets when cool"),
    "how_i2c": (L + "how_i2c.png", "How the I2C bus works: two shared wires and an address for every chip"),
    "how_rs485": (L + "how_rs485.png", "How RS485 beats noise: each bit is the difference between wires A and B"),
    "how_adc": (L + "how_adc.png", "How the ADS1115 turns a smooth voltage into numbers, and volts into kPa"),
    "how_pressure": (L + "how_pressure.png", "How the pressure sensor works: water bends a diaphragm and the sensor turns the bend into volts"),
    "how_float": (L + "how_float.png", "How the float switch works: a magnet in the float closes a reed switch when the tank is full"),
    "how_soilprobe": (L + "how_soilprobe.png", "How the soil probe senses water: water holds an electric field 20 times better than soil"),
    # real chips and parts, labelled (near-real board artwork)
    "part_xiao": (L + "part_xiao.png", "XIAO ESP32S3, the Trainer's controller, with its parts labelled"),
    "part_aht20": (L + "part_aht20.png", "AHT20 AIR pod: temperature and humidity sensor, labelled"),
    "part_bh1750": (L + "part_bh1750.png", "BH1750 LIGHT pod: light sensor, labelled"),
    "part_ads1115": (L + "part_ads1115.png", "ADS1115 analog-to-digital converter, labelled"),
    "part_mcp23017": (L + "part_mcp23017.png", "MCP23017 on/off pin expander, labelled"),
    "part_pca9685": (L + "part_pca9685.png", "PCA9685 PWM driver (servo, motor speed, grow light), labelled"),
    "part_relay": (L + "part_relay.png", "Relay board with COM, NO and NC terminals, labelled"),
    "part_tb6612": (L + "part_tb6612.png", "TB6612 motor driver, labelled"),
    "part_servo": (L + "part_servo.png", "Micro servo (vent opener), labelled"),
    "part_motor": (L + "part_motor.png", "DC motor, labelled"),
    "part_knob": (L + "part_knob.png", "Knob (potentiometer): how a set point becomes a voltage"),
    "part_buzzer": (L + "part_buzzer.png", "Buzzer (alarm), labelled"),
    "part_hcsr04": (L + "part_hcsr04.png", "HC-SR04 ultrasonic sensor (add-on), labelled"),
    "how_ultrasonic": (L + "how_ultrasonic.png", "How an echo measures tank level: d = time × speed ÷ 2, level = D − d"),
    # more science diagrams
    "how_ohm": (L + "how_ohm.png", "Ohm's law triangle: V = I × R, with kit examples"),
    "how_linefit": (L + "how_linefit.png", "Linear regression: fit a line and solve for the refill point"),
    "how_confusion": (L + "how_confusion.png", "Confusion matrix and accuracy for a leaf model"),
    "how_dli": (L + "how_dli.png", "Daily light integral: PPFD × hours"),
    "how_et": (L + "how_et.png", "Evapotranspiration: evaporation plus transpiration"),
    "how_osmosis": (L + "how_osmosis.png", "Osmosis: why salty soil makes plants thirsty"),
    # real website screens, step by step
    "web_dash_new": (L + "web_dash_new.jpg", "Field Studio → Dashboards: type a name, untick the starter box, click Create (screenshot)"),
    "web_dash_empty": (L + "web_dash_empty.jpg", "Your new dashboard opens empty, with Add a widget below (screenshot)"),
    "web_dash_add": (L + "web_dash_add.jpg", "Add a widget: choose Widget, Feed and Title, then click Add widget (screenshot)"),
    "web_dash_three": (L + "web_dash_three.jpg", "Finished: fan toggle, moisture gauge and pressure chart (screenshot)"),
    "web_rules_page": (L + "web_rules_page.jpg", "Field Studio → Rules: our rules, quick farm rules and New rule (screenshot)"),
    "web_rule_form": (L + "web_rule_form.jpg", "Writing a rule: Name, When feed, is, value, Then, Output, For, Wait, Only from/to (screenshot)"),
    "web_feeds_page": (L + "web_feeds_page.jpg", "Field Studio → Feeds: every sensor and output feed (screenshot)"),
    "web_devices_page": (L + "web_devices_page.jpg", "Field Studio → Devices: Trainer components and where each plugs in (screenshot)"),
    "web_code_page": (L + "web_code_page.jpg", "Field Studio → API & keys: team key and ready-to-copy code (screenshot)"),
    "web_data_page": (L + "web_data_page.jpg", "Data: pick feeds and a time range, then download CSV (screenshot)"),
    "web_ai_home": (L + "web_ai_home.jpg", "AI Lab home: the five AI activities (screenshot)"),
    "web_teach_home": (L + "web_teach_home.jpg", "Teacher Live bench: trays, pump requests, controls and rules to approve (screenshot)"),
    "web_unlock": (L + "web_unlock.jpg", "Teacher unlocks the controls for a set time (screenshot)"),
    "web_approve_rule": (L + "web_approve_rule.jpg", "Teacher approves a rule that turns the pump on (screenshot)"),
    # website screenshots
    "web_dashboard": (L + "web_dashboard.jpg", "A team dashboard on the AgriSense website (screenshot)"),
    "web_rules": (L + "web_rules.jpg", "The Rules page: your rules on the left, ready-made rules on the right (screenshot)"),
    "web_feeds": (L + "web_feeds.jpg", "The Feeds page: every sensor and output, and New feed (screenshot)"),
    "web_devices": (L + "web_devices_studio.jpg", "Field Studio Devices: which components your Trainer has (screenshot)"),
    "web_teach": (L + "web_teach.jpg", "The teacher's Live bench: every tray, pump requests and controls (screenshot)"),
    "web_data": (L + "web_data.jpg", "Data explorer: pick feeds and a time range, then download (screenshot)"),
    "web_predict": (L + "web_ai_predict.jpg", "AI Lab 2.1: the drying line and its prediction (screenshot)"),
    "web_leaf": (L + "web_ai_leaf.jpg", "AI Lab 2.2: record your leaf model's test results (screenshot)"),
    "web_sensor": (L + "web_ai_sensor.jpg", "AI Lab 2.3: flagged readings and the learned normal band (screenshot)"),
    "web_zones": (L + "web_ai_zones.jpg", "AI Lab 2.4: k-means zones from your trays (screenshot)"),
}

BY_LESSON = {
    "0.1": ["case", "trainer", "bench", "labels_trainer", "labels_power_coding", "waterstation", "student_port", "labels_deck"],
    "0.2": ["meter", "labels_power_coding", "coding_pins"],
    "0.3": ["data_path", "trainer", "labels_trainer"],
    "0.4": ["plug_probe", "plug_pressure", "plug_float", "pressure_tee", "labels_power_coding"],
    "0.5": ["outputs_b", "outputs_a", "gx12_link", "tb6612", "meter"],
    "0.6": ["waterstation_parts", "valve_classroom", "deck_rail", "student_port", "labels_deck"],
    "0.7": ["socket_3d", "sockets_wiring", "coding_under", "coding_pins", "web_devices"],
    "0.8": ["meter", "plug_pump", "coding_pins"],
    "0.9": ["three", "setup_loop", "student_port"],
    "1.1": ["bench", "texture"], "1.2": ["plug_probe", "bands", "ec"], "1.3": ["waterstation", "plug_pump", "plug_pressure", "plug_float", "pressure"],
    "1.4": ["bands", "waterstation", "web_teach"], "1.5": ["ec", "bench"], "1.6": ["labels_deck", "deck_rail", "deck_rs485", "deck_xiao", "data_path", "xiao_boot"],
    "1.7": ["drying", "texture", "web_data"], "1.8": ["web_dashboard", "web_feeds"], "1.9": ["web_rules", "loop", "bands"],
    "1.10": ["student_port", "setup_loop", "three"], "1.11": ["web_data", "drying"],
    "2.1": ["web_predict", "drying"], "2.2": ["web_leaf"], "2.3": ["web_sensor"], "2.4": ["web_zones", "zones"], "2.5": ["web_predict"],
    "3.1": ["vpd", "trainer"], "3.2": ["trainer", "outputs_b"], "3.3": ["dead_band", "web_rules", "outputs_a"], "3.4": ["outputs_a", "web_dashboard"],
    "3.5": ["tb6612", "outputs_a"], "3.6": ["pressure", "pressure_tee", "waterstation_parts"], "3.7": ["loop", "web_rules", "dead_band"],
    "4.1": ["web_data", "vpd"], "4.2": ["web_teach", "bands"], "4.3": ["zones", "web_zones"], "4.4": ["zones", "roi"],
    "5.1": ["careers", "field_kit"], "5.2": ["zones", "roi"], "5.3": ["ec", "bands"], "5.4": ["calibration", "plug_probe"], "5.5": ["roi"],
    "5.6": ["ec"], "5.7": ["zones"], "5.8": ["zones", "field_kit"],
    "6.1": ["setup_loop", "student_port"], "6.2": ["student_port", "data_path"], "6.3": ["bands", "outputs_a"], "6.4": ["drying"], "6.5": ["vpd"],
    "6.6": ["web_data"], "6.7": ["states", "waterstation"], "6.8": ["student_port", "outputs_a"], "6.9": ["student_port", "waterstation"],
    "7.1": ["iot_layers", "field_kit", "render_outdoor", "antenna_boxes"], "7.2": ["api", "web_feeds"], "7.3": ["api", "vpd", "web_dashboard"],
    "7.4": ["api", "loop"], "7.5": ["rssi", "antennas", "field_kit"], "7.6": ["iot_layers", "api"],
}


def figures(code):
    return [F[k] for k in BY_LESSON.get(code, []) if k in F]


# Science of the hidden parts: placed right after each lesson's first two pictures.
for _c, _ks in {'0.2': ['how_polyfuse'], '0.3': ['how_i2c', 'how_rs485', 'how_adc'], '0.4': ['how_soilprobe', 'how_rs485', 'how_adc', 'how_pressure', 'how_float', 'how_i2c'], '0.5': ['how_relay', 'how_hbridge', 'how_pwm', 'how_servo'], '0.6': ['how_float', 'how_pressure'], '1.2': ['how_soilprobe'], '1.3': ['how_relay', 'how_pressure', 'how_float'], '1.6': ['how_rs485', 'how_soilprobe'], '3.2': ['how_pwm'], '3.3': ['how_relay', 'how_servo'], '3.4': ['how_adc'], '3.5': ['how_hbridge', 'how_pwm'], '3.6': ['how_pressure'], '6.1': [], '7.1': ['how_i2c']}.items():
    _cur = BY_LESSON.setdefault(_c, [])
    BY_LESSON[_c] = _cur[:2] + [k for k in _ks if k not in _cur] + _cur[2:]
