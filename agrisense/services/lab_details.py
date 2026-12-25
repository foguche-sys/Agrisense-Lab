"""Deeper instructions for the Lab 1 to 4 lessons (Dec 2026), merged into lab_content.LABS at import.

For each lesson:
  intro  - "How it works" background, read before the steps
  steps  - per step, in order: why (one line), see (what you should see), fix (if not, try these), more (extra do-lines added at the end)
  add    - whole new steps appended after the existing ones (same shape as a lab step)
  ffa    - FFA CDE practice, SAE ideas and Career Ready Practices (CTE) the lesson builds
  exit   - one exit-ticket question
Numbers match the bench soils in services/simulate.py and the safety limits in the Trainer firmware.
"""

D = {
    "1.1": {
        "intro": ["Soil is made of sand, silt and clay grains, plus organic matter, air and water. Sand grains are big with big gaps, so water drains fast. "
                  "Clay grains are tiny with many tiny gaps that hold water tightly. Loam is a mix, which is why most farmers like it.",
                  "The bench has five trays: A sandy, B loam, C clay, D fertilized loam and E salty loam. A sensor measures moisture as the % of the soil's volume that is water."],
        "steps": [{"why": "Scientists predict before they measure, so they can tell what they learned.",
                   "see": "Five ranks and a reason. It is fine to be wrong.", "fix": ["Can't decide: rank by colour first (darker often looks wetter), then by feel."]},
                  {"why": "Texture is the biggest reason soils hold different amounts of water.",
                   "see": "Sand falls apart and feels gritty; clay holds a shape, smears and feels sticky; loam is in between.",
                   "fix": ["Soil too dry to squeeze: add one drop of water to the pinch only."], "more": ["Rub a pinch between finger and thumb: gritty = sand, silky = silt, sticky = clay."]},
                  {"why": "Measuring checks the prediction against evidence.",
                   "see": "Sandy (A) is usually lowest (about 8 to 15 %), clay (C) usually highest (about 25 to 38 %).",
                   "fix": ["A tray shows no reading: the probe is not in that tray; your teacher moves it, or use the class screen.",
                           "All trays read the same: they were watered just before class; read again tomorrow."]}],
        "ffa": ["CDE practice: Agronomy (soil texture and water holding).", "Research SAE idea: water holding capacity of soils from home or the school farm.",
                "Career Ready Practices: CRP.02, CRP.07."],
        "exit": "Which soil held the most water, what was its moisture %, and why?",
    },
    "1.2": {
        "intro": ["The 7-in-1 probe measures moisture, soil temperature, EC (salts), pH, and estimates of nitrogen (N), phosphorus (P) and potassium (K). "
                  "It answers the Trainer over RS485 in less than a second.",
                  "Each number answers a farm question: moisture (water now?), temperature (plant now?), EC (too salty or enough fertilizer?), pH (can roots take up nutrients?). "
                  "N, P and K are estimates from EC; a lab soil test is still the standard for fertilizer decisions."],
        "steps": [{"why": "You cannot use a number you cannot explain.", "see": "Each team member can explain one number to the others.", "fix": []},
                  {"why": "A probe needs full soil contact and a short wait to give a steady reading.",
                   "see": "Moisture, temperature, EC and pH settle within 30 seconds; EC is highest in E (salty) and D (fertilized).",
                   "fix": ["Numbers jump around: the prongs are not fully in; push straight down and press the soil around them.",
                           "Moisture 0 and EC says dry: the soil is below 10 %; that tray is too dry for EC, N, P and K."],
                   "more": ["Write the time of each reading so you can compare with the website's log later."]},
                  {"why": "Two teams measuring the same thing is how scientists check their work.",
                   "see": "Moisture within about 2 % and pH within about 0.2 between teams for the same tray at the same time.", "fix": []}],
        "ffa": ["CDE practice: Agronomy (soil fertility and pH).", "Research SAE idea: how soil temperature changes from morning to afternoon.",
                "Career Ready Practices: CRP.02, CRP.04 (communicate clearly)."],
        "exit": "Explain EC and pH to a farmer in one sentence each.",
    },
    "1.3": {
        "intro": ["An irrigation line needs three protections: water in the tank (the float), water actually flowing (pressure rises within 2 seconds) and no blockage "
                  "(pressure not above 150 kPa). The Trainer checks all three every time the pump runs and stops it after 30 seconds, then rests it 60 seconds.",
                  "The pump is switched by relay 1 to load jacks L1. The pressure sensor reads the line at the tee; the float switch sits in the tank."],
        "steps": [{"why": "A wrong or loose plug is the most common reason a pump will not run.",
                   "see": "Both GX12 plugs fully in and finger-tight; pump leads blue to L1 +, black to L1 -.",
                   "fix": ["A plug will not go in: turn it until the key lines up with the notch; never force it."],
                   "more": ["Power OFF before plugging anything into Field I/O or Outputs B.", "Ask your teacher to check before you power on."]},
                  {"why": "Pressure is the proof that water is moving.",
                   "see": "Pressure near 0 kPa when off, rising to about 20 to 60 kPa within 2 seconds while running, falling back after.",
                   "fix": ["Pressure stays at 0: check the PRESSURE plug and that the pump inlet is under water.",
                           "The run is refused: the tank float is down (tank LOW) or the pump is resting; wait 60 s."]},
                  {"why": "A pump that runs dry overheats and fails; the Trainer must stop it.",
                   "see": "The pump stops by itself about 2 seconds after starting and the NO FLOW message appears.",
                   "fix": ["It keeps running: stop it with STOP ALL PUMPS and tell your teacher at once."]}],
        "ffa": ["CDE practice: ATMS (power and technical systems: pumps and controls).", "Placement SAE link: irrigation dealer or installer.",
                "Career Ready Practices: CRP.02, CRP.08."],
        "exit": "Name the three things the Trainer checks before and while the pump runs.",
    },
    "1.4": {
        "intro": ["To water the right amount you need to know how much one second of pumping adds. The website records each run's moisture before and after "
                  "(the 'Actual' in the decision log) so you can work out a rate in % per second.",
                  "Water takes time to soak down to the probe, so the after reading is taken about 10 minutes later."],
        "steps": [{"why": "Two or three runs of different lengths show whether the rate stays the same.",
                   "see": "A plan with run lengths and a predicted moisture for each.", "fix": []},
                  {"why": "The teacher approves every run, so it is always safe.",
                   "see": "Your request shows Waiting, then Approved, then the Actual moisture appears in the decision log.",
                   "fix": ["Send to teacher is grey: pump requests are paused; ask your teacher.",
                           "Refused: the tank is low, the pump is resting, or the soil is already wet."]},
                  {"why": "The rate turns watering into a calculation instead of a guess.",
                   "see": "A rate of about 0.05 to 0.2 % per second, similar for each run.",
                   "fix": ["The rates are very different: one run may not have soaked in yet; check its time."],
                   "more": ["Scale it up: 1 inch of water on 1 acre is about 27,154 gallons. Use it to say how many gallons a 1 % rise would take on a field (ask your teacher for the field's root-zone depth)."]}],
        "ffa": ["CDE practice: Agronomy and Environmental and Natural Resources (irrigation water use).", "Research SAE idea: water needed by different soils for the same rise.",
                "Career Ready Practices: CRP.02 (math), CRP.07."],
        "exit": "Your rate is 0.1 % per second. How many seconds do you need to raise moisture by 3 %?",
    },
    "1.5": {
        "intro": ["EC (electrical conductivity) rises when salts are dissolved in soil water. Fertilizer is a salt, so a fertilized soil reads higher than plain loam. "
                  "Too much salt pulls water out of roots, so plants wilt even in wet soil.",
                  "Fertilizer bags show three numbers: % nitrogen (N), % phosphate (P2O5) and % potash (K2O). A 100 lb bag of 15-15-15 holds 15 lb of N."],
        "steps": [{"why": "Comparing to plain loam shows how much the salt or fertilizer added.",
                   "see": "D (fertilized) about 3 times B, E (salty) about 4 to 6 times B.", "fix": ["EC says dry: water that tray lightly and wait 10 minutes."]},
                  {"why": "Crops differ a lot in how much salt they tolerate.",
                   "see": "Tolerant: barley, cotton, sugar beet. Sensitive: beans, strawberries, onions.", "fix": []},
                  {"why": "Matching crop to soil is a key precision ag decision.", "see": "One crop per tray with an EC number in the reason.", "fix": []}],
        "add": [{"title": "Fertilizer math", "why": "Farmers buy fertilizer by product weight but plants need pounds of nutrient.",
                 "do": ["How much 15-15-15 supplies 6 kg of nitrogen? Product = nutrient needed ÷ % N = 6 ÷ 0.15.",
                        "How much 46-0-0 (urea) supplies the same 6 kg of N?", "Compare the two: which bag do you carry less of, and what else does 15-15-15 add?"],
                 "see": "40 kg of 15-15-15, or about 13 kg of 46-0-0.", "fix": ["Using percent as a whole number: 15 % is 0.15."],
                 "check": "Both answers with the working shown."}],
        "ffa": ["CDE practice: Agronomy (fertilizer and salinity).", "Research SAE idea: EC of different fertilizer doses in cups of soil.",
                "Career Ready Practices: CRP.02, CRP.08."],
        "exit": "How many kg of 15-15-15 supply 9 kg of nitrogen?",
    },
    "1.6": {
        "intro": ["The Build Deck is a stand-alone sensor node, like a soil station in a field. Its XIAO controller reads its own probe through an RS485 module, "
                  "reads the pods on the rail, shows the numbers on its screen and sends a reading to the website every minute (press SEND to send now).",
                  "Data path: probe → RS485 module → XIAO → Wi-Fi → website → tray E on Our tray and dashboards."],
        "steps": [{"why": "Knowing the parts is how you will fix the node later.", "see": "Every part named with one line on its job.", "fix": []},
                  {"why": "A wrong supply is the first thing to rule out.", "see": "12 V 11.5 to 12.6, 5 V 4.75 to 5.25, 3.3 V 3.15 to 3.45.",
                   "fix": ["12 V reads 0: the adapter is not plugged in at the wall.", "3.3 V low: tell your teacher (power zone, teacher only)."]},
                  {"why": "The probe is the node's main sensor.", "see": "Moisture, temperature, EC and pH on the deck's screen within 10 seconds.",
                   "fix": ["Probe: no answer: re-seat the GX16 plug; see the Build Deck guide troubleshooting."]},
                  {"why": "Pods add air and light data to the node.", "see": "Humidity rises when you breathe; light drops when covered.",
                   "fix": ["Pod not found: the plug is the wrong way or half in; black wire at pin 1."]},
                  {"why": "Two probes in the same soil should agree; if they do not, one needs checking.",
                   "see": "The deck's bottom line says sent and tray E shows the same numbers within a minute.",
                   "fix": ["Bottom line says HTTP and a number, or no Wi-Fi: see the Build Deck guide troubleshooting table."]}],
        "add": [{"title": "Draw the data flow", "why": "Precision ag technicians must explain how data moves from field to farmer.",
                 "do": ["Draw boxes: probe, RS485 module, XIAO, Wi-Fi router, website, dashboard, rule, pump.",
                        "Label each arrow with what moves (a reading, a command) and how often (every minute, every second)."],
                 "see": "A drawing a classmate can follow without asking.", "fix": [], "check": "Your data-flow drawing is in your journal."}],
        "ffa": ["CDE practice: ATMS (electrical and emerging technology).", "Research SAE idea (invention): improve the node's housing or battery life.",
                "Career Ready Practices: CRP.06 (creativity and innovation), CRP.11."],
        "exit": "List the parts a reading passes through from the deck's probe to the website.",
    },
    "1.7": {
        "intro": ["Soil loses water to evaporation and drainage. The drying rate in % per hour is the slope of the moisture line. "
                  "Sandy soil has big pores and dries quickly; clay holds water tightly and dries slowly."],
        "steps": [{"why": "A prediction makes the result meaningful.", "see": "A prediction with a reason based on texture.", "fix": []},
                  {"why": "Many readings over time show a trend, not a single moment.", "see": "Moisture falls steadily in both trays, faster in A.",
                   "fix": ["A jump up in the data: someone watered; note the time and leave that part out of the rate."]},
                  {"why": "A graph shows the rate at a glance.", "see": "Sandy about 0.4 to 0.7 % per hour, clay about 0.1 to 0.2 % per hour (room-dependent).",
                   "fix": ["Lines cross or wiggle: plot fewer points (one per 2 hours)."]},
                  {"why": "Claims need numbers.", "see": "Your claim quotes both rates.", "fix": []}],
        "ffa": ["CDE practice: Agronomy.", "Research SAE: a 2-week drying study with different mulches.", "Career Ready Practices: CRP.07, CRP.08."],
        "exit": "Which tray dried faster, by how many % per hour, and why?",
    },
    "1.8": {
        "intro": ["A dashboard is the operator's screen: it shows readings (gauges, charts) and gives controls (toggles, sliders). "
                  "Each widget is linked to one feed, such as your team's moisture or fan."],
        "steps": [{"why": "Each team has its own dashboards.", "see": "Your new dashboard opens empty.", "fix": ["No New button: you are on another team's page; pick your team at the top."]},
                  {"why": "Three kinds of widgets cover most farm screens.", "see": "A fan toggle, a moisture gauge and a pressure chart.",
                   "fix": ["The feed list is empty: the Trainer has not posted yet; check it is online."],
                   "more": ["Under Add a widget, pick the Widget type, then the Feed, type a Title and click Add widget."]},
                  {"why": "A control that does not work is worse than none.", "see": "The fan starts within about 1 to 3 seconds; the gauge matches Our tray.",
                   "fix": ["Toggle greyed out: your teacher must unlock Field Studio controls.", "Fan does not spin but relay clicks: check the GX12 power cable."]}],
        "ffa": ["CDE practice: ATMS emerging technology (data and displays).", "Career Ready Practices: CRP.11, CRP.04."],
        "exit": "Which widget would a grower look at first each morning, and why?",
    },
    "1.9": {
        "intro": ["A rule (an Action) is if-then logic: IF moisture < refill point THEN pump ON for 20 s. The teacher approves any rule that can run the pump, "
                  "and the Trainer's safety limits still apply (30 s maximum, 60 s rest, tank OK)."],
        "steps": [{"why": "The refill point depends on your soil and crop.", "see": "A number from Our tray's advisor, such as 20.5 % for bare salty loam.", "fix": []},
                  {"why": "A rule only runs once the teacher approves it.", "see": "Your rule shows approved.", "fix": ["Waiting for approval: remind your teacher.",
                   "The Save button refuses: For is above the pump maximum or Wait is below the pump rest; use 20 s and 300 s."],
                   "more": ["HOW TO WRITE ANY RULE (Field Studio > Rules > New rule), field by field:",
                            "Name: a clear name, for example 'Water tray B at 20.5 %'.",
                            "When feed: the sensor to watch, here your team's moisture feed.  is: is below.  value: your refill point (just the number).",
                            "Then: turn ON.  Output: pump.  For (s): 20.",
                            "Wait before repeating (s): 300, so the water has time to soak in before the rule can fire again.",
                            "Only from / to: the hours it may run, for example 08:00 to 16:00 (school day). Click Save.",
                            "Read the sentence the website writes back, for example 'When moisture is below 20.5, turn ON pump for 20 s; wait 300 s before repeating'. If it says what you meant, the rule is right."]},
                  {"why": "Testing and tuning is how engineers make a rule work in real life.",
                   "see": "The decision log shows a run soon after moisture drops below the threshold, and moisture rises back above it.",
                   "fix": ["It waters too often: increase the seconds a little so each run lasts longer.",
                           "It never waters: the threshold is below the current moisture; wait, or let the tray dry."]}],
        "ffa": ["CDE practice: ATMS (control systems) and Environmental and Natural Resources (water use).",
                "Research SAE idea: compare water used by a rule versus a fixed schedule over two weeks.", "Career Ready Practices: CRP.08, CRP.11."],
        "exit": "Write your rule in words and say one way you tuned it.",
    },
    "1.10": {
        "intro": ["The student Arduino UNO R4 WiFi plugs into STUDENT QWIIC on the Controller panel. The AgriSenseStudent library lets it read the Trainer's soil numbers "
                  "and ASK for a pump run (up to 20 s). The Trainer decides and answers OK or REFUSED with a reason, so student code can never run the pump unsafely."],
        "steps": [{"why": "The editor must see the board before it can upload.", "see": "The board name and port show in the editor.",
                   "fix": ["No port: try another USB-C cable (some only charge)."]},
                  {"why": "Reading first proves the connection works.", "see": "A line every 2 s with moisture, soil temperature, EC and pH.",
                   "fix": ["No answer from the Trainer: the cable is in the Coding panel's Qwiic socket; use STUDENT QWIIC.",
                           "Library not found: Sketch > Include Library > Add .ZIP Library, then pick AgriSenseStudent.zip."]},
                  {"why": "An LED face is a quick display a farmer can read from across a room.", "see": "Happy face in damp soil, sad face when the probe is lifted out.", "fix": []},
                  {"why": "Asking instead of switching keeps control with the safety system.", "see": "OK with the pump running, or REFUSED with a reason.",
                   "fix": ["REFUSED: your teacher has not unlocked the controls. That is correct until they do."]},
                  {"why": "Testing the limits proves the safety works.", "see": "120 s is refused (too long); the second ask within a minute is refused (pump resting).", "fix": []}],
        "ffa": ["CDE practice: ATMS emerging technology (programming controls).", "Research SAE idea (invention): code a new display or alarm.",
                "Career Ready Practices: CRP.06, CRP.11."],
        "exit": "Why can't your code switch the pump on by itself?",
    },
    "1.11": {
        "intro": ["A recommendation turns data into a decision a farmer can follow: how often to water, how much and why. Good recommendations use numbers, "
                  "show one clear chart and include a warning when something could go wrong."],
        "steps": [{"why": "A week of data shows patterns a single day hides.", "see": "One spreadsheet with a column for each tray.",
                   "fix": ["Empty file: pick a date range when the Trainer was online, or use the class sample data."]},
                  {"why": "Rates and counts are the evidence.", "see": "A drying rate and a number of refill-point events for each tray.", "fix": []},
                  {"why": "Each soil needs its own plan.", "see": "Five recommendations, each with seconds and how often.", "fix": []},
                  {"why": "A farmer decides in two minutes; so do judges.", "see": "One chart, one table, one clear sentence.", "fix": []}],
        "ffa": ["LDE practice: Agricultural Issues Forum or Extemporaneous speaking (presenting with evidence).", "CDE practice: Agronomy.",
                "Career Ready Practices: CRP.04, CRP.12."],
        "exit": "Write your recommendation for sandy soil in one sentence with two numbers.",
    },
    "2.1": {"intro": ["A straight line fitted to falling moisture gives a slope (how fast it dries) and R² (how well the line fits: 1 is perfect). "
                      "Following the line forward to the refill point predicts when to water. Checking the prediction later tells you how much to trust it."],
            "steps": [{"why": "Your own guess is the baseline the model must beat.", "see": "A number of hours and a reason.", "fix": []},
                      {"why": "Slope and R² tell you how fast and how reliable.", "see": "A negative slope (drying) and R² above about 0.8 for a steady tray.",
                       "fix": ["R² is low: the data includes a watering; pick a time range after the last watering."]},
                      {"why": "Saving lets the AI Lab check it for you later.", "see": "Your row shows waiting.", "fix": []},
                      {"why": "Error tells you how far off the line was.", "see": "An error in hours, early or late.", "fix": []},
                      {"why": "Explaining errors is how models get better.", "see": "A reason with evidence, such as a hotter day.", "fix": []}],
            "ffa": ["CDE practice: ATMS emerging technology (data and AI).", "Research SAE: compare model predictions over a month.", "Career Ready Practices: CRP.07, CRP.11."],
            "exit": "What do the slope and R² tell a farmer?"},
    "2.2": {"intro": ["An image model learns from labelled examples: healthy, yellowing and pest-damaged leaves. It is tested on photos it has never seen. "
                      "Accuracy is the share it gets right; a confusion table shows which kinds it mixes up."],
            "steps": [{"why": "Variety in photos makes a model that works in real light.", "see": "Three folders of 30+ photos.", "fix": ["All photos look the same: change angle, light and background."]},
                      {"why": "Keeping photos aside is a fair test.", "see": "Training complete.", "fix": []},
                      {"why": "Testing on new photos measures real accuracy.", "see": "30 results tallied.", "fix": []},
                      {"why": "Saving records the result for the class.", "see": "An accuracy % in Results.", "fix": []},
                      {"why": "Finding blind spots is how AI is improved.", "see": "A second accuracy, higher or with a reason why not.", "fix": []}],
            "ffa": ["CDE practice: Agronomy (crop health) and ATMS emerging technology.", "Research SAE: a leaf-health model for a crop on the school farm.",
                    "Career Ready Practices: CRP.07, CRP.11."],
            "exit": "Which leaf type did your model confuse most, and what would you add to fix it?"},
    "2.3": {"intro": ["Sensors sometimes give bad readings: probe out of the soil, frozen values or sudden drops. Rules written in advance catch known faults; "
                      "a learned normal band catches anything unusual for that sensor. Each method misses things the other finds."],
            "steps": [{"why": "Moisture has the clearest faults.", "see": "A chart with a shaded normal band.", "fix": []},
                      {"why": "Each flag has a reason.", "see": "A list of flags with reasons.", "fix": []},
                      {"why": "Comparing methods shows their strengths.", "see": "Counts for rules, band and both.", "fix": []},
                      {"why": "Too many false alarms make farmers ignore alarms.", "see": "A choice with a reason.", "fix": []}],
            "ffa": ["CDE practice: ATMS (troubleshooting systems).", "Career Ready Practices: CRP.08, CRP.11."],
            "exit": "Give one bad-reading example and how you would catch it."},
    "2.4": {"intro": ["k-means clustering groups trays (or field nodes) whose readings are alike into zones. A zone gets one management plan, "
                      "which is how precision farms split a field into management zones."],
            "steps": [{"why": "Knowing the features helps you judge the zones.", "see": "The most different tray named (often E, salty).", "fix": []},
                      {"why": "Two zones is the simplest split.", "see": "Each tray assigned to zone 1 or 2.", "fix": []},
                      {"why": "Changing k tests how stable the zones are.", "see": "One tray moves to a new zone, with a reason.", "fix": []},
                      {"why": "Zones only matter if they change what you do.", "see": "A plan per zone with seconds and how often.", "fix": []}],
            "ffa": ["CDE practice: Agronomy and ATMS (geospatial and data).", "Research SAE: zones on the school plot with the Field add-on.", "Career Ready Practices: CRP.07, CRP.08."],
            "exit": "Why might a farmer choose 3 zones instead of 2?"},
    "2.5": {"intro": ["Who should decide: the model, the model with a person approving, or the farmer? Use your class's measured prediction errors as evidence, not opinions."],
            "steps": [{"why": "Evidence first.", "see": "Three average errors.", "fix": []}, {"why": "A clear position makes a good debate.", "see": "A side and a reason.", "fix": []},
                      {"why": "Everyone practises speaking with evidence.", "see": "Each person spoke once.", "fix": []},
                      {"why": "Writing locks in the reasoning.", "see": "A submitted journal entry.", "fix": []}],
            "ffa": ["LDE practice: Agricultural Issues Forum.", "Career Ready Practices: CRP.04, CRP.12, CRP.01 (responsible use of technology)."],
            "exit": "Write your position in one sentence with one number."},
    "3.1": {"intro": ["VPD (vapour pressure deficit) combines temperature and humidity into one number for how hard the air pulls water out of leaves. "
                      "Greenhouse growers aim for about 0.8 to 1.2 kPa."],
            "steps": [{"why": "Baseline readings first.", "see": "Room temperature about 18 to 26 °C and humidity about 25 to 60 %RH.", "fix": ["No AIR pod numbers: re-seat the Qwiic plug with power off."]},
                      {"why": "Changing the air proves the pod responds.", "see": "Hands warm it 1 to 4 °C; breath raises humidity 10 to 30 %RH.", "fix": []},
                      {"why": "The formula turns two numbers into one decision.", "see": "VPD values between about 0.3 and 2.5 kPa.", "fix": ["Check your calculator is not in radians-only mode for e^x; use the e^x key."]},
                      {"why": "Judging links numbers to plant health.", "see": "Each row marked too damp, good or too dry.", "fix": []}],
            "ffa": ["CDE practice: Nursery/Landscape and Floriculture (greenhouse climate).", "Research SAE: VPD in the school greenhouse through a day.", "Career Ready Practices: CRP.02, CRP.07."],
            "exit": "At 25 °C and 50 %RH, is the air good for plants? Show the VPD."},
    "3.2": {"intro": ["Plants use light for photosynthesis. The daily light integral (DLI) is the total light a plant gets in a day. Leafy greens need about 12 to 17 mol/m²/day."],
            "steps": [{"why": "The room sets the starting point.", "see": "Hundreds of lux at the bench, much more by a sunny window.", "fix": []},
                      {"why": "The grow light's output decides the plan.", "see": "Lux rises with the setting.", "fix": ["Light flickers below 30 %: normal for this dimming."]},
                      {"why": "DLI turns lux and hours into plant food.", "see": "A DLI for each setting.", "fix": []},
                      {"why": "The least power that meets the target saves money.", "see": "A setting and hours that reach 12 to 17.", "fix": []}],
            "ffa": ["CDE practice: Floriculture and Nursery/Landscape.", "Ownership SAE link: microgreens or seedlings under grow lights.", "Career Ready Practices: CRP.02, CRP.01."],
            "exit": "How many hours at your chosen setting reach a DLI of 14?"},
    "3.3": {"intro": ["One rule (ON above a temperature) makes the fan switch on and off rapidly near the set point. A dead band (ON above one value, OFF below a lower one) "
                      "stops that chatter, saving the fan and power. Greenhouses use the vent first and the fan when the vent is not enough.",
                      "Writing the rules (you learned this in lesson 1.9): Field Studio > Rules > New rule. Rule 1: When feed air-temp is above your ON point, Then turn ON, Output fan, For 120 s, "
                      "Wait 60 s (the minimum). Rule 2: When feed air-temp is below your OFF point, Then turn OFF, Output fan. Save each and read the sentence the website writes back."],
            "steps": [{"why": "Set points come from your room.", "see": "Two numbers 1 °C apart.", "fix": []},
                      {"why": "A single rule shows the problem.", "see": "Several switches in 5 minutes.", "fix": ["Fan never starts: warm the pod longer, or lower the ON point."]},
                      {"why": "The dead band is the fix.", "see": "Fewer switches than with one rule.", "fix": []},
                      {"why": "Vent and fan together save energy.", "see": "The servo moves to 120° and 30°.", "fix": []}],
            "ffa": ["CDE practice: ATMS (control systems) and Floriculture.", "Career Ready Practices: CRP.08, CRP.11."],
            "exit": "Why does a dead band reduce wear on the fan?"},
    "3.4": {"intro": ["An operator panel shows the most important information first and uses alarms only when action is needed. Knobs set targets, the LED bar is a quick gauge, the buzzer warns."],
            "steps": [{"why": "Knobs are set points a worker can change without a computer.", "see": "0 to 100 % end to end.", "fix": []},
                      {"why": "A bar gauge can be read from across a room.", "see": "Segments match moisture ÷ 5.", "fix": []},
                      {"why": "Alarms must mean something.", "see": "The tank alarm sounds and stops when the float is lifted.", "fix": []},
                      {"why": "Layout decides what a worker notices.", "see": "A dashboard with the key gauge at top left.", "fix": []}],
            "ffa": ["CDE practice: ATMS electrical and controls.", "Career Ready Practices: CRP.04, CRP.06."],
            "exit": "Which alarm on your panel is most important and why?"},
    "3.5": {"intro": ["A DC motor's speed follows the driver setting and its direction follows the sign (+ or -). Shade cloths, curtains and conveyors are driven this way."],
            "steps": [{"why": "Speed and direction are the two controls.", "see": "Faster with larger numbers, reversed with negative ones.", "fix": ["No movement: check the GX12 power cable."]},
                      {"why": "Measured speed lets you plan timing.", "see": "Turns per second rising with the setting. At 10 or 20 the motor may hum but not turn: it needs a minimum voltage to start.", "fix": ["Meter shows a minus sign: the probes are swapped or the motor is set to reverse. Both are fine; write the sign."]},
                      {"why": "Trade-offs are real design decisions.", "see": "A time for each speed and a chosen speed.", "fix": []},
                      {"why": "Linking sensors to motors is automation.", "see": "The motor runs when you cover and uncover the pod by hand.", "fix": []}],
            "add": [{"title": "Graph it and find the stall", "why": "Real motors are not as simple as the formula: friction means they need a minimum voltage to start.",
                     "do": ["Plot setting (x) against turns per second (y), and setting against measured volts, on the same page.",
                            "Mark the lowest setting where the motor starts. Is speed a straight line from 0? Is voltage?"],
                     "see": "Volts follow a straight line from 0, but speed only starts after the stall point, then rises roughly in a line.",
                     "fix": [], "check": "Two graphs, with the start setting marked."}],
            "ffa": ["CDE practice: ATMS (power and machinery).", "Career Ready Practices: CRP.06, CRP.08."],
            "exit": "How long does 25 turns take at your chosen speed?"},
    "3.6": {"intro": ["Pressure tells the health of an irrigation line: normal pressure means water flows; high means blocked; low means a leak or a dry pump. "
                      "Technicians record what they found and fixed on a service work order."],
            "steps": [{"why": "Normal is the reference.", "see": "A steady pressure, about 20 to 60 kPa.", "fix": []},
                      {"why": "A blockage raises pressure.", "see": "Pressure rises; BLOCKED stops the pump above 150 kPa.", "fix": []},
                      {"why": "A leak lowers pressure.", "see": "Lower than normal.", "fix": []},
                      {"why": "A chart lets anyone diagnose quickly.", "see": "Three problems with symptoms and first checks.", "fix": []}],
            "add": [{"title": "Fault-finding practical with a work order", "why": "This is the Level 2 AgriSense Precision Ag Technician skill check.",
                     "do": ["Your teacher plants a fault (for example a loose GX12 plug, a pinched tube or a float upside down).",
                            "Do the pre-checks: 12 V supply, tank level, probe plugged in, Trainer online.",
                            "Use the meter and the dashboard to find the fault step by step. Fix it. Power off before moving any lead.",
                            "Fill the service work order: device, serial, the fault, what you measured, the fix."],
                     "see": "The fault fixed and a complete work order.", "fix": ["Stuck: go back to the pressure chart you made and start from the symptom."],
                     "check": "Work order handed in and the system working."}],
            "ffa": ["CDE practice: ATMS (troubleshooting, scored like the CDE practicums).", "Placement SAE link: irrigation service technician.",
                    "Career Ready Practices: CRP.08, CRP.02."],
            "exit": "Pressure is high and the pump stops. What is wrong and what do you check first?"},
    "4.1": {"intro": ["Soil dries faster on hot, dry, bright days. VPD and total light explain much of the change. A scatter plot with a trend line shows how strong the link is."],
            "steps": [{"why": "Four columns let you compare weather and soil.", "see": "One file, four columns.", "fix": []},
                      {"why": "Daily numbers smooth out the noise.", "see": "One row per day.", "fix": []},
                      {"why": "The stronger link is the better predictor.", "see": "One plot with points closer to the line.", "fix": []},
                      {"why": "A forecast turns into a decision.", "see": "A prediction and water today, tomorrow or wait.", "fix": []}],
            "ffa": ["CDE practice: Agronomy and Environmental and Natural Resources.", "Research SAE: weather-based irrigation scheduling.", "Career Ready Practices: CRP.07, CRP.08."],
            "exit": "Tomorrow is hotter and drier. Water sooner or later? Why?"},
    "4.2": {"intro": ["A field trial compares plans fairly: same soil, same time, one change. Simulation runs it quickly; the real bench checks it."],
            "steps": [{"why": "One plan per team makes a fair trial.", "see": "Every plan has a team.", "fix": []},
                      {"why": "A log is the evidence.", "see": "Runs and moisture readings logged.", "fix": []},
                      {"why": "Water used and stress time are the two scores.", "see": "Two numbers per plan.", "fix": []},
                      {"why": "Real data checks the model.", "see": "A sentence comparing real and simulated.", "fix": []}],
            "ffa": ["CDE practice: Agronomy.", "Research SAE: a real watering trial on the school plot.", "Career Ready Practices: CRP.07, CRP.12."],
            "exit": "Which plan won, and by how much water?"},
    "4.3": {"intro": ["A map shows where readings differ. Grid sampling divides a field into equal cells and samples one point in each, so every part of the field is measured. "
                      "Coloured points and zone lines turn the map into a plan."],
            "steps": [{"why": "Every reading needs a place.", "see": "A position for every sensor.", "fix": []},
                      {"why": "Labels make the map useful.", "see": "Every point labelled.", "fix": []},
                      {"why": "Colour shows the pattern at a glance.", "see": "A key and coloured points.", "fix": []},
                      {"why": "Zones group areas for one plan.", "see": "Two or three zones with reasons.", "fix": []}],
            "add": [{"title": "Grid sampling", "why": "Grid sampling is how agronomists collect soil samples across a field.",
                     "do": ["Draw a grid over the bench (or the school plot): one cell per tray, or 3 m × 3 m outdoors.",
                            "Give each cell a sample ID (A1, A2 …). Take one probe reading at the centre of each cell.",
                            "Write the ID, position, moisture, EC and pH for each cell in your table."],
                     "see": "Every cell has an ID and a reading.", "fix": [], "check": "A complete grid table."}],
            "ffa": ["CDE practice: Agronomy and ATMS (geospatial).", "Research SAE: grid map of the school plot with the Field add-on.", "Career Ready Practices: CRP.07, CRP.11."],
            "exit": "Why sample in a grid instead of one spot?"},
    "4.4": {"intro": ["Variable-rate application gives each zone what it needs instead of one rate for the whole field. The savings are water, fertilizer, energy and money. "
                      "A prescription is the plan that says the rate for each zone."],
            "steps": [{"why": "The uniform plan is the comparison.", "see": "Total seconds per week.", "fix": []},
                      {"why": "Each zone gets its own amount.", "see": "Seconds per zone and a total lower than uniform.", "fix": []},
                      {"why": "Money convinces farmers.", "see": "Water and money saved.", "fix": []},
                      {"why": "Clear pitches win customers.", "see": "One chart, one number.", "fix": []}],
            "add": [{"title": "Prescription and invoice", "why": "Ag service providers deliver a prescription and bill for it.",
                     "do": ["Write the prescription as a table: zone, rate (seconds per week or gallons), area.",
                            "Write a customer invoice: sensors, water, power, labour (hours × rate), total.",
                            "Explain the prescription and the invoice to a classmate playing the farmer."],
                     "see": "A prescription table and an invoice with a correct total.", "fix": [], "check": "Both handed in."}],
            "ffa": ["CDE practice: Agricultural Sales and Farm and Agribusiness Management.", "Ownership SAE idea: a sensor-based watering service.",
                    "Career Ready Practices: CRP.04, CRP.02."],
            "exit": "How much did your variable-rate plan save per week?"},
}


