"""Built-in lessons and plans, loaded once when the database is created (flask --app agrisense init-db)."""
from ..db import jdump, new_id

# The course, in teaching order (re-ordered 27 Dec 2026): know the kit, wire and measure, soil, greenhouse, code, connect, AI, maps, business.
# Every lesson sits in one unit and runs on the Starter kit; the Field add-on only adds logging in every tray and outdoors (KIT_NOTE).
LESSONS = [
    # Unit 0: Know your kit
    ("0.1", "Meet your lab kit", "activity", "Find, name and explain every part of the Starter kit, sort them by job (sense, think, act, communicate, show) and follow every cable.",
     "45 min", "kit", "", ["Unpack and check", "Tour the Trainer Board", "Sort by job", "Follow the cables"]),
    ("0.2", "Power up safely and use a multimeter", "activity", "Power the Trainer in the right order, read its screen and measure 3.3 V, 5 V and 12 V; beep-test a lead.",
     "45 min", "trainer", "", ["Power up in order", "Set up the meter", "Measure the power posts", "Beep test a lead"]),
    ("0.3", "The controller and the data path", "lab", "Follow a reading from a knob to the website and a command back to the fan; time both and explain the delay.",
     "45 min", "trainer", "", ["Draw the data path", "Time a reading", "Time a command", "Explain the difference"]),
    ("0.4", "Water station, Build Deck and student Arduino", "lab", "Follow the water, test the pump's safety stops, send a Build Deck reading to tray E and ask for water from the UNO R4.",
     "45 min", "kit", "", ["Follow the water", "Test the safety stops", "Follow a Build Deck reading", "Ask from the student Arduino"]),
    # Unit 1: Electrical control and sensing
    ("1.1", "Sensors and how they connect", "lab", "Connect the soil probe, pressure sensor, float switch and the AIR and LIGHT pods, and prove each one works by changing what it measures.",
     "45 min", "trainer", "", ["Connect the probe", "Change the probe reading", "Float and pressure", "AIR and LIGHT pods"]),
    ("1.2", "Outputs and how they connect", "lab", "Switch the LED bar, buzzer, servo, fan, motor and grow light from the dashboard and measure the 12 V that reaches each one.",
     "45 min", "trainer", "", ["LED bar, buzzer, servo", "Fan through relay 2", "Motor speed and direction", "Grow light dimming"]),
    ("1.3", "Multimeter skills: volts, ohms and continuity", "lab", "Measure DC volts, resistance and continuity the right way, use Ohm's law to estimate a pump's current, and find a planted fault.",
     "45 min", "trainer", "", ["Know your meter", "DC volts", "Resistance", "Ohm's law", "Find the fault"]),
    ("1.4", "The Coding panel and sensor sockets", "lab", "Link posts to read a voltage and a switch, plug a sensor into Sensor Socket 1, wire it to the I2C bus, then break the link and fix it.",
     "45 min", "trainer", "", ["Add the post feeds", "Read a voltage on A1", "Read a switch on D1", "Sensor in Socket 1", "Break it and fix it"]),
    ("1.5", "Build the Trainer pump loop", "activity", "Wire the pump, pressure sensor and tank switch on the Trainer board and check NO FLOW protection.",
     "50 min", "trainer", "ETS1-2,SEP-2", ["Wire FIELD I/O", "Test pressure", "Trigger NO FLOW safely"]),
    ("1.6", "My first dashboard", "activity", "In the Field Studio, add feeds and blocks to control the fan and pump and chart the pressure.",
     "40 min", "trainer", "SEP-8,ETS1-4", ["Create a dashboard", "Add toggles and a chart", "Test with your Trainer"]),
    ("1.7", "Is the irrigation healthy?", "lab", "Use pump pressure to tell a healthy line from a blocked or leaking one, and make a troubleshooting chart.",
     "45 min", "trainer", "ETS1-3,SEP-3,SEP-4", ["Normal pressure", "Blocked line", "Leak", "Troubleshooting chart"]),
    ("1.8", "Build your own sensor node", "lab", "Build a soil sensor node on the build deck, check its power with a meter, add sensor pods "
     "and get its readings on the website.",
     "2 × 45 min", "deck", "ETS1-2,SEP-3", ["Meet the parts", "Check the power", "Connect the probe", "Add sensor pods", "Go live"]),
    ("1.9", "Calibrate a sensor", "lab", "Two-point calibration of the probe's moisture in dry and saturated soil, check EC against a standard, and correct a reading.",
     "45 min", "bench", "", ["Low point", "High point", "EC standard", "Correct a reading"]),
    # Unit 2: Soil and water
    ("2.1", "Meet the soil bench", "activity", "Tour the five trays, name each soil and predict which one holds the most water.",
     "30 min", "bench", "HS-LS2-1,SEP-1", ["Predict", "Observe the trays", "Record first readings"]),
    ("2.2", "Reading the probe", "activity", "What moisture, temperature, EC and pH mean; move the Trainer's probe from tray to tray and record every reading.",
     "40 min", "bench", "SEP-3,SEP-4", ["What each number means", "Take five readings", "Compare with a partner"]),
    ("2.3", "How much water is enough?", "lab", "Request pump runs of different lengths and measure the moisture change per second.",
     "45 min", "bench", "SEP-3,SEP-5,CCC-3", ["Choose run times", "Request water", "Calculate % per second"]),
    ("2.4", "Salt and fertilizer", "lab", "Compare EC in fertilized and salty trays with loam. Decide which plants could grow in each.",
     "45 min", "bench", "HS-LS2-6,SEP-6", ["Compare EC", "Look up crop tolerance", "Recommend"]),
    ("2.5", "Read a soil test, make a recommendation", "lab", "Read a lab soil report, compare it with the probe and write a fertilizer recommendation for a yield goal.",
     "45 min", "bench", "", ["Read the report", "Compare with the probe", "Write the recommendation", "Match a crop"]),
    ("2.6", "Fertigation and EC", "lab", "Mix nutrient solutions of known strength, measure their EC with the probe, graph it and scale a safe rate to a tank.",
     "45 min", "bench", "", ["Mix three strengths", "Measure EC", "Graph and target", "Scale up"]),
    ("2.7", "Which soil dries fastest?", "lab", "Log moisture for 48 h in sandy and clay soil with your two probes. Plot drying curves and explain the difference.",
     "2 × 45 min", "bench", "HS-ESS2-5,SEP-4,SEP-5", ["Plan", "Collect 48 h of data", "Graph", "Claim–evidence–reasoning"]),
    ("2.8", "Smart irrigation rule", "lab", "Write an Action that waters when moisture drops below your threshold, then test and tune it.",
     "2 × 45 min", "trainer", "ETS1-3,SEP-2,SEP-6", ["Choose a threshold", "Write the Action", "Test, check, adjust"]),
    ("2.9", "Field decision report", "lab", "Use a week of data to recommend a watering schedule for each soil. Present to the class.",
     "2 × 45 min", "data", "HS-ESS3-4,SEP-7,SEP-8", ["Download data", "Analyze", "Write recommendation", "Present"]),
    # Unit 3: Greenhouse climate and control
    ("3.1", "Reading the air", "lab", "Measure air temperature and humidity, work out the vapour pressure deficit (VPD) and judge whether the air is good for plants.",
     "45 min", "climate", "MS-LS1-5,SEP-3,SEP-5", ["Read the air", "Change the air", "Work out VPD", "Judge the air"]),
    ("3.2", "Light for growth", "lab", "Measure light, work out the daily light integral (DLI) and set the grow light and hours to reach a target.",
     "45 min", "climate", "MS-LS1-5,SEP-4,SEP-5", ["Measure the room", "Measure the grow light", "Work out daily light", "Plan the lighting"]),
    ("3.3", "Keep the greenhouse cool", "lab", "Control the fan with a dead band (two rules), compare it with one rule, and decide when to use the vent.",
     "45 min", "climate", "ETS1-3,SEP-2,SEP-6", ["Find set points", "One rule first", "Add the dead band", "Use the vent too"]),
    ("3.4", "Alarms and displays", "activity", "Build an operator panel: knobs as set points, the LED bar as a gauge, and buzzer alarms that mean something.",
     "45 min", "climate", "ETS1-2,SEP-6", ["Read the knobs", "Make a gauge", "Set the alarms", "Design the panel"]),
    ("3.5", "Motors on the farm", "activity", "Drive the motor at different speeds and directions and use it to model a shade cloth that closes on bright days.",
     "45 min", "climate", "ETS1-2,SEP-3", ["Speed and direction", "Time a shade cloth", "Plan the shade", "Link it to light", "Graph it and find the stall"]),
    ("3.6", "Automate the greenhouse", "lab", "Build a closed-loop automation (water, cool, light and two alarms), test every rule by changing its sensor, and compare it with a timer.",
     "2 × 45 min", "climate", "", ["Plan the loop", "Add the rules", "Test each rule", "Open loop versus closed loop"]),
    # Unit 4: Code the farm
    ("4.1", "Meet the coding tools", "activity", "Learn which code runs where, set up the Arduino editor and the AgriSenseStudent library with every course program, and run ReadSoil.",
     "45 min", "r4", "", ["Which code runs where", "Set up the editor", "Add the library", "Run your first example", "Read the cheat sheet"]),
    ("4.2", "Hello, farm: your first program", "lab", "Upload your first program to the UNO R4: blink its LED, print to the Serial Monitor and change the code.",
     "45 min", "r4", "", ["Upload the code", "Read the code", "Make it yours"]),
    ("4.3", "Read every sensor", "lab", "Use the AgriSenseStudent library to read every Trainer sensor from your own code and check it against the website.",
     "45 min", "r4", "", ["Upload the code", "Check against the website", "Test the checks"]),
    ("4.4", "Decide with if and else", "lab", "Classify the soil as dry, OK or wet, show moisture on the LED bar and beep when it is dry.",
     "45 min", "r4", "", ["Set your numbers", "Upload the code", "Test every branch"]),
    ("4.5", "Loops, arrays and averages", "lab", "Store the last 10 readings in an array and smooth noisy data with a moving average.",
     "45 min", "r4", "", ["Upload the code", "Make noise", "Change N"]),
    ("4.6", "Functions: VPD for the greenhouse", "lab", "Write functions that turn air temperature and humidity into VPD and judge the air for plants.",
     "45 min", "r4", "", ["Upload the code", "Check by hand", "Change the air"]),
    ("4.7", "Build a data logger", "lab", "Log every sensor as CSV, paste it into a spreadsheet and graph it.",
     "45 min", "r4", "", ["Upload the code", "Collect data", "Copy into a spreadsheet"]),
    ("4.8", "Code it yourself", "lab", "Program the student Arduino from a Chromebook to read the soil, show it on the LED grid "
     "and ask the Trainer for water. The Trainer answers OK or REFUSED.",
     "2 × 45 min", "r4", "ETS1-3,SEP-5", ["Connect", "Read the soil", "Show it on the LED grid", "Ask for water", "Test the safety"]),
    ("4.9", "Safe automatic watering", "lab", "Write a state machine that asks for water, waits for it to soak in and checks the result, handling every Trainer answer.",
     "2 × 45 min", "r4", "", ["Set your numbers", "Upload the code", "Locked, then unlocked", "Check the result"]),
    ("4.10", "Measure the tank with sound", "lab", "Wire an ultrasonic sensor to the UNO, measure distance by echo, correct it for air temperature and turn it into a tank water level.",
     "45 min", "r4", "", ["Wire the sensor", "Upload the code", "Check against a ruler", "Measure the tank", "Test the temperature effect"]),
    ("4.11", "Code a pod yourself", "lab", "Run an I2C scan to find every chip on the Qwiic bus, then read the AIR and LIGHT pods straight from your own code with their datasheet commands.",
     "45 min", "r4", "", ["Chain the pods", "Scan the bus", "Read the pods yourself", "Measure it, then compare: your pod against the Trainer", "Unplug it, and handle it"]),
    ("4.12", "Add a new sensor yourself", "lab", "Add a sensor that is not in the kit: read its pinout, wire it to the UNO, code it, calibrate it, check it against the 7-in-1 probe and catch a loose wire.",
     "2 × 45 min", "r4", "", ["Read the pinout", "Wire it", "Upload the code", "Calibrate it", "Measure it, then compare: your sensor against the 7-in-1 probe", "Break it, then make it safe"]),
    ("4.13", "Capstone: Farm Monitor", "lab", "Start from the Farm Monitor code, add two features for a real user, test them and present your design.",
     "2 × 45 min", "r4", "", ["Upload the code", "Choose your features", "Build and test", "Present"]),
    # Unit 5: The connected farm
    ("5.1", "What is IoT? Your kit in four layers", "activity", "Find every device, network, cloud service and app in the kit and trace how one reading becomes one action.",
     "45 min", "kit", "", ["Find the things", "Name the networks", "Explore the cloud", "Draw the four layers"]),
    ("5.2", "Feeds, keys and the cloud API", "lab", "Make a custom feed, make a team key and read your feeds as JSON through the API.",
     "45 min", "data", "", ["Make a custom feed", "Make the team key", "Read the JSON", "Call the API from a browser"]),
    ("5.3", "Send your own data to the cloud", "lab", "Turn the UNO R4 into an IoT sensor: work out VPD and post it to your own feed over Wi-Fi every minute, then chart it and add an alert.",
     "2 × 45 min", "r4", "", ["Make the vpd feed", "Upload the code", "Chart it", "Add an alert"]),
    ("5.4", "Control from the cloud", "lab", "Make the UNO read its set point from a cloud feed, change it from the website while it runs, and test the fail-safe.",
     "45 min", "r4", "", ["Make the set-point feed", "Upload the code", "Change it from the cloud", "Test the fail-safe"]),
    ("5.5", "How far does Wi-Fi reach? Wi-Fi vs LoRa", "lab", "Walk-test Wi-Fi signal strength with the UNO, graph it, and decide when a farm needs LoRa radio instead.",
     "45 min", "r4", "", ["Upload the code", "Walk test", "Graph", "Wi-Fi or LoRa?"]),
    ("5.6", "Keep the connected farm safe", "activity", "List IoT risks, revoke and replace a key, match risks to protections and write a farm security checklist.",
     "45 min", "data", "", ["Spot the risks", "Revoke and replace a key", "Match risks to protections", "Write the farm checklist"]),
    # Unit 6: AI Lab
    ("6.1", "When will my tray need water?", "lab", "Fit a line to your tray's drying curve, predict the hours until the refill point, "
     "then let the AI Lab check your prediction against what really happened.",
     "2 × 45 min", "ai", "AI4K12-3,SEP-4,SEP-5,CSTA 3A-DA-12", ["Guess first", "Fit the line in the AI Lab", "Save the prediction", "Check it later", "Explain the error"]),
    ("6.2", "Is this leaf healthy?", "lab", "Photograph healthy, yellowing and pest-damaged leaves, train an image model in Teachable Machine "
     "and test it on photos it has never seen.",
     "2 × 45 min", "ai", "AI4K12-1,AI4K12-3,SEP-3", ["Collect photos", "Train", "Test on new photos", "Record the results", "Find its blind spots"]),
    ("6.3", "Is the sensor lying?", "lab", "Find bad readings (probe out of the soil, frozen values, sudden drops). Compare rules an engineer "
     "writes in advance with a 'learned normal' band.",
     "45 min", "ai", "AI4K12-3,SEP-4,ETS1-3", ["Pick a sensor", "Read the flags", "Rules vs learned normal", "Decide what to trust"]),
    ("6.4", "Which beds behave alike?", "lab", "Group trays or field nodes into management zones with k-means clustering, the way precision "
     "farms split a field into zones.",
     "45 min", "ai", "AI4K12-2,SEP-4,HS-ESS3-4", ["Look at the four features", "Run the clustering", "Try 2 and 3 zones", "Recommend a plan per zone"]),
    ("6.5", "Should AI decide when to water?", "activity", "Debate who should have the final say: the model, the advisor or the farmer. "
     "Use your class's own prediction errors as evidence.",
     "45 min", "ai", "AI4K12-5,SEP-7", ["Look at the evidence", "Take a side", "Debate", "Write your position"]),
    # Unit 7: Weather, maps and variable rate
    ("7.1", "Water by the weather", "lab", "Find how temperature, humidity and light change how fast soil dries, then predict tomorrow's water need from a forecast.",
     "2 × 45 min", "data", "HS-ESS3-4,SEP-4,SEP-5", ["Download", "Daily numbers", "Find the link", "Predict tomorrow"]),
    ("7.2", "A virtual field trial", "lab", "Test three watering plans side by side in simulation mode, compare water used and crop stress, then check the winner on the real bench.",
     "2 × 45 min", "sim", "ETS1-3,SEP-2,SEP-5", ["Choose the plans", "Run the trial", "Compare", "Check on the real bench"]),
    ("7.3", "Map your field", "lab", "Map where your sensors are, colour the map by soil readings and draw management zones.",
     "45 min", "map", "SEP-4,SEP-8", ["Collect positions", "Add the readings", "Colour the map", "Draw the zones"]),
    ("7.4", "Variable-rate plan", "lab", "Write a watering plan with a different amount for each zone, and show the water and money it saves.",
     "2 × 45 min", "data", "HS-ESS3-4,SEP-5,SEP-7", ["Uniform plan", "Variable-rate plan", "Savings", "Pitch it"]),
    ("7.5", "Map legend makeover", "activity", "Redesign your zone map's legend and colours so a grower reads it in five seconds, then test it.",
     "45 min", "map", "", ["Critique", "Classes and colours", "Redraw", "Five-second test"]),
    ("7.6", "From zones to the field", "lab", "Write your zones as a GeoJSON file with a rate each, open it in QGIS and export a shapefile for a spreader.",
     "2 × 45 min", "map", "", ["List the corners", "Write the GeoJSON", "Open it in GIS", "Export for the spreader"]),
    # Unit 8: Business and careers
    ("8.1", "The customer call", "activity", "Listen to a grower, write the invoice from a list of inputs and explain your prescription and its cost.",
     "45 min", "class", "", ["Listen to the grower", "Write the invoice", "Explain the prescription", "Swap and score"]),
    ("8.2", "What does a sensor pay back?", "lab", "Work out ROI and payback of soil sensors from your own savings, find the best fertilizer rate, and plan for risk.",
     "45 min", "data", "", ["Benefit per year", "Cost and ROI", "Marginal input", "Plan for risk"]),
    ("8.3", "Careers in precision ag", "activity", "Match careers to the kit skills you used, research one, plan a job shadow and write a dated training plan.",
     "2 × 45 min", "class", "", ["Match careers to skills", "Research one career", "Plan a job shadow", "Write your training plan"]),
]

