"""Generate a labelled dataset of synthetic civic complaints.

Run directly (``python -m scripts.generate_dataset``) or import
:func:`build_rows` from elsewhere.  The dataset is used to train the complaint
category classifier and to seed demo data.
"""

from __future__ import annotations

import csv
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import config  # noqa: E402

LOCATIONS = [
    "MG Road", "Main Market", "Ring Road", "Station Road", "Park Street",
    "Lake View Colony", "Gandhi Nagar", "Nehru Park", "Old Bus Stand",
    "Sector 12", "Sector 7", "Green Avenue", "Rose Garden Lane", "Church Street",
    "Riverside Road", "Industrial Area", "Civic Centre", "Model Town",
    "Subhash Chowk", "Hospital Road", "School Lane", "Market Yard",
]

# category -> list of (title template, description template)
CATEGORY_SAMPLES: dict[str, list[tuple[str, str]]] = {
    "Roads & Potholes": [
        ("Large pothole on {loc}", "A deep pothole has formed on {loc} and water collects inside it, making it invisible to riders."),
        ("Broken road surface at {loc}", "The asphalt on {loc} has broken away leaving loose gravel and sharp edges."),
        ("Road caved in near {loc}", "A portion of the road near {loc} has caved in after the recent rains and is a safety hazard."),
        ("Damaged speed breaker on {loc}", "The speed breaker on {loc} has crumbled and vehicles are scraping their underside."),
        ("No road repair at {loc}", "The stretch from {loc} to the main junction has not been repaired for months and is full of potholes."),
    ],
    "Street Lighting": [
        ("Street lights not working on {loc}", "All the street lights along {loc} have been off for a week, leaving the road pitch dark."),
        ("Broken lamp post at {loc}", "A lamp post on {loc} is leaning dangerously and the bulb is broken."),
        ("Dark stretch near {loc}", "There are no working lights between {loc} and the bus stop, it is unsafe for women and children."),
        ("Flickering street light on {loc}", "The street light outside my house on {loc} keeps flickering the whole night."),
        ("Damaged light pole at {loc}", "A vehicle hit the light pole at {loc} and it is now hanging over the footpath."),
    ],
    "Garbage & Sanitation": [
        ("Garbage not collected at {loc}", "The garbage bins on {loc} have not been cleared for several days and waste is spilling onto the road."),
        ("Open dump near {loc}", "An open dump has formed at {loc} and is attracting stray animals and flies."),
        ("Overflowing bin at {loc}", "The community bin at {loc} is overflowing and the stench is unbearable."),
        ("Waste burning at {loc}", "Someone is burning garbage at {loc} every evening and the smoke is choking nearby residents."),
        ("No sweeping on {loc}", "The road at {loc} has not been swept for weeks and is littered with plastic."),
    ],
    "Water Supply": [
        ("No water supply in {loc}", "There has been no water supply in {loc} for the last three days."),
        ("Dirty water from tap in {loc}", "The tap water in {loc} is muddy and has a foul smell, it is unsafe for drinking."),
        ("Water pipeline leaking at {loc}", "A water pipeline is leaking continuously at {loc} and a large amount of water is being wasted."),
        ("Low water pressure at {loc}", "The water pressure in {loc} is very low and upper floors receive no supply at all."),
        ("Water tanker not reaching {loc}", "The water tanker has not reached {loc} for a week despite repeated complaints."),
    ],
    "Drainage & Sewage": [
        ("Sewage overflow at {loc}", "The drain at {loc} is overflowing and sewage is flowing onto the street."),
        ("Blocked drain near {loc}", "The storm water drain near {loc} is blocked with plastic and garbage."),
        ("Open manhole at {loc}", "An open manhole at {loc} has no cover and is a serious danger, especially at night."),
        ("Stagnant water at {loc}", "Stagnant water has collected at {loc} after the drain got blocked, mosquitoes are breeding here."),
        ("Sewer line choked at {loc}", "The sewer line at {loc} is choked and foul water is entering the ground floor houses."),
    ],
    "Electricity Supply": [
        ("Frequent power cuts in {loc}", "There are frequent power cuts in {loc} every evening without any notice."),
        ("Transformer sparking at {loc}", "The transformer at {loc} is sparking and making loud noises."),
        ("Live wire hanging at {loc}", "A live electric wire is hanging low at {loc} and can be touched by passers-by."),
        ("No power supply at {loc}", "There has been no electricity in {loc} since yesterday morning."),
        ("Meter fault at {loc}", "The electric meter at {loc} is faulty and bills are unusually high."),
    ],
    "Traffic & Signals": [
        ("Traffic signal not working at {loc}", "The traffic signal at {loc} is not working and there is chaos during peak hours."),
        ("Heavy traffic jam at {loc}", "There is a huge traffic jam at {loc} every morning due to illegal parking."),
        ("Missing zebra crossing at {loc}", "The zebra crossing at {loc} has faded completely and pedestrians are at risk."),
        ("Wrong side driving at {loc}", "Vehicles are driving on the wrong side near {loc} and causing accidents."),
        ("Broken divider on {loc}", "The road divider at {loc} is broken and vehicles are crossing over it."),
    ],
    "Public Safety": [
        ("Unsafe footpath at {loc}", "The footpath at {loc} is broken and pedestrians are forced to walk on the road."),
        ("Illegal parking blocking {loc}", "Illegal parking at {loc} is blocking emergency vehicle access."),
        ("Street crime reported at {loc}", "There have been repeated incidents of snatching at {loc} in the evening."),
        ("No street patrol at {loc}", "There is no police patrolling near {loc} and anti-social activities are increasing."),
        ("Unsecured construction site at {loc}", "The construction site at {loc} has no barricades and is dangerous for children."),
    ],
    "Parks & Trees": [
        ("Overgrown park at {loc}", "The park at {loc} is overgrown with weeds and the benches are broken."),
        ("Dead tree branch over {loc}", "A large dead branch is hanging over the road at {loc} and could fall anytime."),
        ("Broken swings at {loc}", "The children's swings in the park at {loc} are broken and unsafe."),
        ("Tree fallen on {loc}", "A tree has fallen on {loc} after the storm and is blocking the road."),
        ("Park lights not working at {loc}", "The park at {loc} has no working lights and is unsafe after sunset."),
    ],
    "Stray Animals": [
        ("Stray dogs menace at {loc}", "A pack of stray dogs at {loc} chases children and has bitten two people."),
        ("Cattle on road at {loc}", "Stray cattle are sitting in the middle of the road at {loc} and causing accidents."),
        ("Sick stray animal at {loc}", "A sick and injured stray dog is lying near {loc} and needs help."),
        ("Monkeys troubling residents at {loc}", "Monkeys are entering homes and shops near {loc} and creating trouble."),
        ("Stray pigs near {loc}", "Stray pigs are roaming near {loc} and the area has become unhygienic."),
    ],
    "Noise Pollution": [
        ("Loud speakers at {loc}", "Loudspeakers are being played at high volume at {loc} late into the night."),
        ("Construction noise at {loc}", "Construction work at {loc} continues past midnight and disturbs residents."),
        ("Honking chaos at {loc}", "Unnecessary honking at {loc} throughout the day is causing noise pollution."),
        ("Generator noise at {loc}", "A diesel generator at {loc} runs all night and is very loud."),
        ("Late night party noise at {loc}", "Loud music from a banquet hall near {loc} continues past permitted hours."),
    ],
    "Air Pollution": [
        ("Garbage burning smoke at {loc}", "Constant burning of waste at {loc} is releasing toxic smoke into the air."),
        ("Dust from road at {loc}", "Unpaved road at {loc} is raising dust that is causing breathing problems."),
        ("Factory emissions near {loc}", "A factory near {loc} is releasing dark smoke throughout the day."),
        ("Construction dust at {loc}", "Construction work at {loc} is spreading dust over nearby homes."),
        ("Smog near {loc}", "Heavy smog has settled over {loc} due to pollution and it is hard to breathe."),
    ],
    "Encroachment & Construction": [
        ("Illegal encroachment at {loc}", "Shops have illegally encroached on the footpath at {loc}, forcing people onto the road."),
        ("Unauthorised construction at {loc}", "An unauthorised structure is being built at {loc} without any permission."),
        ("Debris dumped at {loc}", "Construction debris has been dumped at {loc} and is blocking the lane."),
        ("Hawkers blocking {loc}", "Street vendors have occupied the entire lane at {loc}."),
        ("Illegal hoardings at {loc}", "Large hoardings have been put up at {loc} without permission."),
    ],
    "Others": [
        ("Civic issue at {loc}", "There is a general civic problem at {loc} that needs the attention of the authorities."),
        ("Public facility missing at {loc}", "A public facility is missing at {loc} and residents are facing difficulties."),
        ("Broken public property at {loc}", "Public property at {loc} has been damaged and needs repair."),
        ("Signboard missing at {loc}", "The signboard at {loc} is missing and people are getting confused."),
        ("Poor maintenance at {loc}", "The area at {loc} is poorly maintained and needs improvement."),
    ],
}