def _ex(name):
    """The student library's example program, shown on the lab page so students can copy it."""
    import os
    p = os.path.join(os.path.dirname(__file__), "..", "..", "firmware", "AgriSenseStudent", "examples", name, name + ".ino")
    try:
        with open(p) as f:
            return f.read()
    except OSError:
        return ""


def apply(labs):
    D["1.10"]["steps"][1]["code"] = _ex("ReadSoil")
    D["1.10"]["steps"][2]["code"] = _ex("LedFace")
    D["1.10"]["steps"][3]["code"] = _ex("AskForWater")
    """Merge the deeper instructions into LABS (called once from lab_content)."""
    for code, d in D.items():
        lab = labs.get(code)
        if not lab:
            continue
        if d.get("intro"):
            lab["intro"] = d["intro"]
        for step, extra in zip(lab["steps"], d.get("steps", [])):
            for k in ("why", "see", "fix", "tip", "code"):
                if extra.get(k):
                    step[k] = extra[k]
            if extra.get("more"):
                step["do"] = list(step["do"]) + extra["more"]
        if d.get("add"):
            titles = {s["title"] for s in lab["steps"]}
            lab["steps"] = list(lab["steps"]) + [s for s in d["add"] if s["title"] not in titles]
        for k in ("ffa", "exit"):
            if d.get(k):
                lab[k] = d[k]
    return labs