from .lesson_extras import EXTRA_STEPS as _XS  # noqa: E402  extra hands-on steps (measure and compare, graphs, speed tests)
LESSONS = [(c, t, k, sm, d, e, st, list(p) + [x["title"] for x in _XS.get(c, []) if x["title"] not in p])
           for c, t, k, sm, d, e, st, p in LESSONS]

UNITS = [  # number, name, what is in it
    ("0", "Know your kit", "Every part, plug and safety check."),
    ("1", "Electrical control and sensing", "Sensors, outputs, meter skills, wiring, faults and calibration."),
    ("2", "Soil and water", "Five soils, salt, soil tests and smart irrigation."),
    ("3", "Greenhouse climate and control", "Air, light, motors, alarms and automation."),
    ("4", "Code the farm", "Program an Arduino, up to a Farm Monitor capstone."),
    ("5", "The connected farm", "IoT, cloud feeds, radio range and security."),
    ("6", "AI Lab", "Predict, classify, find bad data and group zones."),
    ("7", "Weather, maps and variable rate", "From a forecast to a plan, a map and a file for each zone."),
    ("8", "Business and careers", "Advise a customer, work out payback and plan a career."),
]

KIT_NOTE = {  # what the optional Field add-on changes; every lesson runs on the Starter kit (or the Virtual plan, in simulation)
    "2.7": "Field add-on: logs every tray, so loam joins the comparison",
    "2.9": "Field add-on: a full week of data for every tray",
    "6.1": "Field add-on: predict for any tray or field node",
    "6.4": "Field add-on: zones from your own field nodes",
    "7.3": "Field add-on: map your own field nodes outdoors",
    "7.4": "Field add-on: zones from a real field",
}
EQUIPMENT = {"kit": "Whole kit", "class": "Classroom", "bench": "Soil bench", "trainer": "Trainer board", "deck": "Build deck", "r4": "Student Arduino", "data": "Data", "ai": "AI Lab",
             "climate": "Trainer + pods", "sim": "Simulation", "map": "Map"}


