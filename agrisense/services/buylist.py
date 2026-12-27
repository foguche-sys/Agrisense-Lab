"""Buy lists for lesson add-on parts (owner / staff page). Prices are single-unit list prices checked on the
date shown; "est." means an estimate to confirm before ordering. Quantities are per kit (one student group)."""

CHECKED = "26 Dec 2026"

LISTS = [
    {
        "id": "unit6-addons",
        "title": "Lessons 6.10 and 6.11 add-on parts",
        "why": "6.10 Code a pod yourself (I2C scan, read the AIR and LIGHT pods directly) and 6.11 Add a new sensor "
               "yourself (capacitive soil sensor on the UNO's A0). Spare pods so the Trainer keeps its own.",
        "items": [
            {"part": "Spare AIR pod: Adafruit AHT20 temperature and humidity, STEMMA QT / Qwiic",
             "sku": "Adafruit 4566 (DigiKey 1528-4566-ND)", "lesson": "6.10", "per_kit": 1, "cents": 450, "est": False,
             "url": "https://www.adafruit.com/product/4566", "note": "$4.05 each at 10 or more"},
            {"part": "Spare LIGHT pod: Adafruit BH1750 light sensor, STEMMA QT / Qwiic",
             "sku": "Adafruit 4681 (DigiKey 1528-4681-ND)", "lesson": "6.10", "per_kit": 1, "cents": 450, "est": False,
             "url": "https://www.adafruit.com/product/4681", "note": "$4.05 each at 10 or more"},
            {"part": "Qwiic / STEMMA QT cable, 4-pin JST-SH, about 100 mm",
             "sku": "Adafruit 4210 or SparkFun Qwiic 100 mm", "lesson": "6.10", "per_kit": 2, "cents": 100, "est": True,
             "url": "", "note": "Pods do not include a cable"},
            {"part": "Capacitive soil moisture sensor (analog, 3.3-5.5 V)",
             "sku": "DFRobot SEN0193 (DigiKey 1738-1184-ND)", "lesson": "6.11", "per_kit": 1, "cents": 590, "est": False,
             "url": "https://www.digikey.com/en/products/detail/dfrobot/sen0193/6588605",
             "note": "Generic 'v1.2' boards cost about $2-3 in multipacks; recheck DRY_RAW / WET_RAW for each batch"},
            {"part": "Male-to-female jumper wires (sensor to UNO header)",
             "sku": "Any 20 cm Dupont pack", "lesson": "6.11", "per_kit": 3, "cents": 10, "est": True,
             "url": "", "note": "Only if the sensor cable ends do not fit the UNO header"},
        ],
    },
]


def priced(kits=1):
    """Each list with line totals for `kits` kits."""
    out = []
    for bl in LISTS:
        rows, total = [], 0
        for it in bl["items"]:
            qty = it["per_kit"] * kits
            line = qty * it["cents"]
            total += line
            rows.append(dict(it, qty=qty, line=line))
        out.append(dict(bl, rows=rows, total=total, per_kit=sum(i["per_kit"] * i["cents"] for i in bl["items"])))
    return out
