"""
VedaPath Backend — Panchang Service
Computes traditional Hindu calendar data for the current day.
"""

from __future__ import annotations

import math
from datetime import date, datetime

from models.schemas import FestivalItem, MuhurtaItem, PanchangResponse

HINDU_MONTHS = [
    "Chaitra", "Vaishakha", "Jyeshtha", "Ashadha",
    "Shravana", "Bhadrapada", "Ashwin", "Kartika",
    "Margashirsha", "Pausha", "Magha", "Phalguna",
]

TITHIS = [
    "Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami",
    "Shashthi", "Saptami", "Ashtami", "Navami", "Dashami",
    "Ekadashi", "Dwadashi", "Trayodashi", "Chaturdashi", "Purnima/Amavasya",
]

NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira",
    "Ardra", "Punarvasu", "Pushya", "Ashlesha", "Magha",
    "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra", "Swati",
    "Vishakha", "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha",
    "Uttara Ashadha", "Shravana", "Dhanishtha", "Shatabhisha",
    "Purva Bhadrapada", "Uttara Bhadrapada", "Revati",
]

YOGA_NAMES = [
    "Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana",
    "Atiganda", "Sukarman", "Dhriti", "Shula", "Ganda",
    "Vriddhi", "Dhruva", "Vyaghata", "Harshana", "Vajra",
    "Siddhi", "Vyatipata", "Variyan", "Parigha", "Shiva",
    "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma",
    "Indra", "Vaidhriti",
]

VAARS = ["Ravivar", "Somvar", "Mangalvar", "Budhvar", "Guruvar", "Shukravar", "Shanivar"]

RAHU_KAAL_BY_DAY = [
    "4:30–6:00 PM",   # Sunday
    "7:30–9:00 AM",   # Monday
    "3:00–4:30 PM",   # Tuesday
    "12:00–1:30 PM",  # Wednesday
    "1:30–3:00 PM",   # Thursday
    "10:30 AM–12:00 PM",  # Friday
    "9:00–10:30 AM",  # Saturday
]

KARANAS = ["Bava", "Balava", "Kaulava", "Taitila", "Gara", "Vanija", "Vishti"]

FESTIVALS: list[dict] = [
    {"name": "Holi", "date": "2026-03-03", "significance": "Festival of colors and renewal"},
    {"name": "Ugadi", "date": "2026-03-19", "significance": "New year in several Hindu traditions"},
    {"name": "Ram Navami", "date": "2026-03-26", "significance": "Birth of Lord Rama"},
    {"name": "Hanuman Jayanti", "date": "2026-04-01", "significance": "Birth of Lord Hanuman"},
    {"name": "Akshaya Tritiya", "date": "2026-04-19", "significance": "Auspicious day for beginnings and charity"},
    {"name": "Jagannath Rathyatra", "date": "2026-07-15", "significance": "Chariot festival of Lord Jagannath"},
    {"name": "Guru Purnima", "date": "2026-07-28", "significance": "Day to honor spiritual teachers"},
    {"name": "Raksha Bandhan", "date": "2026-08-27", "significance": "Bond between siblings"},
    {"name": "Janmashtami", "date": "2026-09-03", "significance": "Birth of Lord Krishna"},
    {"name": "Ganesh Chaturthi", "date": "2026-09-14", "significance": "Birthday of Lord Ganesha"},
    {"name": "Navratri Begins", "date": "2026-10-11", "significance": "Nine nights of Devi worship"},
    {"name": "Dussehra", "date": "2026-10-20", "significance": "Victory of dharma over adharma"},
    {"name": "Diwali", "date": "2026-11-08", "significance": "Festival of lights and Lakshmi Puja"},
]


def _day_of_year(d: date) -> int:
    return (d - date(d.year, 1, 1)).days + 1


def _upcoming_festivals(count: int = 6) -> list[FestivalItem]:
    today = date.today().isoformat()
    upcoming = [f for f in FESTIVALS if f["date"] >= today]
    if not upcoming:
        upcoming = FESTIVALS
    return [FestivalItem(**f) for f in upcoming[:count]]


def get_panchang() -> PanchangResponse:
    now = datetime.now()
    today = now.date()
    doy = _day_of_year(today)
    weekday = today.weekday()  # 0=Mon, 6=Sun
    # Shift so 0=Sun like Vaar
    sun_based = (weekday + 1) % 7

    tithi = TITHIS[doy % 15]
    nakshatra = NAKSHATRAS[doy % 27]
    yoga = YOGA_NAMES[doy % 27]
    vaar = VAARS[sun_based]
    maasa = HINDU_MONTHS[math.floor(doy / 30) % 12]
    karana = KARANAS[doy % 7]
    rahu_kaal = RAHU_KAAL_BY_DAY[sun_based]

    date_label = now.strftime("%A, %d %B %Y")

    muhurtas = [
        MuhurtaItem(label="Brahma Muhurta", time="4:30 AM – 6:00 AM", type="auspicious"),
        MuhurtaItem(label="Abhijit Muhurta", time="11:45 AM – 12:30 PM", type="auspicious"),
        MuhurtaItem(label="Rahu Kaal", time=rahu_kaal, type="avoid"),
    ]

    return PanchangResponse(
        tithi=tithi,
        nakshatra=nakshatra,
        yoga=yoga,
        vaar=vaar,
        maasa=maasa,
        karana=karana,
        rahu_kaal=rahu_kaal,
        abhijit="11:45 AM – 12:30 PM",
        brahma_muhurta="4:30 AM – 6:00 AM",
        date_label=date_label,
        muhurtas=muhurtas,
        upcoming_festivals=_upcoming_festivals(),
    )