PLANS = [   # website licences (Nov 2026). Hardware kits are on /kits (services/kits.py).
    ("pilot", "Pilot", 0, "Free website licence for one school for one semester: every lesson, the AI Lab and the Field Studio. "
                          "The kit is bought separately at pilot pricing (see Kits and pricing)."),
    ("virtual", "Virtual", 30000, "No hardware: every lesson in simulation mode, the AI Lab and the Field Studio, for one school."),
    ("school", "School", 30000, "Per kit per year, with a Starter kit: all lessons on real hardware, unlimited classes, data exports, support."),
    ("district", "District", None, "Several schools: priced by quote, purchase order, privacy agreement, rostering."),
]


def seed_catalog(db):
    from .standards import MAP, short_codes
    # Lessons were re-ordered in Nov and Dec 2026. A lesson is known by its title: move each existing row, with its content,
    # to the lesson's present code, so assignments and journals keep pointing at the same lesson.
    now_code = {title: code for code, title, *_ in LESSONS}
    moves = [(r["id"], now_code[r["title"]]) for r in db.q("SELECT id, code, title FROM lessons") if now_code.get(r["title"], r["code"]) != r["code"]]
    for i, _ in moves:
        db.run("UPDATE lessons SET code = ? WHERE id = ?", "tmp-" + i, i)
    for i, code in moves:
        db.run("UPDATE lessons SET code = ? WHERE id = ?", code, i)
    have = {r["code"] for r in db.q("SELECT code FROM lessons")}
    for seq, (code, title, kind, summary, dur, eq, std, parts) in enumerate(LESSONS, 1):   # adds new lessons, keeps text current
        if code in MAP:
            std = short_codes(code)                                        # standards come from services/standards.py
        if code in have:
            db.run("UPDATE lessons SET title = ?, kind = ?, summary = ?, duration = ?, equipment = ?, standards = ?, parts = ?, seq = ? "
                   "WHERE code = ?", title, kind, summary, dur, eq, std, jdump(parts), seq, code)
        else:
            db.insert("lessons", id=new_id("ls"), code=code, title=title, kind=kind, summary=summary, duration=dur,
                      equipment=eq, standards=std, parts=jdump(parts), seq=seq)
    have_plans = {r["code"] for r in db.q("SELECT code FROM plans")}
    for code, name, cents, desc in PLANS:                                  # new plans are added, prices kept current
        if code in have_plans:
            db.run("UPDATE plans SET name = ?, price_cents = ?, description = ? WHERE code = ?", name, cents, desc, code)
        else:
            db.insert("plans", id=new_id("pl"), code=code, name=name, price_cents=cents, period="year", description=desc)