PRIORITY_FILLERS: dict[str, list[str]] = {
    "Critical": [
        "This is an emergency. A child has already been injured here and there is immediate danger to life.",
        "This has caused an accident and someone was seriously injured. Please act urgently before someone dies.",
        "There is a life threatening hazard here and it is getting worse every hour. Emergency action is required immediately.",
    ],
    "High": [
        "It is very dangerous at night and two-wheelers keep skidding here. This has been pending for weeks.",
        "The situation is unsafe and getting worse. Several people have complained but nothing has been done.",
        "This is dangerous for children and the elderly. Please resolve it at the earliest.",
    ],
    "Medium": [
        "This needs attention. It has been a few days and the problem is continuing.",
        "Please look into this matter and get it fixed soon.",
        "Residents are facing inconvenience daily because of this issue.",
    ],
    "Low": [
        "It is a minor issue but please fix it when possible.",
        "Just reporting this for your information and records.",
        "Cleanliness and upkeep could be improved here.",
    ],
}


def build_rows(count: int | None = None, seed: int = 42) -> list[dict[str, str]]:
    """Return synthetic complaint rows as a list of dictionaries."""
    rng = random.Random(seed)
    rows: list[dict[str, str]] = []
    priority_buckets = list(PRIORITY_FILLERS.keys())

    for category, samples in CATEGORY_SAMPLES.items():
        for title_tmpl, description_tmpl in samples:
            additions = max(4, (count // len(CATEGORY_SAMPLES)) if count else 10)
            for i in range(additions):
                location = rng.choice(LOCATIONS)
                priority = priority_buckets[i % len(priority_buckets)]
                filler = rng.choice(PRIORITY_FILLERS[priority])
                title = title_tmpl.format(loc=location)
                description = description_tmpl.format(loc=location) + " " + filler
                rows.append(
                    {
                        "title": title,
                        "description": description,
                        "category": category,
                        "priority": priority,
                        "address": f"{location}, {config.SETTINGS.default_city}",
                    }
                )

    rng.shuffle(rows)
    if count:
        rows = rows[:count]
    return rows


def write_dataset(path: Path | None = None) -> Path:
    path = path or config.DATASET_PATH
    rows = build_rows()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["title", "description", "category", "priority", "address"]
        )
        writer.writeheader()
        writer.writerows(rows)
    return path


if __name__ == "__main__":
    output = write_dataset()
    rows = build_rows()
    categories = sorted({row["category"] for row in rows})
    print(f"Wrote {len(rows)} rows to {output}")
    print(f"Categories: {len(categories)}")
    print(f"Priorities: {sorted({row['priority'] for row in rows})}")
