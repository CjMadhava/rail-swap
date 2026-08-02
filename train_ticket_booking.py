from __future__ import annotations

import argparse
import csv
import html
import json
import math
import mimetypes
import re
import secrets
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
BOOKINGS_FILE = DATA_DIR / "train_bookings.csv"
ACCOUNTS_FILE = DATA_DIR / "train_accounts.csv"
FOOD_ORDERS_FILE = DATA_DIR / "train_food_orders.csv"
TATKAL_OPEN_DAYS = 3
TATKAL_FARE_MULTIPLIER = 1.2
TICKET_DISCOUNT_MULTIPLIER = 0.6
PHONEPE_RECEIVER_NUMBER = "7396502651"
PHONEPE_PAYMENT_INSTRUCTION = f"Pay to PhonePe number {PHONEPE_RECEIVER_NUMBER}, then enter the transaction/reference ID."
PLATFORM_TICKET_BASE_FARE = 10

ACCOUNT_FIELDS = [
    "created_at",
    "account_id",
    "name",
    "phone",
    "email",
    "aadhaar_masked",
    "address",
]

BOOKING_FIELDS = [
    "created_at",
    "account_id",
    "pnr",
    "ticket_type",
    "train_no",
    "train_name",
    "from_station",
    "to_station",
    "platform_station",
    "valid_until",
    "travel_date",
    "class_code",
    "class_name",
    "passenger_count",
    "total_fare",
    "contact_name",
    "contact_phone",
    "payment_method",
    "payment_detail",
    "payment_status",
    "payment_ref",
    "boarding_platform",
    "cancellation_status",
    "coach_position",
    "passengers_json",
]

FOOD_ORDER_FIELDS = [
    "created_at",
    "order_id",
    "pnr",
    "train_no",
    "train_name",
    "delivery_station",
    "delivery_time",
    "contact_name",
    "contact_phone",
    "seat_note",
    "items_json",
    "item_count",
    "total_amount",
    "payment_method",
    "payment_detail",
    "payment_status",
    "payment_ref",
    "order_status",
]

FOOD_MENU = [
    {
        "id": "veg_thali",
        "name": "Veg Thali",
        "description": "Rice, dal, two curries, curd, and pickle.",
        "price": 140,
    },
    {
        "id": "paneer_combo",
        "name": "Paneer Combo",
        "description": "Paneer curry with roti, jeera rice, and salad.",
        "price": 170,
    },
    {
        "id": "chicken_biryani",
        "name": "Chicken Biryani",
        "description": "Hyderabadi style biryani with raita.",
        "price": 190,
    },
    {
        "id": "idli_sambar",
        "name": "Idli Sambar",
        "description": "Four soft idlis with hot sambar and chutney.",
        "price": 80,
    },
    {
        "id": "tea_snacks",
        "name": "Tea & Snacks",
        "description": "Tea with samosa and biscuits.",
        "price": 55,
    },
    {
        "id": "water_bottle",
        "name": "Water Bottle",
        "description": "One litre sealed drinking water bottle.",
        "price": 25,
    },
]

TRAINS = [
    {
        "number": "12797",
        "name": "Rayalaseema Express",
        "route": ["Tirupati", "Renigunta", "Kadapa", "Proddatur", "Nandyal", "Kurnool", "Hyderabad"],
        "departure": "06:15",
        "arrival": "17:40",
        "duration": "11h 25m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 320, "seats": 72},
            "3A": {"name": "AC 3 Tier", "fare": 920, "seats": 48},
            "2A": {"name": "AC 2 Tier", "fare": 1350, "seats": 32},
        },
    },
    {
        "number": "17652",
        "name": "Kacheguda Express",
        "route": ["Guntur", "Narasaraopet", "Markapur", "Nandyal", "Kurnool", "Kacheguda"],
        "departure": "08:30",
        "arrival": "19:05",
        "duration": "10h 35m",
        "days": "Mon, Wed, Fri",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 285, "seats": 80},
            "3A": {"name": "AC 3 Tier", "fare": 840, "seats": 42},
            "CC": {"name": "Chair Car", "fare": 560, "seats": 60},
        },
    },
    {
        "number": "20701",
        "name": "Vande Bharat Intercity",
        "route": ["Hyderabad", "Kurnool", "Nandyal", "Kadapa", "Renigunta", "Tirupati"],
        "departure": "14:20",
        "arrival": "21:35",
        "duration": "7h 15m",
        "days": "Tue, Thu, Sat, Sun",
        "classes": {
            "CC": {"name": "Chair Car", "fare": 1180, "seats": 120},
            "EC": {"name": "Executive Chair", "fare": 2180, "seats": 36},
        },
    },
    {
        "number": "17216",
        "name": "Dharmavaram Machilipatnam Express",
        "route": [
            "Dharmavaram",
            "Anantapur",
            "Gooty Fort",
            "Tadipatri",
            "Muddanur",
            "Yerraguntla Jn",
            "Proddatur",
            "Jammalamadugu",
            "Kovelakuntla",
            "Nandyal",
            "Markapuram Road",
            "Vijayawada",
            "Pedana",
            "Machilipatnam",
        ],
        "departure": "20:10",
        "arrival": "11:45",
        "duration": "15h 35m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 345, "seats": 96},
            "3A": {"name": "AC 3 Tier", "fare": 980, "seats": 48},
            "2A": {"name": "AC 2 Tier", "fare": 1420, "seats": 30},
        },
    },
    {
        "number": "17261",
        "name": "Guntur Tirupati Express",
        "route": [
            "Guntur",
            "Narasaraopet",
            "Markapuram Road",
            "Giddalur",
            "Nandyal",
            "Kovelakuntla",
            "Jammalamadugu",
            "Proddatur",
 
            "Yerraguntla Jn",
            "Kadapa",
            "Rajampeta",
            "Nandalur",
            "Renigunta Jn",
            "Tirupati",
        ],
        "departure": "17:35",
        "arrival": "06:20",
        "duration": "12h 45m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 310, "seats": 96},
            "3A": {"name": "AC 3 Tier", "fare": 910, "seats": 48},
            "2A": {"name": "AC 2 Tier", "fare": 1320, "seats": 30},
        },
    },
    {
        "number": "17262",
        "name": "Tirupati Guntur Express",
        "route": [
            "Tirupati",
            "Renigunta Jn",
            "Nandalur",
            "Rajampeta",
            "Kadapa",
            "Yerraguntla Jn",
            "Proddatur",
            "Jammalamadugu",
            "Kovelakuntla",
            "Nandyal",
            "Giddalur",
            "Markapuram Road",
            "Narasaraopet",
            "Guntur",
        ],
        "departure": "18:10",
        "arrival": "07:05",
        "duration": "12h 55m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 310, "seats": 96},
            "3A": {"name": "AC 3 Tier", "fare": 910, "seats": 48},
            "2A": {"name": "AC 2 Tier", "fare": 1320, "seats": 30},
        },
    },
    {
        "number": "12628",
        "name": "Karnataka Superfast",
        "route": ["New Delhi", "Agra", "Bhopal", "Nagpur", "Hyderabad", "Kurnool", "Bengaluru"],
        "departure": "04:55",
        "arrival": "22:15",
        "duration": "17h 20m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 620, "seats": 110},
            "3A": {"name": "AC 3 Tier", "fare": 1680, "seats": 64},
            "2A": {"name": "AC 2 Tier", "fare": 2380, "seats": 36},
        },
    },
    {
        "number": "12603",
        "name": "Hyderabad Chennai Express",
        "route": ["Hyderabad", "Kurnool", "Kadapa", "Renigunta", "Chennai"],
        "departure": "16:45",
        "arrival": "06:20",
        "duration": "13h 35m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 410, "seats": 96},
            "3A": {"name": "AC 3 Tier", "fare": 1120, "seats": 54},
            "2A": {"name": "AC 2 Tier", "fare": 1620, "seats": 32},
        },
    },
    {
        "number": "12007",
        "name": "Chennai Mysuru Shatabdi",
        "route": ["Chennai", "Katpadi", "Bengaluru", "Mandya", "Mysuru"],
        "departure": "06:00",
        "arrival": "13:05",
        "duration": "7h 05m",
        "days": "Mon, Tue, Thu, Fri, Sat, Sun",
        "classes": {
            "CC": {"name": "Chair Car", "fare": 920, "seats": 132},
            "EC": {"name": "Executive Chair", "fare": 1850, "seats": 44},
        },
    },
    {
        "number": "12623",
        "name": "Chennai Trivandrum Mail",
        "route": ["Chennai", "Salem", "Erode", "Coimbatore", "Palakkad", "Ernakulam", "Kollam", "Thiruvananthapuram"],
        "departure": "19:45",
        "arrival": "11:30",
        "duration": "15h 45m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 520, "seats": 104},
            "3A": {"name": "AC 3 Tier", "fare": 1420, "seats": 56},
            "2A": {"name": "AC 2 Tier", "fare": 2050, "seats": 34},
        },
    },
    {
        "number": "16316",
        "name": "Kochuveli Bengaluru Express",
        "route": ["Thiruvananthapuram", "Kollam", "Ernakulam", "Thrissur", "Palakkad", "Coimbatore", "Salem", "Bengaluru"],
        "departure": "12:50",
        "arrival": "08:40",
        "duration": "19h 50m",
        "days": "Wed, Fri, Sun",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 560, "seats": 88},
            "3A": {"name": "AC 3 Tier", "fare": 1510, "seats": 50},
            "2A": {"name": "AC 2 Tier", "fare": 2220, "seats": 28},
        },
    },
    {
        "number": "22637",
        "name": "West Coast Superfast",
        "route": ["Chennai", "Erode", "Coimbatore", "Kozhikode", "Kannur", "Mangaluru"],
        "departure": "13:25",
        "arrival": "05:10",
        "duration": "15h 45m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 500, "seats": 96},
            "3A": {"name": "AC 3 Tier", "fare": 1360, "seats": 48},
            "2A": {"name": "AC 2 Tier", "fare": 1980, "seats": 30},
        },
    },
    {
        "number": "12760",
        "name": "Charminar Express",
        "route": ["Hyderabad", "Kazipet", "Vijayawada", "Ongole", "Nellore", "Chennai"],
        "departure": "18:00",
        "arrival": "08:15",
        "duration": "14h 15m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 390, "seats": 108},
            "3A": {"name": "AC 3 Tier", "fare": 1060, "seats": 54},
            "2A": {"name": "AC 2 Tier", "fare": 1540, "seats": 32},
        },
    },
    {
        "number": "17230",
        "name": "Sabari Express",
        "route": ["Hyderabad", "Kurnool", "Anantapur", "Bengaluru", "Coimbatore", "Ernakulam", "Kollam", "Thiruvananthapuram"],
        "departure": "11:35",
        "arrival": "19:15",
        "duration": "31h 40m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 710, "seats": 112},
            "3A": {"name": "AC 3 Tier", "fare": 1860, "seats": 60},
            "2A": {"name": "AC 2 Tier", "fare": 2710, "seats": 34},
        },
    },
    {
        "number": "12665",
        "name": "Kanniyakumari Express",
        "route": ["Chennai", "Villupuram", "Tiruchirappalli", "Madurai", "Tirunelveli", "Kanniyakumari"],
        "departure": "17:20",
        "arrival": "07:10",
        "duration": "13h 50m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 430, "seats": 102},
            "3A": {"name": "AC 3 Tier", "fare": 1180, "seats": 48},
            "2A": {"name": "AC 2 Tier", "fare": 1710, "seats": 28},
        },
    },
    {
        "number": "20643",
        "name": "Mangaluru Vande Bharat",
        "route": ["Bengaluru", "Mysuru", "Hassan", "Sakleshpur", "Mangaluru"],
        "departure": "05:30",
        "arrival": "14:10",
        "duration": "8h 40m",
        "days": "Mon, Wed, Fri, Sat, Sun",
        "classes": {
            "CC": {"name": "Chair Car", "fare": 1290, "seats": 128},
            "EC": {"name": "Executive Chair", "fare": 2360, "seats": 40},
        },
    },
    {
        "number": "22801",
        "name": "Visakhapatnam Chennai Superfast",
        "route": ["Visakhapatnam", "Rajahmundry", "Vijayawada", "Ongole", "Nellore", "Chennai"],
        "departure": "19:00",
        "arrival": "08:55",
        "duration": "13h 55m",
        "days": "Tue, Thu, Sat",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 470, "seats": 96},
            "3A": {"name": "AC 3 Tier", "fare": 1280, "seats": 52},
            "2A": {"name": "AC 2 Tier", "fare": 1880, "seats": 30},
        },
    },
    {
        "number": "10215",
        "name": "SALAAR EXPRESS",
        "route": [
            "Harohalli",
            "KSR Bengaluru",
            "Yelahanka",
            "Dharmavaram Jn",
            "Gooty",
            "Chilamkur",
            "Malepadu Railway Station",
        ],
        "departure": "06:00",
        "arrival": "14:45",
        "duration": "8h 45m",
        "days": "Daily",
        "classes": {
            "3A": {"name": "AC 3 Tier", "fare": 1, "seats": 72},
            "2A": {"name": "AC 2 Tier", "fare": 1, "seats": 48},
            "1A": {"name": "AC First Class", "fare": 1, "seats": 24},
        },
    },
]

NORTH_ROUTE_TEMPLATES = [
    ("Delhi Amritsar Shatabdi Link", ["New Delhi", "Ambala Cantt", "Ludhiana", "Jalandhar", "Amritsar"]),
    ("Punjab Mail North", ["New Delhi", "Panipat", "Ambala Cantt", "Ludhiana", "Jalandhar", "Amritsar"]),
    ("Himalayan Queen Link", ["Delhi", "Sonipat", "Panipat", "Ambala Cantt", "Chandigarh", "Kalka"]),
    ("Kashmir Valley Connect", ["New Delhi", "Ambala Cantt", "Ludhiana", "Jalandhar", "Pathankot", "Jammu Tawi"]),
    ("Uttar Sampark Sleeper", ["New Delhi", "Ghaziabad", "Meerut", "Muzaffarnagar", "Saharanpur", "Dehradun"]),
    ("Doab Intercity Express", ["Delhi", "Ghaziabad", "Aligarh", "Kanpur", "Prayagraj", "Varanasi"]),
    ("Kashi Vishwanath Link", ["New Delhi", "Ghaziabad", "Moradabad", "Bareilly", "Lucknow", "Varanasi"]),
    ("Awadh Sleeper Express", ["Delhi", "Moradabad", "Bareilly", "Lucknow", "Ayodhya", "Gorakhpur"]),
    ("Poorvanchal North Rider", ["Anand Vihar", "Kanpur", "Prayagraj", "Varanasi", "Buxar", "Patna"]),
    ("Magadh Superfast Link", ["New Delhi", "Aligarh", "Kanpur", "Prayagraj", "Buxar", "Patna", "Gaya"]),
    ("Ganga Yamuna Express", ["Delhi", "Mathura", "Agra", "Gwalior", "Jhansi", "Bhopal"]),
    ("Bundelkhand Sleeper", ["Hazrat Nizamuddin", "Mathura", "Agra", "Gwalior", "Jhansi", "Khajuraho"]),
    ("Rajasthan Desert Link", ["Delhi Sarai Rohilla", "Rewari", "Alwar", "Jaipur", "Ajmer", "Jodhpur"]),
    ("Marudhar Sleeper Express", ["Delhi", "Gurugram", "Rewari", "Jaipur", "Ajmer", "Jodhpur"]),
    ("Shekhawati Passenger", ["Delhi Sarai Rohilla", "Rewari", "Narnaul", "Sikar", "Churu", "Bikaner"]),
    ("Mewar Night Express", ["Hazrat Nizamuddin", "Mathura", "Kota", "Chittorgarh", "Udaipur"]),
    ("Garhwal Express", ["Delhi", "Ghaziabad", "Meerut", "Muzaffarnagar", "Haridwar", "Rishikesh"]),
    ("Kumaon Sleeper Link", ["Old Delhi", "Ghaziabad", "Moradabad", "Rampur", "Rudrapur", "Kathgodam"]),
    ("Shivalik North Express", ["New Delhi", "Panipat", "Ambala Cantt", "Chandigarh", "Una Himachal"]),
    ("Brij Bhoomi Express", ["Delhi", "Faridabad", "Mathura", "Bharatpur", "Jaipur"]),
]

NORTH_TRAIN_SUFFIXES = [
    "Express",
    "Superfast",
    "Mail",
    "Jan Sewa",
    "Intercity",
]


def time_from_minutes(minutes: int) -> str:
    return f"{(minutes // 60) % 24:02d}:{minutes % 60:02d}"


def duration_label(minutes: int) -> str:
    return f"{minutes // 60}h {minutes % 60:02d}m"


def train_platform(train_no: str) -> str:
    return str((sum(int(digit) for digit in train_no if digit.isdigit()) % 8) + 1)


def train_coach_position(train_no: str, class_code: str = "SL") -> str:
    seed = sum(ord(char) for char in f"{train_no}{class_code}")
    if class_code == "SL":
        coach = f"S{(seed % 10) + 1}"
    elif class_code == "3A":
        coach = f"B{(seed % 6) + 1}"
    elif class_code == "2A":
        coach = f"A{(seed % 3) + 1}"
    elif class_code in {"CC", "EC"}:
        coach = f"C{(seed % 8) + 1}"
    else:
        coach = "GS"
    return f"{coach} near platform zone {(seed % 5) + 1}"


def class_coach_prefix(class_code: str) -> str:
    return {
        "SL": "S",
        "3A": "B",
        "2A": "A",
        "1A": "H",
        "CC": "C",
        "EC": "E",
        "2S": "D",
        "UR": "GS",
        "PF": "PF",
    }.get(class_code, "GS")


def class_coach_capacity(class_code: str) -> int:
    return {
        "SL": 72,
        "3A": 64,
        "2A": 48,
        "1A": 24,
        "CC": 78,
        "EC": 56,
        "2S": 108,
        "UR": 120,
    }.get(class_code, 90)


def seat_type_for(class_code: str, seat_number: int) -> str:
    if class_code in {"CC", "EC", "2S"}:
        return ["Window", "Middle", "Aisle"][(seat_number - 1) % 3]
    if class_code == "UR":
        return "General seat"
    if class_code == "PF":
        return "Platform entry"
    return ["LB", "MB", "UB", "SL", "SU", "LB", "MB", "UB"][(seat_number - 1) % 8]


def build_seat_assignment(class_code: str, seat_index: int) -> dict[str, str]:
    if class_code == "PF":
        return {"coach": "Gate", "seat": "Entry", "berth": "Platform entry", "seat_label": "Platform entry"}

    capacity = class_coach_capacity(class_code)
    prefix = class_coach_prefix(class_code)
    coach_number = (seat_index // capacity) + 1
    seat_number = (seat_index % capacity) + 1
    coach = f"{prefix}{coach_number}"
    berth = seat_type_for(class_code, seat_number)
    return {
        "coach": coach,
        "seat": str(seat_number),
        "berth": berth,
        "seat_label": f"{coach}-{seat_number} {berth}",
    }


def get_booked_seat_indices(train_no: str, travel_date: str, class_code: str) -> set[int]:
    booked_indices = set()
    capacity = class_coach_capacity(class_code)
    prefix = class_coach_prefix(class_code)

    for item in read_bookings():
        if (
            item.get("train_no") == train_no
            and item.get("travel_date") == travel_date
            and item.get("class_code") == class_code
        ):
            try:
                passengers = json.loads(item.get("passengers_json", "[]"))
            except json.JSONDecodeError:
                continue

            if not isinstance(passengers, list):
                continue

            for p in passengers:
                if not isinstance(p, dict) or "coach" not in p or "seat" not in p:
                    continue

                coach_str = p.get("coach", "")
                seat_str = p.get("seat", "")

                if not coach_str.startswith(prefix) or not seat_str.isdigit():
                    continue

                try:
                    coach_number = int(coach_str.replace(prefix, ""))
                    seat_number = int(seat_str)

                    seat_index = (coach_number - 1) * capacity + (seat_number - 1)
                    booked_indices.add(seat_index)
                except (ValueError, TypeError):
                    continue
    return booked_indices


def _allot_passenger_seats_sequentially(passengers: list[dict[str, str]], class_code: str, start_index: int = 0) -> list[dict[str, str]]:
    allotted = []
    for offset, passenger in enumerate(passengers):
        passenger_with_seat = dict(passenger)
        passenger_with_seat.update(build_seat_assignment(class_code, start_index + offset))
        allotted.append(passenger_with_seat)
    return allotted


def allot_passenger_seats(passengers: list[dict[str, str]], class_code: str, train_no: str, travel_date: str) -> list[dict[str, str]]:
    train = find_train(train_no)
    if not train or class_code == "UR":
        start_index = booked_count(train_no, travel_date, class_code)
        return _allot_passenger_seats_sequentially(passengers, class_code, start_index)

    total_seats = train["classes"][class_code]["seats"]
    booked_indices = get_booked_seat_indices(train_no, travel_date, class_code)

    allotted_passengers = [dict(p) for p in passengers]
    assigned_indices_this_booking = set()

    pref_map = {
        "lower": "LB", "middle": "MB", "upper": "UB",
        "side lower": "SL", "side upper": "SU",
        "window": "Window", "aisle": "Aisle",
    }

    # 1. Try to fulfill preferences
    for passenger in allotted_passengers:
        preference = passenger.get("preference", "any").lower()
        target_berth = pref_map.get(preference)
        if not target_berth:
            continue

        for i in range(total_seats):
            if i in booked_indices or i in assigned_indices_this_booking:
                continue

            capacity = class_coach_capacity(class_code)
            seat_number = (i % capacity) + 1
            if seat_type_for(class_code, seat_number) == target_berth:
                passenger.update(build_seat_assignment(class_code, i))
                assigned_indices_this_booking.add(i)
                break

    # 2. Seat the remaining passengers
    current_seat_index = 0
    for passenger in allotted_passengers:
        if "seat" in passenger:
            continue
        while current_seat_index < total_seats:
            if current_seat_index not in booked_indices and current_seat_index not in assigned_indices_this_booking:
                passenger.update(build_seat_assignment(class_code, current_seat_index))
                assigned_indices_this_booking.add(current_seat_index)
                current_seat_index += 1
                break
            current_seat_index += 1
    return allotted_passengers


def seat_start_index_for_booking(booking: dict[str, str]) -> int:
    if booking.get("class_code") == "PF":
        return 0

    train_no = booking.get("train_no", "")
    travel_date = booking.get("travel_date", "")
    class_code = booking.get("class_code", "")
    pnr = booking.get("pnr", "")
    if not train_no or not travel_date or not class_code:
        return 0

    count = 0
    for item in read_bookings():
        if item.get("pnr") == pnr:
            break
        if (
            item.get("train_no") == train_no
            and item.get("travel_date") == travel_date
            and item.get("class_code") == class_code
        ):
            count += int(item.get("passenger_count") or 0)
    return count


def public_passengers_for_booking(booking: dict[str, str]) -> list[dict[str, str]]:
    try:
        passengers = json.loads(booking.get("passengers_json", "[]"))
    except json.JSONDecodeError:
        passengers = []

    if not isinstance(passengers, list):
        return []

    cleaned = [dict(item) for item in passengers if isinstance(item, dict)]
    if not cleaned:
        return []

    if all(passenger.get("seat_label") for passenger in cleaned):
        return cleaned

    class_code = booking.get("class_code") or "UR"
    return _allot_passenger_seats_sequentially(cleaned, class_code, seat_start_index_for_booking(booking))


def discounted_fare(amount: int | float) -> int:
    return max(1, math.ceil(float(amount) * TICKET_DISCOUNT_MULTIPLIER))


def masked_aadhaar(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    return f"XXXX XXXX {digits[-4:]}"


def generate_north_indian_trains() -> list[dict[str, object]]:
    trains = []
    for index in range(100):
        template_name, route = NORTH_ROUTE_TEMPLATES[index % len(NORTH_ROUTE_TEMPLATES)]
        suffix = NORTH_TRAIN_SUFFIXES[index % len(NORTH_TRAIN_SUFFIXES)]
        number = str(14001 + index)
        departure_minutes = (300 + (index * 37)) % 1440
        travel_minutes = 360 + (len(route) * 42) + ((index % 7) * 23)
        sleeper_fare = 260 + (len(route) * 45) + ((index % 9) * 35)
        trains.append(
            {
                "number": number,
                "name": f"{template_name} {suffix}",
                "route": route,
                "departure": time_from_minutes(departure_minutes),
                "arrival": time_from_minutes(departure_minutes + travel_minutes),
                "duration": duration_label(travel_minutes),
                "days": ["Daily", "Mon, Wed, Fri", "Tue, Thu, Sat", "Wed, Fri, Sun"][index % 4],
                "classes": {
                    "SL": {"name": "Sleeper", "fare": sleeper_fare, "seats": 72 + ((index % 5) * 8)},
                    "3A": {"name": "AC 3 Tier", "fare": sleeper_fare + 740, "seats": 40 + ((index % 4) * 4)},
                    "2A": {"name": "AC 2 Tier", "fare": sleeper_fare + 1180, "seats": 24 + ((index % 3) * 4)},
                },
            }
        )
    return trains


AP_TELANGANA_TRAINS = [
    {
        "number": "12727",
        "name": "Godavari Express",
        "route": ["Hyderabad", "Secunderabad", "Warangal", "Khammam", "Vijayawada", "Eluru", "Rajahmundry", "Samalkot", "Visakhapatnam"],
        "departure": "17:05",
        "arrival": "05:30",
        "duration": "12h 25m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 360, "seats": 110},
            "3A": {"name": "AC 3 Tier", "fare": 980, "seats": 64},
            "2A": {"name": "AC 2 Tier", "fare": 1420, "seats": 42},
        },
    },
    {
        "number": "12728",
        "name": "Godavari Express",
        "route": ["Visakhapatnam", "Samalkot", "Rajahmundry", "Eluru", "Vijayawada", "Khammam", "Warangal", "Secunderabad", "Hyderabad"],
        "departure": "17:20",
        "arrival": "06:15",
        "duration": "12h 55m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 360, "seats": 110},
            "3A": {"name": "AC 3 Tier", "fare": 980, "seats": 64},
            "2A": {"name": "AC 2 Tier", "fare": 1420, "seats": 42},
        },
    },
    {
        "number": "17405",
        "name": "Krishna Express",
        "route": ["Tirupati", "Renigunta", "Gudur", "Nellore", "Ongole", "Tenali", "Vijayawada", "Khammam", "Warangal", "Secunderabad", "Nizamabad", "Adilabad"],
        "departure": "05:45",
        "arrival": "06:15",
        "duration": "24h 30m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 430, "seats": 108},
            "3A": {"name": "AC 3 Tier", "fare": 1180, "seats": 54},
            "CC": {"name": "Chair Car", "fare": 720, "seats": 72},
        },
    },
    {
        "number": "12733",
        "name": "Narayanadri Express",
        "route": ["Tirupati", "Renigunta", "Gudur", "Nellore", "Ongole", "Tenali", "Guntur", "Nalgonda", "Secunderabad", "Begumpet", "Lingampalli"],
        "departure": "18:25",
        "arrival": "07:10",
        "duration": "12h 45m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 350, "seats": 96},
            "3A": {"name": "AC 3 Tier", "fare": 940, "seats": 54},
            "2A": {"name": "AC 2 Tier", "fare": 1360, "seats": 32},
        },
    },
    {
        "number": "12734",
        "name": "Narayanadri Express",
        "route": ["Lingampalli", "Begumpet", "Secunderabad", "Nalgonda", "Guntur", "Tenali", "Ongole", "Nellore", "Gudur", "Renigunta", "Tirupati"],
        "departure": "17:30",
        "arrival": "06:00",
        "duration": "12h 30m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 350, "seats": 96},
            "3A": {"name": "AC 3 Tier", "fare": 940, "seats": 54},
            "2A": {"name": "AC 2 Tier", "fare": 1360, "seats": 32},
        },
    },
    {
        "number": "12717",
        "name": "Ratnachal Express",
        "route": ["Vijayawada", "Eluru", "Tadepalligudem", "Rajahmundry", "Samalkot", "Tuni", "Anakapalle", "Duvvada", "Visakhapatnam"],
        "departure": "06:15",
        "arrival": "12:30",
        "duration": "6h 15m",
        "days": "Daily",
        "classes": {
            "CC": {"name": "Chair Car", "fare": 520, "seats": 96},
            "2S": {"name": "Second Sitting", "fare": 180, "seats": 120},
        },
    },
    {
        "number": "20833",
        "name": "Visakhapatnam Secunderabad Vande Bharat",
        "route": ["Visakhapatnam", "Rajahmundry", "Vijayawada", "Khammam", "Warangal", "Secunderabad"],
        "departure": "05:45",
        "arrival": "14:15",
        "duration": "8h 30m",
        "days": "Mon, Tue, Wed, Fri, Sat, Sun",
        "classes": {
            "CC": {"name": "Chair Car", "fare": 1440, "seats": 220},
            "EC": {"name": "Executive Chair", "fare": 2670, "seats": 52},
        },
    },
    {
        "number": "20834",
        "name": "Secunderabad Visakhapatnam Vande Bharat",
        "route": ["Secunderabad", "Warangal", "Khammam", "Vijayawada", "Rajahmundry", "Visakhapatnam"],
        "departure": "15:00",
        "arrival": "23:30",
        "duration": "8h 30m",
        "days": "Mon, Tue, Wed, Fri, Sat, Sun",
        "classes": {
            "CC": {"name": "Chair Car", "fare": 1440, "seats": 220},
            "EC": {"name": "Executive Chair", "fare": 2670, "seats": 52},
        },
    },
    {
        "number": "12713",
        "name": "Satavahana Express",
        "route": ["Vijayawada", "Madhira", "Khammam", "Dornakal", "Mahbubabad", "Warangal", "Kazipet", "Secunderabad"],
        "departure": "06:25",
        "arrival": "12:35",
        "duration": "6h 10m",
        "days": "Daily",
        "classes": {
            "CC": {"name": "Chair Car", "fare": 460, "seats": 96},
            "2S": {"name": "Second Sitting", "fare": 170, "seats": 140},
        },
    },
    {
        "number": "12714",
        "name": "Satavahana Express",
        "route": ["Secunderabad", "Kazipet", "Warangal", "Mahbubabad", "Dornakal", "Khammam", "Madhira", "Vijayawada"],
        "departure": "16:15",
        "arrival": "22:20",
        "duration": "6h 05m",
        "days": "Daily",
        "classes": {
            "CC": {"name": "Chair Car", "fare": 460, "seats": 96},
            "2S": {"name": "Second Sitting", "fare": 170, "seats": 140},
        },
    },
    {
        "number": "17201",
        "name": "Golconda Express",
        "route": ["Guntur", "Vijayawada", "Madhira", "Khammam", "Dornakal", "Mahbubabad", "Warangal", "Kazipet", "Secunderabad"],
        "departure": "05:45",
        "arrival": "13:45",
        "duration": "8h 00m",
        "days": "Daily",
        "classes": {
            "CC": {"name": "Chair Car", "fare": 520, "seats": 88},
            "2S": {"name": "Second Sitting", "fare": 190, "seats": 132},
            "SL": {"name": "Sleeper", "fare": 310, "seats": 72},
        },
    },
    {
        "number": "17202",
        "name": "Golconda Express",
        "route": ["Secunderabad", "Kazipet", "Warangal", "Mahbubabad", "Dornakal", "Khammam", "Madhira", "Vijayawada", "Guntur"],
        "departure": "12:30",
        "arrival": "20:40",
        "duration": "8h 10m",
        "days": "Daily",
        "classes": {
            "CC": {"name": "Chair Car", "fare": 520, "seats": 88},
            "2S": {"name": "Second Sitting", "fare": 190, "seats": 132},
            "SL": {"name": "Sleeper", "fare": 310, "seats": 72},
        },
    },
    {
        "number": "17015",
        "name": "Visakha Express",
        "route": ["Bhubaneswar", "Brahmapur", "Srikakulam Road", "Vizianagaram", "Visakhapatnam", "Samalkot", "Rajahmundry", "Vijayawada", "Khammam", "Warangal", "Secunderabad"],
        "departure": "08:45",
        "arrival": "07:30",
        "duration": "22h 45m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 560, "seats": 104},
            "3A": {"name": "AC 3 Tier", "fare": 1520, "seats": 56},
            "2A": {"name": "AC 2 Tier", "fare": 2210, "seats": 32},
        },
    },
    {
        "number": "17016",
        "name": "Visakha Express",
        "route": ["Secunderabad", "Warangal", "Khammam", "Vijayawada", "Rajahmundry", "Samalkot", "Visakhapatnam", "Vizianagaram", "Srikakulam Road", "Brahmapur", "Bhubaneswar"],
        "departure": "16:50",
        "arrival": "15:25",
        "duration": "22h 35m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 560, "seats": 104},
            "3A": {"name": "AC 3 Tier", "fare": 1520, "seats": 56},
            "2A": {"name": "AC 2 Tier", "fare": 2210, "seats": 32},
        },
    },
    {
        "number": "12703",
        "name": "Falaknuma Express",
        "route": ["Howrah", "Kharagpur", "Bhubaneswar", "Brahmapur", "Vizianagaram", "Visakhapatnam", "Rajahmundry", "Vijayawada", "Khammam", "Warangal", "Secunderabad"],
        "departure": "07:25",
        "arrival": "09:20",
        "duration": "25h 55m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 640, "seats": 112},
            "3A": {"name": "AC 3 Tier", "fare": 1720, "seats": 64},
            "2A": {"name": "AC 2 Tier", "fare": 2510, "seats": 36},
        },
    },
    {
        "number": "12704",
        "name": "Falaknuma Express",
        "route": ["Secunderabad", "Warangal", "Khammam", "Vijayawada", "Rajahmundry", "Visakhapatnam", "Vizianagaram", "Brahmapur", "Bhubaneswar", "Kharagpur", "Howrah"],
        "departure": "15:55",
        "arrival": "17:40",
        "duration": "25h 45m",
        "days": "Daily",
        "classes": {
            "SL": {"name": "Sleeper", "fare": 640, "seats": 112},
            "3A": {"name": "AC 3 Tier", "fare": 1720, "seats": 64},
            "2A": {"name": "AC 2 Tier", "fare": 2510, "seats": 36},
        },
    },
]


HTML_LAYOUT = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} - RailSwift</title>
  <style>
    :root {
      color-scheme: light;
      --ink: #132238;
      --muted: #62738a;
      --line: #d8e5f1;
      --panel: #ffffff;
      --soft: #f0f7ff;
      --brand: #4f46e5;
      --brand-dark: #4338ca;
      --accent: #0f9f8e;
      --sun: #f59e0b;
      --rose: #e11d48;
      --violet: #7c3aed;
      --danger: #b91c1c;
      --ok: #047857;
      --shadow: 0 18px 48px rgba(19, 34, 56, 0.14);
      --glow: 0 16px 40px rgba(79, 70, 229, 0.18);
    }

    * {
      box-sizing: border-box;
    }

    body {
      margin: 0;
      font-family: Arial, Helvetica, sans-serif;
      color: var(--ink);
      background:
        linear-gradient(120deg, rgba(255,255,255,0.74), rgba(255,255,255,0.2)),
        linear-gradient(135deg, #e9f4ff 0%, #fff7df 34%, #eefdf9 68%, #f4efff 100%);
      min-height: 100vh;
    }

    @keyframes pageFadeIn {
      from {
        opacity: 0;
      }
      to {
        opacity: 1;
      }
    }

    @keyframes slideDown {
      from {
        opacity: 0;
        transform: translateY(-12px);
      }
      to {
        opacity: 1;
        transform: translateY(0);
      }
    }

    @keyframes riseIn {
      from {
        opacity: 0;
        transform: translateY(16px);
      }
      to {
        opacity: 1;
        transform: translateY(0);
      }
    }

    @keyframes logoFloat {
      0%, 100% {
        transform: translateY(0);
      }
      50% {
        transform: translateY(-2px);
      }
    }

    @keyframes logoSpark {
      0%, 100% {
        opacity: 0.78;
        transform: translateX(0);
      }
      50% {
        opacity: 1;
        transform: translateX(4px);
      }
    }

    @keyframes trainCruise {
      0%, 100% {
        transform: translateX(0);
      }
      50% {
        transform: translateX(-22px);
      }
    }

    @keyframes railLineMove {
      from {
        background-position: 0 0;
      }
      to {
        background-position: 64px 0;
      }
    }

    @keyframes stationPulse {
      0%, 100% {
        box-shadow: 0 0 0 4px rgba(79, 70, 229, 0.1);
      }
      50% {
        box-shadow: 0 0 0 8px rgba(79, 70, 229, 0.18);
      }
    }

    button,
    input,
    select,
    textarea {
      font: inherit;
    }

    .topbar {
      position: sticky;
      top: 0;
      z-index: 10;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 20px;
      padding: 14px clamp(16px, 4vw, 48px);
      background: rgba(255, 255, 255, 0.92);
      border-bottom: 1px solid var(--line);
      backdrop-filter: blur(12px);
      box-shadow: 0 8px 26px rgba(19, 34, 56, 0.06);
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 11px;
      font-weight: 800;
      color: var(--ink);
      text-decoration: none;
    }

    .brand-mark {
      position: relative;
      display: grid;
      width: 38px;
      height: 38px;
      place-items: center;
      border-radius: 8px;
      color: white;
      background:
        linear-gradient(145deg, rgba(255, 255, 255, 0.2), transparent 45%),
        linear-gradient(145deg, var(--brand-dark), var(--brand) 46%, var(--accent));
      box-shadow: 0 8px 18px rgba(79, 70, 229, 0.22);
      overflow: hidden;
    }

    .brand-mark svg {
      position: relative;
      z-index: 1;
      width: 30px;
      height: 30px;
      filter: drop-shadow(0 2px 3px rgba(15, 23, 42, 0.2));
    }

    .brand-mark .logo-spark {
      transform-origin: center;
    }

    .brand-name {
      display: grid;
      gap: 1px;
      line-height: 1;
    }

    .brand-name strong {
      font-size: 16px;
    }

    .brand-name span {
      color: var(--muted);
      font-size: 11px;
      font-weight: 800;
    }

    .topbar nav {
      display: flex;
      align-items: center;
      gap: 18px;
      font-size: 14px;
    }

    .topbar nav a {
      color: var(--muted);
      text-decoration: none;
      font-weight: 700;
      border-bottom: 2px solid transparent;
      padding-bottom: 3px;
    }

    .topbar nav a:hover {
      color: var(--brand-dark);
      border-color: var(--sun);
    }

    .app-shell {
      width: min(1180px, calc(100% - 32px));
      margin: 24px auto 42px;
    }

    .rail-visual {
      overflow: hidden;
      position: relative;
      min-height: 210px;
      padding: clamp(22px, 5vw, 44px);
      color: white;
      background:
        linear-gradient(120deg, #1e293b, rgba(79, 70, 229, 0.82), rgba(15, 159, 142, 0.78)),
        repeating-linear-gradient(90deg, transparent 0 28px, rgba(255,255,255,0.16) 28px 30px),
        linear-gradient(135deg, #111827, var(--brand) 54%, var(--accent));
      border-radius: 8px;
      box-shadow: var(--shadow);
    }

    .rail-visual::before {
      content: "";
      position: absolute;
      right: -90px;
      bottom: 24px;
      width: 520px;
      height: 92px;
      background:
        radial-gradient(circle at 92px 78px, #111827 0 13px, transparent 14px),
        radial-gradient(circle at 306px 78px, #111827 0 13px, transparent 14px),
        linear-gradient(#ffffff 0 0) 72px 24px / 54px 28px no-repeat,
        linear-gradient(#ffffff 0 0) 148px 24px / 54px 28px no-repeat,
        linear-gradient(#ffffff 0 0) 224px 24px / 54px 28px no-repeat,
        linear-gradient(#ffffff 0 0) 300px 24px / 54px 28px no-repeat,
        linear-gradient(90deg, #f8fafc, #cbd5e1 68%, #fbbf24);
      border-radius: 46px 12px 12px 46px;
      opacity: 0.88;
    }

    .rail-visual::after {
      content: "";
      position: absolute;
      left: 0;
      right: 0;
      bottom: 28px;
      height: 5px;
      background: repeating-linear-gradient(90deg, rgba(255,255,255,0.45) 0 46px, transparent 46px 64px);
      opacity: 0.7;
    }

    .rail-copy {
      position: relative;
      max-width: 600px;
      z-index: 1;
    }

    .rail-copy h1 {
      margin: 0 0 10px;
      font-size: clamp(32px, 6vw, 58px);
      line-height: 1;
      letter-spacing: 0;
    }

    .rail-copy p {
      max-width: 52ch;
      margin: 0;
      color: rgba(255, 255, 255, 0.86);
      font-size: 17px;
      line-height: 1.55;
    }

    .journey-stats {
      position: relative;
      z-index: 1;
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 10px;
      max-width: 660px;
      margin-top: 24px;
    }

    .journey-stat {
      min-height: 74px;
      padding: 13px 14px;
      border: 1px solid rgba(255, 255, 255, 0.28);
      border-radius: 8px;
      background: rgba(255, 255, 255, 0.15);
      backdrop-filter: blur(8px);
    }

    .journey-stat strong {
      display: block;
      font-size: 24px;
      line-height: 1;
    }

    .journey-stat span {
      display: block;
      margin-top: 6px;
      color: rgba(255, 255, 255, 0.84);
      font-size: 13px;
      font-weight: 700;
    }

    .panel {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: var(--shadow);
    }

    .search-panel {
      margin-top: -28px;
      position: relative;
      z-index: 2;
      padding: 20px;
      background:
        linear-gradient(90deg, rgba(255, 255, 255, 0.96), rgba(240, 253, 249, 0.96)),
        var(--panel);
    }

    .grid {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 14px;
      align-items: end;
    }

    label {
      display: grid;
      gap: 7px;
      color: var(--muted);
      font-size: 13px;
      font-weight: 800;
    }

    input,
    select,
    textarea {
      width: 100%;
      min-height: 44px;
      padding: 10px 12px;
      color: var(--ink);
      background: #ffffff;
      border: 1px solid #cbd5e1;
      border-radius: 8px;
      outline: none;
      transition: border-color 0.16s ease, box-shadow 0.16s ease, transform 0.16s ease;
    }

    textarea {
      resize: vertical;
      line-height: 1.4;
    }

    input:focus,
    select:focus,
    textarea:focus {
      border-color: var(--brand);
      box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.16);
    }

    .btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-height: 44px;
      padding: 10px 16px;
      border: 0;
      border-radius: 8px;
      color: white;
      background: linear-gradient(135deg, var(--brand), var(--violet));
      font-weight: 800;
      cursor: pointer;
      box-shadow: var(--glow);
      text-decoration: none;
      transition: transform 0.16s ease, box-shadow 0.16s ease, background 0.16s ease;
    }

    .btn:hover {
      background: linear-gradient(135deg, var(--brand-dark), #6d28d9);
      transform: translateY(-1px);
    }

    .btn:active,
    .class-pill:active,
    .ticket-tab:active,
    .payment-tab:active {
      transform: translateY(1px);
    }

    .btn.secondary {
      color: #075985;
      background: linear-gradient(135deg, #dbeafe, #ccfbf1);
      box-shadow: none;
    }

    .ticket-tabs {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 8px;
      padding: 4px;
      background: var(--soft);
      border: 1px solid var(--line);
      border-radius: 8px;
    }

    .ticket-tab {
      min-height: 40px;
      padding: 8px;
      color: var(--muted);
      background: transparent;
      border: 0;
      border-radius: 8px;
      font-weight: 800;
      cursor: pointer;
    }

    .ticket-tab.active {
      color: white;
      background: linear-gradient(135deg, var(--brand), var(--accent));
      box-shadow: 0 8px 18px rgba(79, 70, 229, 0.22);
    }

    .side-section {
      margin-bottom: 16px;
      padding-bottom: 16px;
      border-bottom: 1px solid var(--line);
    }

    .side-section h2 {
      margin: 0 0 12px;
      font-size: 22px;
    }

    .account-card,
    .history-card {
      display: grid;
      gap: 6px;
      padding: 12px;
      background: var(--soft);
      border: 1px solid var(--line);
      border-radius: 8px;
      font-size: 14px;
    }

    .account-card strong,
    .history-card strong {
      color: var(--ink);
    }

    .account-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 6px;
    }

    .captcha-code {
      display: grid;
      min-height: 44px;
      place-items: center;
      padding: 10px 12px;
      color: #7c2d12;
      background: #fff7ed;
      border: 1px solid #fed7aa;
      border-radius: 8px;
      font-size: 18px;
      font-weight: 900;
    }

    .payment-tabs {
      display: grid;
      grid-template-columns: repeat(5, 1fr);
      gap: 6px;
      padding: 4px;
      background: var(--soft);
      border: 1px solid var(--line);
      border-radius: 8px;
    }

    .payment-tab {
      min-height: 38px;
      padding: 7px;
      color: var(--muted);
      background: transparent;
      border: 0;
      border-radius: 8px;
      font-size: 12px;
      font-weight: 800;
      cursor: pointer;
      transition: color 0.16s ease, background 0.16s ease, transform 0.16s ease;
    }

    .payment-tab.active {
      color: white;
      background: linear-gradient(135deg, var(--accent), var(--sun));
    }

    .payment-note {
      margin: 0;
      padding: 10px 12px;
      color: #075985;
      background: #e0f2fe;
      border: 1px solid #bae6fd;
      border-radius: 8px;
      font-size: 13px;
      font-weight: 800;
      line-height: 1.4;
    }

    .food-panel {
      margin-top: 18px;
      padding: 18px;
    }

    .food-grid {
      display: grid;
      grid-template-columns: minmax(0, 0.85fr) minmax(0, 1.15fr);
      gap: 16px;
      align-items: start;
    }

    .food-menu {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
    }

    .food-card {
      display: grid;
      gap: 8px;
      padding: 12px;
      background: linear-gradient(180deg, #ffffff, #f0fdf9);
      border: 1px solid var(--line);
      border-radius: 8px;
      transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease;
    }

    .food-card:hover {
      border-color: rgba(15, 159, 142, 0.52);
      box-shadow: 0 12px 28px rgba(19, 34, 56, 0.1);
      transform: translateY(-2px);
    }

    .food-card strong {
      font-size: 15px;
    }

    .food-card p {
      margin: 0;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.4;
    }

    .qty-control {
      display: grid;
      grid-template-columns: 36px 1fr 36px;
      gap: 6px;
      align-items: center;
    }

    .qty-control button {
      min-height: 36px;
      border: 0;
      border-radius: 8px;
      color: var(--brand);
      background: #dbeafe;
      font-weight: 800;
      cursor: pointer;
    }

    .qty-control input {
      min-height: 36px;
      padding: 6px;
      text-align: center;
    }

    .history-list {
      display: grid;
      gap: 10px;
      margin-top: 10px;
    }

    .hidden {
      display: none !important;
    }

    .site-footer {
      margin: 18px auto 0;
      max-width: 1180px;
      padding: 18px 20px 28px;
      color: var(--muted);
      text-align: center;
      font-size: 13px;
      font-weight: 800;
    }

    .btn:disabled {
      cursor: not-allowed;
      opacity: 0.62;
    }

    .content-grid {
      display: grid;
      grid-template-columns: minmax(0, 1.5fr) minmax(320px, 0.8fr);
      gap: 18px;
      margin-top: 18px;
      align-items: start;
    }

    .section-head {
      display: flex;
      justify-content: space-between;
      gap: 14px;
      align-items: end;
      margin: 26px 0 12px;
    }

    .section-head h2,
    .section-head h3 {
      margin: 0;
      font-size: 22px;
    }

    .section-head span {
      color: var(--muted);
      font-size: 14px;
    }

    .train-list {
      display: grid;
      gap: 14px;
    }

    .train-card {
      padding: 16px;
      position: relative;
      overflow: hidden;
      transition: transform 0.16s ease, box-shadow 0.16s ease;
    }

    .train-card::before {
      content: "";
      position: absolute;
      inset: 0 auto 0 0;
      width: 5px;
      background: linear-gradient(180deg, var(--brand), var(--accent), var(--sun));
    }

    .train-card:hover {
      transform: translateY(-2px);
      box-shadow: 0 20px 52px rgba(19, 34, 56, 0.16);
    }

    .train-top {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      align-items: start;
    }

    .train-top h3 {
      margin: 0 0 4px;
      font-size: 20px;
      color: #0f294f;
    }

    .train-number {
      color: var(--muted);
      font-weight: 800;
      font-size: 13px;
    }

    .tag {
      display: inline-flex;
      align-items: center;
      min-height: 28px;
      padding: 4px 9px;
      border-radius: 8px;
      color: #8a3d03;
      background: linear-gradient(135deg, #fff7db, #ffedd5);
      font-weight: 800;
      font-size: 12px;
      white-space: nowrap;
    }

    .train-meta {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px;
      margin: 12px 0;
    }

    .meta-chip {
      padding: 9px;
      color: var(--muted);
      background: linear-gradient(180deg, #ffffff, #f5f9ff);
      border: 1px solid var(--line);
      border-radius: 8px;
      font-size: 12px;
      font-weight: 800;
    }

    .meta-chip strong {
      display: block;
      margin-top: 2px;
      color: var(--ink);
      font-size: 13px;
    }

    .route {
      display: grid;
      grid-template-columns: 92px 1fr 92px;
      gap: 12px;
      align-items: center;
      margin: 18px 0;
    }

    .time strong {
      display: block;
      font-size: 24px;
    }

    .time span,
    .duration {
      color: var(--muted);
      font-size: 13px;
      font-weight: 700;
    }

    .track {
      height: 3px;
      background: linear-gradient(90deg, var(--brand), var(--accent), var(--sun));
      position: relative;
    }

    .track::before,
    .track::after {
      content: "";
      position: absolute;
      top: 50%;
      width: 12px;
      height: 12px;
      border: 3px solid var(--brand);
      background: white;
      border-radius: 999px;
      transform: translateY(-50%);
      box-shadow: 0 0 0 4px rgba(79, 70, 229, 0.1);
    }

    .track::before {
      left: 0;
    }

    .track::after {
      right: 0;
    }

    .class-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }

    .class-pill {
      display: inline-flex;
      gap: 8px;
      align-items: center;
      padding: 8px 10px;
      color: #1f2937;
      background: #f8fbff;
      border: 1px solid var(--line);
      border-radius: 8px;
      font-size: 13px;
      font-weight: 800;
      cursor: pointer;
      transition: border-color 0.16s ease, transform 0.16s ease, background 0.16s ease;
    }

    .class-pill:hover {
      border-color: var(--accent);
      background: #ecfdf5;
      transform: translateY(-1px);
    }

    .class-pill span {
      color: var(--ok);
    }

    .class-pill.unreserved {
      border-color: #fbbf24;
      background: #fffbeb;
    }

    .class-pill.tatkal {
      border-color: #f97316;
      background: #fff7ed;
    }

    .book-panel {
      position: sticky;
      top: 84px;
      padding: 18px;
    }

    .book-panel h2 {
      margin: 0 0 12px;
      font-size: 22px;
    }

    .form-grid {
      display: grid;
      gap: 12px;
    }

    .two-col {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
    }

    .passengers {
      display: grid;
      gap: 10px;
    }

    .passenger-row {
      display: grid;
      grid-template-columns: 1fr 78px 110px 120px;
      gap: 8px;
    }

    .fare-box {
      display: flex;
      justify-content: space-between;
      gap: 14px;
      align-items: center;
      padding: 12px;
      background: linear-gradient(135deg, #eef6ff, #ecfdf5);
      border-radius: 8px;
      font-weight: 800;
    }

    .tracking-panel {
      margin-top: 18px;
      padding: 18px;
      background:
        linear-gradient(135deg, rgba(255,255,255,0.96), rgba(255,251,235,0.96)),
        var(--panel);
    }

    .tracking-panel h2 {
      margin: 0 0 12px;
      font-size: 22px;
    }

    .tracking-row {
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 10px;
    }

    .tracking-output {
      margin-top: 12px;
    }

    .live-card {
      display: grid;
      gap: 10px;
      padding: 14px;
      background: linear-gradient(180deg, #f8fbff, #f0fdf9);
      border: 1px solid var(--line);
      border-radius: 8px;
    }

    .live-grid {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 8px;
    }

    .progress-track {
      height: 8px;
      background: #d7e8fb;
      border-radius: 999px;
      overflow: hidden;
    }

    .progress-fill {
      height: 100%;
      background: linear-gradient(90deg, var(--ok), var(--sun));
    }

    .status {
      min-height: 22px;
      margin: 0;
      color: var(--muted);
      font-size: 14px;
      font-weight: 700;
    }

    .status.error {
      color: var(--danger);
    }

    .status.ok {
      color: var(--ok);
    }

    .lookup {
      margin-top: 16px;
      padding-top: 16px;
      border-top: 1px solid var(--line);
    }

    .lookup-row {
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 8px;
    }

    .ticket {
      margin-top: 14px;
      padding: 14px;
      border: 1px dashed var(--brand);
      border-radius: 8px;
      background: linear-gradient(180deg, #eff6ff, #ecfdf5);
      box-shadow: 0 14px 32px rgba(79, 70, 229, 0.1);
    }

    .ticket strong {
      display: block;
      margin-bottom: 4px;
      font-size: 18px;
    }

    .ticket p {
      margin: 6px 0;
      color: var(--muted);
      font-size: 14px;
      line-height: 1.45;
    }

    .ticket-seats {
      display: grid;
      gap: 8px;
      margin-top: 12px;
    }

    .seat-row {
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(150px, auto);
      gap: 8px;
      align-items: center;
      padding: 10px 12px;
      color: var(--ink);
      background: rgba(255, 255, 255, 0.78);
      border: 1px solid var(--line);
      border-radius: 8px;
      font-size: 14px;
    }

    .seat-row strong {
      min-width: 0;
      margin: 0;
      overflow-wrap: anywhere;
      font-size: 14px;
    }

    .seat-row span {
      color: var(--muted);
      font-weight: 800;
    }

    .seat-detail {
      display: grid;
      gap: 2px;
      justify-items: end;
      text-align: right;
    }

    .seat-detail em {
      color: var(--ink);
      font-style: normal;
      font-weight: 900;
    }

    .ticket-link {
      display: grid;
      gap: 6px;
      margin-top: 12px;
      padding: 10px 12px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: rgba(255, 255, 255, 0.86);
    }

    .ticket-link span {
      color: var(--muted);
      font-size: 12px;
      font-weight: 900;
      text-transform: uppercase;
    }

    .ticket-link a {
      color: var(--brand-dark);
      font-size: 14px;
      font-weight: 800;
      overflow-wrap: anywhere;
      text-decoration: underline;
    }

    .ticket-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 12px;
    }

    .empty {
      padding: 22px;
      color: var(--muted);
      text-align: center;
    }

    @media (max-width: 900px) {
      .grid,
      .content-grid,
      .food-grid {
        grid-template-columns: 1fr;
      }

      .book-panel {
        position: static;
      }

      .rail-visual::before {
        opacity: 0.32;
      }

      .journey-stats {
        grid-template-columns: 1fr;
        max-width: 420px;
      }
    }

    @media (max-width: 620px) {
      .topbar {
        align-items: flex-start;
        flex-direction: column;
      }

      .topbar nav {
        width: 100%;
        justify-content: space-between;
        overflow-x: auto;
      }

      .route,
      .two-col,
      .passenger-row,
      .lookup-row,
      .tracking-row,
      .train-meta,
      .live-grid,
      .food-menu,
      .ticket-tabs,
      .payment-tabs {
        grid-template-columns: 1fr;
      }

      .seat-row {
        grid-template-columns: 1fr;
      }

      .seat-detail {
        justify-items: start;
        text-align: left;
      }

      .ticket-actions .btn {
        width: 100%;
      }

      .brand {
        min-width: max-content;
      }

      .brand-name span {
        display: none;
      }

      .class-row {
        display: grid;
        grid-template-columns: 1fr;
      }

      .track {
        min-height: 32px;
        width: 3px;
        height: 42px;
        margin-left: 8px;
      }

      .track::after {
        left: 0;
        right: auto;
        top: auto;
        bottom: 0;
      }
    }

    @media print {
      body * {
        visibility: hidden;
      }

      .ticket,
      .ticket * {
        visibility: visible;
      }

      .ticket {
        position: absolute;
        inset: 24px auto auto 24px;
        width: calc(100% - 48px);
        color: #000;
        border: 2px solid #000;
        background: #fff;
        box-shadow: none;
      }

      .ticket-actions {
        display: none;
      }
    }

    @media (prefers-reduced-motion: no-preference) {
      body {
        animation: pageFadeIn 0.38s ease-out both;
      }

      .topbar {
        animation: slideDown 0.42s ease-out both;
      }

      .brand-mark {
        animation: logoFloat 3.2s ease-in-out infinite;
      }

      .brand-mark .logo-spark {
        animation: logoSpark 2.4s ease-in-out infinite;
      }

      .rail-copy,
      .journey-stat,
      .panel,
      .tracking-panel,
      .food-panel,
      .ticket {
        animation: riseIn 0.5s ease-out both;
      }

      .journey-stat:nth-child(2) {
        animation-delay: 0.08s;
      }

      .journey-stat:nth-child(3) {
        animation-delay: 0.16s;
      }

      .rail-visual::before {
        animation: trainCruise 7s ease-in-out infinite;
      }

      .rail-visual::after {
        animation: railLineMove 3.2s linear infinite;
      }

      .track::before,
      .track::after {
        animation: stationPulse 2.8s ease-in-out infinite;
      }

      .track::after {
        animation-delay: 0.45s;
      }
    }
  </style>
</head>
<body>
  <header class="topbar">
    <a class="brand" href="/">
      <span class="brand-mark" aria-hidden="true">
        <svg viewBox="0 0 48 48" role="img" focusable="false">
          <path d="M13 10h19c4.4 0 8 3.6 8 8v14.5c0 3-2.5 5.5-5.5 5.5h-21A5.5 5.5 0 0 1 8 32.5V15c0-2.8 2.2-5 5-5Z" fill="#ffffff"/>
          <path d="M14 16h10v9H14v-9Zm14 0h6.5c1.4 0 2.5 1.1 2.5 2.5V25h-9v-9Z" fill="var(--brand)"/>
          <path d="M14 31h20" stroke="#0f9f8e" stroke-width="3" stroke-linecap="round"/>
          <path d="M16 38l-4 5m20-5 4 5" stroke="#ffffff" stroke-width="3" stroke-linecap="round"/>
          <circle cx="17" cy="35" r="2.4" fill="#132238"/>
          <circle cx="31" cy="35" r="2.4" fill="#132238"/>
          <path class="logo-spark" d="M36 8l4-4 2 6 5 1-4 3 1 5-5-3-5 3 2-5-4-3 5-1Z" fill="#f59e0b"/>
        </svg>
      </span>
      <span class="brand-name">
        <strong>RailSwift</strong>
        <span>Book. Board. Go.</span>
      </span>
    </a>
    <nav>
      <a href="/">Search</a>
      <a href="/tracking">Live Track</a>
      <a href="/food">Food</a>
      <a href="/account">Account &amp; Bookings</a>
    </nav>
  </header>

  <main class="app-shell">
    {content}
  </main>

  <footer class="site-footer">
    This web developed &amp; all Reserved rights is belongs to C J MADHAVA
  </footer>

  {page_script}
</body>
</html>
"""

HOME_PAGE_CONTENT = """
<section class="rail-visual" aria-label="Train ticket booking">
  <div class="rail-copy">
    <h1>Train Ticket Booking</h1>
    <p>Book sleeper, reserved, unreserved, and platform tickets across North and South India with UPI payments, live tracking, coach position, and platform details.</p>
    <div class="journey-stats" aria-label="Booking highlights">
      <div class="journey-stat">
        <strong>100</strong>
        <span>device-ready logins</span>
      </div>
      <div class="journey-stat">
        <strong>Live</strong>
        <span>platform and coach info</span>
      </div>
      <div class="journey-stat">
        <strong>Food</strong>
        <span>PNR meal ordering</span>
      </div>
    </div>
  </div>
</section>
<section class="panel search-panel" id="search">
  <form class="grid" id="searchForm">
    <label>
      From
      <select name="from" id="fromStation">
        <option value="">Any station</option>
        __STATION_OPTIONS__
      </select>
    </label>
    <label>
      To
      <select name="to" id="toStation">
        <option value="">Any station</option>
        __STATION_OPTIONS__
      </select>
    </label>
    <label>
      Journey date
      <input name="date" id="journeyDate" type="date" min="__MIN_DATE__" value="__MIN_DATE__" required>
    </label>
    <button class="btn" type="submit">Search trains</button>
  </form>
</section>
<section>
  <div class="section-head">
    <div>
      <h2>Available Trains</h2>
      <span id="resultCount">Loading trains...</span>
    </div>
  </div>
  <div class="train-list" id="trainList"></div>
</section>
"""

TRACKING_PAGE_CONTENT = """
<section class="panel tracking-panel" id="tracking">
  <h2>Live Train Tracking</h2>
  <form class="tracking-row" id="trackingForm">
    <input name="train_no" id="trackingTrainNo" type="text" placeholder="Enter train number" required>
    <button class="btn secondary" type="submit">Track train</button>
  </form>
  <p class="status" id="trackingStatus" role="status" aria-live="polite"></p>
  <div class="tracking-output" id="trackingOutput"></div>
</section>
"""

FOOD_PAGE_CONTENT = """
<section class="panel food-panel" id="food">
  <div class="section-head">
    <div>
      <h2>Order Food By PNR</h2>
      <span>Find your journey with PNR, then choose meals for delivery at a route station.</span>
    </div>
  </div>
  <div class="food-grid">
    <form class="form-grid" id="foodLookupForm">
      <label>
        PNR number
        <div class="lookup-row">
          <input name="pnr" id="foodPnr" type="text" placeholder="Enter confirmed ticket PNR" required>
          <button class="btn secondary" type="submit">Find journey</button>
        </div>
      </label>
      <p class="status" id="foodLookupStatus" role="status" aria-live="polite"></p>
      <div id="foodJourney"></div>
    </form>

    <form class="form-grid" id="foodOrderForm">
      <input name="pnr" id="foodOrderPnr" type="hidden">
      <div class="two-col">
        <label>
          Delivery station
          <select name="delivery_station" id="foodStation" required></select>
        </label>
        <label>
          Coach / seat note
          <input name="seat_note" id="foodSeatNote" type="text" placeholder="B2 35, window seat">
        </label>
      </div>
      <div class="two-col">
        <label>
          Contact name
          <input name="contact_name" id="foodContactName" type="text" placeholder="Full name" required>
        </label>
        <label>
          Phone
          <input name="contact_phone" id="foodContactPhone" type="tel" placeholder="9876543210" required>
        </label>
      </div>
      <div class="two-col">
        <label>
          Payment method
          <select name="payment_method" id="foodPaymentMethod" required>
            <option value="upi">UPI ID</option>
            <option value="paytm">Paytm</option>
            <option value="phonepe" selected>PhonePe</option>
            <option value="gpay">GPay</option>
            <option value="card">Card</option>
          </select>
        </label>
        <label id="foodPaymentDetailWrap">
          UPI ID
          <input name="payment_detail" id="foodPaymentDetail" type="text" placeholder="name@bank" required>
        </label>
      </div>
      <p class="payment-note" id="foodPaymentNote"></p>
      <label>
        Menu
        <div class="food-menu" id="foodMenu"></div>
      </label>
      <div class="fare-box">
        <span id="foodCount">0 item(s)</span>
        <span id="foodTotal">Rs 0</span>
      </div>
      <button class="btn" id="foodOrderBtn" type="submit" disabled>Place food order</button>
      <p class="status" id="foodOrderStatus" role="status" aria-live="polite"></p>
      <div id="foodOrderOutput"></div>
      <div class="history-list" id="foodOrderHistory"></div>
    </form>
  </div>
</section>
"""

ACCOUNT_PAGE_CONTENT = """
<div class="content-grid">
  <section class="panel book-panel" id="book">
        <section class="side-section" id="account">
          <h2>Passenger Account</h2>
          <form class="form-grid" id="accountForm">
            <div class="two-col">
              <label>
                Name
                <input name="name" id="accountName" type="text" placeholder="Passenger name" required>
              </label>
              <label>
                Phone
                <input name="phone" id="accountPhone" type="tel" placeholder="9876543210" required>
              </label>
            </div>
            <label>
              Email
              <input name="email" id="accountEmail" type="email" placeholder="name@example.com">
            </label>
            <label>
              Aadhaar card number
              <input name="aadhaar" id="accountAadhaar" type="text" inputmode="numeric" maxlength="12" pattern="[0-9]{12}" placeholder="12 digit number">
            </label>
            <label>
              Address
              <textarea name="address" id="accountAddress" rows="3" placeholder="House, street, city"></textarea>
            </label>
            <div class="two-col">
              <label>
                Captcha code
                <input name="captcha_answer" id="captchaAnswer" type="text" inputmode="numeric" placeholder="Enter code" required>
              </label>
              <label>
                Verify
                <span class="captcha-code" id="captchaPrompt">0 + 0</span>
                <input name="captcha_code" id="captchaCode" type="hidden">
              </label>
            </div>
            <button class="btn secondary" type="submit">Create or load account</button>
            <p class="status" id="accountStatus" role="status" aria-live="polite"></p>
          </form>
          <div id="accountSummary"></div>
        </section>

        <h2>Book Ticket</h2>
        <form class="form-grid" id="bookingForm">
          <input name="account_id" id="accountId" type="hidden">
          <input name="ticket_type" id="ticketType" type="hidden" value="reserved">
          <input name="train_no" id="selectedTrainNo" type="hidden">
          <input name="payment_method" id="paymentMethod" type="hidden" value="phonepe">
          <div class="ticket-tabs" role="tablist" aria-label="Ticket type">
            <button class="ticket-tab active" type="button" data-ticket-type="reserved">Reserved</button>
            <button class="ticket-tab" type="button" data-ticket-type="tatkal">Tatkal</button>
            <button class="ticket-tab" type="button" data-ticket-type="unreserved">Unreserved</button>
            <button class="ticket-tab" type="button" data-ticket-type="platform">Platform</button>
          </div>
          <div class="fare-box">
            <span id="selectedTrainLabel">Select a train</span>
            <span id="farePreview">Rs 0</span>
          </div>
          <label id="platformStationWrap" class="hidden">
            Platform station
            <select name="platform_station" id="platformStation">
              __STATION_OPTIONS__
            </select>
          </label>
          <div class="two-col trip-field">
            <label>
              From
              <input name="from" id="bookFrom" readonly required>
            </label>
            <label>
              To
              <input name="to" id="bookTo" readonly required>
            </label>
          </div>
          <div class="two-col trip-field">
            <label>
              Date
              <input name="date" id="bookDate" type="date" min="__MIN_DATE__" value="__MIN_DATE__" required>
            </label>
            <label id="classWrap">
              <span id="classLabel">Class</span>
              <select name="class_code" id="bookClass" required></select>
            </label>
          </div>
          <div class="two-col">
            <label>
              Contact name
              <input name="contact_name" type="text" placeholder="Full name" required>
            </label>
            <label>
              Phone
              <input name="contact_phone" type="tel" placeholder="9876543210" required>
            </label>
          </div>

          <section id="payments">
            <label>
              Payment method
              <div class="payment-tabs" role="tablist" aria-label="Payment method">
                <button class="payment-tab" type="button" data-payment-method="upi">UPI ID</button>
                <button class="payment-tab" type="button" data-payment-method="paytm">Paytm</button>
                <button class="payment-tab active" type="button" data-payment-method="phonepe">PhonePe</button>
                <button class="payment-tab" type="button" data-payment-method="gpay">GPay</button>
                <button class="payment-tab" type="button" data-payment-method="card">Card</button>
              </div>
            </label>
            <label id="paymentDetailWrap">
              UPI ID
              <input name="payment_detail" id="paymentDetail" type="text" placeholder="name@bank" required>
            </label>
            <p class="payment-note" id="paymentNote"></p>
          </section>

          <label>
            Passengers
            <div class="passengers" id="passengers"></div>
          </label>
          <button class="btn secondary" id="addPassengerBtn" type="button">Add passenger</button>
          <button class="btn" id="bookBtn" type="submit" disabled>Confirm reserved booking</button>
          <p class="status" id="bookingStatus" role="status" aria-live="polite"></p>
          <div id="ticketOutput"></div>
        </form>

  </section>
  <aside>
    <div class="panel lookup" id="lookup" style="padding:18px; margin-bottom: 18px;">
      <h2>PNR Status</h2>
      <form class="lookup-row" id="lookupForm">
        <input name="pnr" type="text" placeholder="Enter PNR" required>
        <button class="btn secondary" type="submit">Check</button>
      </form>
      <p class="status" id="lookupStatus" role="status" aria-live="polite"></p>
      <div id="lookupOutput"></div>
    </div>
    <div class="panel lookup" id="history" style="padding:18px;">
      <h2>Bookings & Payment History</h2>
      <button class="btn secondary" id="refreshHistoryBtn" type="button">Refresh history</button>
      <p class="status" id="historyStatus" role="status" aria-live="polite"></p>
      <div class="history-list" id="historyOutput"></div>
    </div>
  </aside>
</div>
"""

JS_BASE_VARS = """
    const trainList = document.querySelector("#trainList");
    const resultCount = document.querySelector("#resultCount");
    const searchForm = document.querySelector("#searchForm");
    const bookingForm = document.querySelector("#bookingForm");
    const passengersBox = document.querySelector("#passengers");
    const addPassengerBtn = document.querySelector("#addPassengerBtn");
    const bookingStatus = document.querySelector("#bookingStatus");
    const ticketOutput = document.querySelector("#ticketOutput");
    const lookupForm = document.querySelector("#lookupForm");
    const lookupStatus = document.querySelector("#lookupStatus");
    const lookupOutput = document.querySelector("#lookupOutput");
    const trackingForm = document.querySelector("#trackingForm");
    const trackingTrainNo = document.querySelector("#trackingTrainNo");
    const trackingStatus = document.querySelector("#trackingStatus");
    const trackingOutput = document.querySelector("#trackingOutput");
    const accountForm = document.querySelector("#accountForm");
    const accountStatus = document.querySelector("#accountStatus");
    const accountSummary = document.querySelector("#accountSummary");
    const accountIdInput = document.querySelector("#accountId");
    const captchaPrompt = document.querySelector("#captchaPrompt");
    const captchaCode = document.querySelector("#captchaCode");
    const captchaAnswer = document.querySelector("#captchaAnswer");
    const historyStatus = document.querySelector("#historyStatus");
    const historyOutput = document.querySelector("#historyOutput");
    const refreshHistoryBtn = document.querySelector("#refreshHistoryBtn");
    const ticketTypeInput = document.querySelector("#ticketType");
    const ticketTabs = document.querySelectorAll(".ticket-tab");
    const paymentMethodInput = document.querySelector("#paymentMethod");
    const paymentTabs = document.querySelectorAll(".payment-tab");
    const paymentDetailWrap = document.querySelector("#paymentDetailWrap");
    const paymentDetail = document.querySelector("#paymentDetail");
    const paymentNote = document.querySelector("#paymentNote");
    const platformStationWrap = document.querySelector("#platformStationWrap");
    const platformStation = document.querySelector("#platformStation");
    const tripFields = document.querySelectorAll(".trip-field");
    const classWrap = document.querySelector("#classWrap");
    const classLabel = document.querySelector("#classLabel");
    const bookBtn = document.querySelector("#bookBtn");
    const foodMenuItems = __FOOD_MENU_JSON__;
    const foodLookupForm = document.querySelector("#foodLookupForm");
    const foodPnr = document.querySelector("#foodPnr");
    const foodLookupStatus = document.querySelector("#foodLookupStatus");
    const foodJourney = document.querySelector("#foodJourney");
    const foodOrderForm = document.querySelector("#foodOrderForm");
    const foodOrderPnr = document.querySelector("#foodOrderPnr");
    const foodStation = document.querySelector("#foodStation");
    const foodContactName = document.querySelector("#foodContactName");
    const foodContactPhone = document.querySelector("#foodContactPhone");
    const foodPaymentMethod = document.querySelector("#foodPaymentMethod");
    const foodPaymentDetailWrap = document.querySelector("#foodPaymentDetailWrap");
    const foodPaymentDetail = document.querySelector("#foodPaymentDetail");
    const foodPaymentNote = document.querySelector("#foodPaymentNote");
    const foodMenuBox = document.querySelector("#foodMenu");
    const foodCount = document.querySelector("#foodCount");
    const foodTotal = document.querySelector("#foodTotal");
    const foodOrderBtn = document.querySelector("#foodOrderBtn");
    const foodOrderStatus = document.querySelector("#foodOrderStatus");
    const foodOrderOutput = document.querySelector("#foodOrderOutput");
    const foodOrderHistory = document.querySelector("#foodOrderHistory");

"""

JS_BASE_FUNCTIONS = """
    let selectedTrain = null;
    let selectedTicketType = "reserved";
    let selectedPaymentMethod = "phonepe";
    let currentAccount = null;
    let foodBooking = null;
    const tatkalMaxDate = "__TATKAL_MAX_DATE__";
    const phonepeReceiverNumber = "__PHONEPE_RECEIVER_NUMBER__";
    const phonepePaymentInstruction = "__PHONEPE_PAYMENT_INSTRUCTION__";
    const platformTicketFare = Number("__PLATFORM_TICKET_FARE__");

    function money(value) {
      return `Rs ${Number(value || 0).toLocaleString("en-IN")}`;
    }

    function generateCaptcha() {
      const left = Math.floor(Math.random() * 8) + 2;
      const right = Math.floor(Math.random() * 8) + 1;
      captchaPrompt.textContent = `${left} + ${right}`;
      captchaCode.value = String(left + right);
      captchaAnswer.value = "";
    }

    function tatkalFare(baseFare) {
      return Math.ceil(Number(baseFare || 0) * 1.2);
    }

    function escapeHtml(value) {
      return String(value ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
    }

    function setAccount(account) {
      currentAccount = account;
      accountIdInput.value = account.account_id;
      bookingForm.querySelector('[name="contact_name"]').value = account.name;
      bookingForm.querySelector('[name="contact_phone"]').value = account.phone;
      accountSummary.innerHTML = `
        <div class="account-card">
          <strong>${escapeHtml(account.name)}</strong>
          <span>Phone: ${escapeHtml(account.phone)}</span>
          <span>Email: ${escapeHtml(account.email || "Not added")}</span>
          <span>Aadhaar: ${escapeHtml(account.aadhaar_masked || "Not added")}</span>
          <span>Address: ${escapeHtml(account.address || "Not added")}</span>
          <div class="account-actions">
            <button class="btn secondary" type="button" data-account-logout>Logout</button>
          </div>
        </div>
      `;
      localStorage.setItem("railswiftPassengerPhone", account.phone);
      loadHistory();
    }

    function logoutAccount() {
      currentAccount = null;
      accountIdInput.value = "";
      accountSummary.innerHTML = "";
      historyOutput.innerHTML = "";
      historyStatus.textContent = "Logged out. Create or load an account to see history.";
      historyStatus.className = "status";
      localStorage.removeItem("railswiftPassengerPhone");
      bookingForm.querySelector('[name="contact_name"]').value = "";
      bookingForm.querySelector('[name="contact_phone"]').value = "";
      accountStatus.textContent = "Logged out.";
      accountStatus.className = "status ok";
      generateCaptcha();
    }

    function renderHistory(bookings) {
      if (!bookings.length) {
        historyOutput.innerHTML = `<div class="history-card">No bookings or payments yet.</div>`;
        return;
      }

      historyOutput.innerHTML = bookings.map((booking) => {
        const route = booking.ticket_type === "Platform"
          ? `Platform entry at ${escapeHtml(booking.platform_station)}`
          : `${escapeHtml(booking.from_station)} to ${escapeHtml(booking.to_station)}`;
        return `
          <article class="history-card">
            <strong>${escapeHtml(booking.ticket_type)} - ${escapeHtml(booking.pnr)}</strong>
            <span>${route}</span>
            <span>${escapeHtml(booking.travel_date)} &middot; ${money(booking.total_fare)}</span>
            <span>${escapeHtml(booking.payment_method_label)} &middot; ${escapeHtml(booking.payment_status)} &middot; ${escapeHtml(booking.payment_ref)}</span>
          </article>
          <div class="ticket-actions">
            <button class="btn secondary" type="button" data-cancel-pnr="${escapeHtml(booking.pnr)}">Cancel Ticket</button>
          </div>
        `;
      }).join("");
    }

    function renderTracking(train, tracking) {
      trackingOutput.innerHTML = `
        <article class="live-card">
          <strong>${escapeHtml(train.name)} #${escapeHtml(train.number)}</strong>
          <div class="live-grid">
            <div class="meta-chip">Status<strong>${escapeHtml(tracking.status)}</strong></div>
            <div class="meta-chip">Now at<strong>${escapeHtml(tracking.current_station)}</strong></div>
            <div class="meta-chip">Next<strong>${escapeHtml(tracking.next_station)}</strong></div>
            <div class="meta-chip">Delay<strong>${escapeHtml(tracking.delay_minutes)} min</strong></div>
            <div class="meta-chip">Platform<strong>${escapeHtml(tracking.platform_number)}</strong></div>
            <div class="meta-chip">Coach<strong>${escapeHtml(tracking.coach_position)}</strong></div>
            <div class="meta-chip">Updated<strong>${escapeHtml(tracking.updated_at)}</strong></div>
            <div class="meta-chip">Sleeper fare<strong>${money(train.classes?.SL?.fare || 0)}</strong></div>
          </div>
          <div class="progress-track" aria-label="Route progress">
            <div class="progress-fill" style="width: ${Number(tracking.progress || 0)}%"></div>
          </div>
        </article>
      `;
    }

    async function trackTrain(trainNumber) {
      trackingTrainNo.value = trainNumber;
      trackingStatus.textContent = "Checking live train position...";
      trackingStatus.className = "status";
      trackingOutput.innerHTML = "";

      try {
        const response = await fetch(`/api/live-train?train_no=${encodeURIComponent(trainNumber)}`);
        const result = await response.json();
        if (!response.ok || !result.ok) {
          throw new Error(result.message || "Train not found.");
        }

        trackingStatus.textContent = "Live tracking updated.";
        trackingStatus.className = "status ok";
        renderTracking(result.train, result.tracking);
        document.querySelector("#tracking").scrollIntoView({ behavior: "smooth", block: "start" });
      } catch (error) {
        trackingStatus.textContent = error.message;
        trackingStatus.className = "status error";
      }
    }

    async function loadHistory() {
      if (!currentAccount) {
        historyStatus.textContent = "Create or load an account to see history.";
        historyStatus.className = "status";
        historyOutput.innerHTML = "";
        return;
      }

      historyStatus.textContent = "Loading history...";
      historyStatus.className = "status";
      try {
        const params = new URLSearchParams({account_id: currentAccount.account_id});
        const response = await fetch(`/api/account/history?${params.toString()}`);
        const result = await response.json();
        if (!response.ok || !result.ok) {
          throw new Error(result.message || "Could not load history.");
        }
        historyStatus.textContent = `${result.bookings.length} booking${result.bookings.length === 1 ? "" : "s"} found.`;
        historyStatus.className = "status ok";
        renderHistory(result.bookings);
      } catch (error) {
        historyStatus.textContent = error.message;
        historyStatus.className = "status error";
      }
    }

    function paymentField(method) {
      const labels = {
        upi: ["UPI ID", "name@bank"],
        paytm: ["Paytm mobile number", "9876543210"],
        phonepe: ["PhonePe transaction/reference ID", "Enter ID after paying"],
        gpay: ["GPay UPI ID or mobile", "name@okicici"],
        card: ["Card number", "1234 5678 9012 3456"],
      };
      return labels[method] || labels.upi;
    }

    function paymentInstruction(method) {
      if (method === "phonepe") {
        return phonepePaymentInstruction;
      }
      return `PhonePe receiver for this site: ${phonepeReceiverNumber}. Use PhonePe to credit this number, or enter the selected payment reference.`;
    }

    function setPaymentMethod(method) {
      selectedPaymentMethod = method;
      paymentMethodInput.value = method;
      paymentTabs.forEach((tab) => tab.classList.toggle("active", tab.dataset.paymentMethod === method));

      const [label, placeholder] = paymentField(method);
      paymentDetailWrap.firstChild.textContent = label;
      paymentDetail.placeholder = placeholder;
      paymentDetail.value = "";
      paymentNote.textContent = paymentInstruction(method);
    }

    function setFoodPaymentMethod(method) {
      const [label, placeholder] = paymentField(method);
      foodPaymentDetailWrap.firstChild.textContent = label;
      foodPaymentDetail.placeholder = placeholder;
      foodPaymentDetail.value = "";
      foodPaymentNote.textContent = paymentInstruction(method);
    }

    async function loadTrains() {
      const params = new URLSearchParams(new FormData(searchForm));
      const response = await fetch(`/api/trains?${params.toString()}`);
      const result = await response.json();
      currentTrains = result.trains || [];
      renderTrains(currentTrains);
    }

    function renderTrains(trains) {
      resultCount.textContent = `${trains.length} train${trains.length === 1 ? "" : "s"} found`;
      if (!trains.length) {
        trainList.innerHTML = `<article class="panel empty">No trains found for this route.</article>`;
        return;
      }

      trainList.innerHTML = trains.map((train) => {
        const classes = Object.entries(train.classes).map(([code, item]) => `
          <button class="class-pill" type="button" data-ticket-type="reserved" data-train="${escapeHtml(train.number)}" data-class="${escapeHtml(code)}">
            ${escapeHtml(item.name)} <span>${money(item.fare)}</span> ${item.available} left &middot; ${escapeHtml(item.coach_position)}
          </button>
        `).join("");
        const tatkalClasses = Object.entries(train.classes).map(([code, item]) => `
          <button class="class-pill tatkal" type="button" data-ticket-type="tatkal" data-train="${escapeHtml(train.number)}" data-class="${escapeHtml(code)}">
            Tatkal ${escapeHtml(item.name)} <span>${money(item.tatkal_fare)}</span> ${item.available} left
          </button>
        `).join("");

        return `
          <article class="panel train-card">
            <div class="train-top">
              <div>
                <h3>${escapeHtml(train.name)}</h3>
                <div class="train-number">#${escapeHtml(train.number)} · ${escapeHtml(train.days)}</div>
              </div>
              <span class="tag">${escapeHtml(train.duration)}</span>
            </div>
            <div class="route">
              <div class="time"><strong>${escapeHtml(train.departure)}</strong><span>${escapeHtml(train.from_station)}</span></div>
              <div><div class="track"></div><div class="duration">${escapeHtml(train.route_summary)}</div></div>
              <div class="time"><strong>${escapeHtml(train.arrival)}</strong><span>${escapeHtml(train.to_station)}</span></div>
            </div>
            <div class="train-meta">
              <div class="meta-chip">Platform<strong>${escapeHtml(train.platform_number)}</strong></div>
              <div class="meta-chip">Coach position<strong>${escapeHtml(train.coach_position)}</strong></div>
              <div class="meta-chip">Live<strong>${escapeHtml(train.live_status)} at ${escapeHtml(train.current_station)}</strong></div>
            </div>
            <div class="class-row">
              ${classes}
              ${tatkalClasses}
              <button class="class-pill unreserved" type="button" data-ticket-type="unreserved" data-train="${escapeHtml(train.number)}" data-class="UR">
                Unreserved <span>${money(train.unreserved_fare)}</span> General
              </button>
              <button class="class-pill" type="button" data-track-train="${escapeHtml(train.number)}">
                Track live
              </button>
            </div>
          </article>
        `;
      }).join("");
    }

"""

JS_PAGE_HOME = """
    let currentTrains = [];
    const fromStation = document.querySelector("#fromStation");
    const toStation = document.querySelector("#toStation");

    if (trainList) trainList.addEventListener("click", (event) => {
      const trackButton = event.target.closest("button[data-track-train]");
      if (trackButton) {
        window.location.href = `/tracking?train_no=${trackButton.dataset.trackTrain}`;
        return;
      }

      const button = event.target.closest("button[data-train]");
      if (!button) return;
      selectTrain(button.dataset.train, button.dataset.class, button.dataset.ticketType);
    });

    function selectTrain(trainNumber, classCode, type = "reserved") {
      const journeyDate = document.querySelector("#journeyDate").value;
      const from = fromStation.value;
      const to = toStation.value;
      const params = new URLSearchParams({
        action: 'book',
        train_no: trainNumber,
        class_code: classCode,
        ticket_type: type,
        date: journeyDate,
        from: from,
        to: to,
      });
      window.location.href = `/account?${params.toString()}`;
    }

    if (searchForm) searchForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      await loadTrains();
    });

    loadTrains();
"""

JS_PAGE_ACCOUNT = """
    function addPassenger(name = "", age = "", gender = "Male", preference = "any") {
      const count = passengersBox.querySelectorAll(".passenger-row").length;
      if (count >= 6) {
        bookingStatus.textContent = "Maximum 6 passengers allowed in one booking.";
        bookingStatus.className = "status error";
        return;
      }

      const row = document.createElement("div");
      row.className = "passenger-row";
      row.innerHTML = `
        <input name="passenger_name" type="text" placeholder="Passenger name" value="${escapeHtml(name)}" required>
        <input name="passenger_age" type="number" min="1" max="120" placeholder="Age" value="${escapeHtml(age)}" required>
        <select name="passenger_gender" required>
          <option value="Male" ${gender === "Male" ? "selected" : ""}>Male</option>
          <option value="Female" ${gender === "Female" ? "selected" : ""}>Female</option>
          <option value="Other" ${gender === "Other" ? "selected" : ""}>Other</option>
        </select>
        <select name="passenger_preference">
          <option value="any">No Preference</option>
          <option value="lower" ${preference === 'lower' ? 'selected' : ''}>Lower</option>
          <option value="middle">Middle</option>
          <option value="upper">Upper</option>
          <option value="side lower">Side Lower</option>
          <option value="side upper">Side Upper</option>
          <option value="window">Window (Chair)</option>
          <option value="aisle">Aisle (Chair)</option>
        </select>
      `;
      passengersBox.appendChild(row);
      updateFarePreview();
    }

    function updateFarePreview() {
      if (selectedTicketType === "platform") {
        const passengerCount = passengersBox.querySelectorAll(".passenger-row").length || 1;
        document.querySelector("#farePreview").textContent = money(platformTicketFare * passengerCount);
        return;
      }

      const classCode = document.querySelector("#bookClass").value;
      const passengerCount = passengersBox.querySelectorAll(".passenger-row").length || 1;
      let fare = selectedTicketType === "unreserved"
        ? selectedTrain?.unreserved_fare || 0
        : selectedTrain?.classes?.[classCode]?.fare || 0;
      if (selectedTicketType === "tatkal") {
        fare = selectedTrain?.classes?.[classCode]?.tatkal_fare || tatkalFare(fare);
      }
      document.querySelector("#farePreview").textContent = money(fare * passengerCount);
    }

    function setTicketType(type, resetSelection = true) {
      selectedTicketType = type;
      ticketTypeInput.value = type;
      ticketTabs.forEach((tab) => tab.classList.toggle("active", tab.dataset.ticketType === type));

      const isPlatform = type === "platform";
      platformStationWrap.classList.toggle("hidden", !isPlatform);
      tripFields.forEach((field) => field.classList.toggle("hidden", isPlatform));
      classWrap.classList.toggle("hidden", isPlatform);
      platformStation.disabled = !isPlatform;

      document.querySelector("#bookFrom").required = !isPlatform;
      document.querySelector("#bookTo").required = !isPlatform;
      document.querySelector("#bookDate").required = !isPlatform;
      document.querySelector("#bookClass").required = !isPlatform;
      document.querySelector("#bookFrom").disabled = isPlatform;
      document.querySelector("#bookTo").disabled = isPlatform;
      document.querySelector("#bookDate").disabled = isPlatform;
      document.querySelector("#bookClass").disabled = isPlatform;
      document.querySelector("#bookDate").max = type === "tatkal" ? tatkalMaxDate : "";

      if (isPlatform) {
        selectedTrain = null;
        document.querySelector("#selectedTrainNo").value = "";
        document.querySelector("#selectedTrainLabel").textContent = "Platform ticket";
        bookBtn.disabled = false;
        bookBtn.textContent = "Confirm platform ticket";
        bookingStatus.textContent = "Choose station and passenger/visitor details.";
      } else {
        classLabel.textContent = type === "unreserved" ? "Ticket" : type === "tatkal" ? "Tatkal class" : "Class";
        bookBtn.textContent = type === "unreserved"
          ? "Confirm unreserved ticket"
          : type === "tatkal"
            ? "Confirm Tatkal booking"
            : "Confirm reserved booking";
        if (resetSelection) {
          selectedTrain = null;
          document.querySelector("#selectedTrainNo").value = "";
          document.querySelector("#selectedTrainLabel").textContent = type === "unreserved"
            ? "Select a train for general ticket"
            : type === "tatkal"
              ? "Select a train for Tatkal"
              : "Select a train";
          document.querySelector("#bookClass").innerHTML = "";
          bookBtn.disabled = true;
        }
        bookingStatus.textContent = type === "tatkal"
          ? "Tatkal opens three days before the train departure."
          : "";
      }

      bookingStatus.className = "status";
      ticketOutput.innerHTML = "";
      updateFarePreview();
    }
    
    async function prefillBookingForm() {
        const params = new URLSearchParams(window.location.search);
        if (params.get('action') !== 'book') return;

        const trainNo = params.get('train_no');
        const classCode = params.get('class_code');
        const ticketType = params.get('ticket_type');
        const journeyDate = params.get('date');
        const fromStation = params.get('from');
        const toStation = params.get('to');

        if (!trainNo || !classCode || !ticketType || !journeyDate) return;

        bookingStatus.textContent = "Loading train details for booking...";
        bookingStatus.className = "status";

        const apiParams = new URLSearchParams({
            train_no: trainNo,
            date: journeyDate,
            from: fromStation,
            to: toStation,
        });

        try {
            const response = await fetch(`/api/train-details?${apiParams.toString()}`);
            const result = await response.json();
            if (!result.ok) throw new Error(result.message);

            selectedTrain = result.train;
            setTicketType(ticketType, false);

            document.querySelector("#selectedTrainNo").value = selectedTrain.number;
            document.querySelector("#selectedTrainLabel").textContent = `${selectedTrain.name} #${selectedTrain.number}`;
            document.querySelector("#bookFrom").value = selectedTrain.from_station;
            document.querySelector("#bookTo").value = selectedTrain.to_station;
            document.querySelector("#bookDate").value = journeyDate;

            const classSelect = document.querySelector("#bookClass");
            classSelect.innerHTML = `<option value="${escapeHtml(classCode)}">${escapeHtml(selectedTrain.classes[classCode].name)} - ${money(selectedTrain.classes[classCode].fare)}</option>`;
            classSelect.value = classCode;

            bookBtn.disabled = false;
            updateFarePreview();
            document.querySelector("#book").scrollIntoView({ behavior: "smooth", block: "start" });
        } catch (error) {
            bookingStatus.textContent = `Error loading train: ${error.message}`;
            bookingStatus.className = "status error";
        }
    }

    function buildPassengers() {
      const names = [...bookingForm.querySelectorAll('[name="passenger_name"]')].map((input) => input.value.trim());
      const ages = [...bookingForm.querySelectorAll('[name="passenger_age"]')].map((input) => input.value.trim());
      const genders = [...bookingForm.querySelectorAll('[name="passenger_gender"]')].map((input) => input.value);
      const preferences = [...bookingForm.querySelectorAll('[name="passenger_preference"]')].map((input) => input.value);
      return names.map((name, index) => ({
        name,
        age: ages[index],
        gender: genders[index],
        preference: preferences[index],
      }));
    }

    function renderPassengerSeats(ticket) {
      const passengers = Array.isArray(ticket.passengers) ? ticket.passengers : [];
      if (!passengers.length) {
        return "";
      }

      return `
        <div class="ticket-seats" aria-label="Passenger seat allotment">
          ${passengers.map((passenger, index) => {
            const coach = passenger.coach || "TBA";
            const seat = passenger.seat || "TBA";
            const berth = passenger.berth || "";
            const seatLabel = passenger.seat_label || `${coach}-${seat}${berth ? ` ${berth}` : ""}`;
            const passengerMeta = [passenger.age, passenger.gender].filter(Boolean).join(" | ");
            return `
              <div class="seat-row">
                <strong>${index + 1}. ${escapeHtml(passenger.name || "Passenger")}${passengerMeta ? `<span> ${escapeHtml(passengerMeta)}</span>` : ""}</strong>
                <span class="seat-detail">
                  <em>${escapeHtml(seatLabel || "Seat not allotted")}</em>
                  <span>Coach ${escapeHtml(coach)} | Seat ${escapeHtml(seat)}${berth ? ` | ${escapeHtml(berth)}` : ""}</span>
                </span>
              </div>
            `;
          }).join("")}
        </div>
      `;
    }

    function renderTicket(ticket, target) {
      const isPlatform = ticket.ticket_type === "Platform";
      const trainLine = isPlatform
        ? `Station: ${escapeHtml(ticket.platform_station)}`
        : `${escapeHtml(ticket.train_name)} #${escapeHtml(ticket.train_no)}`;
      const journeyLine = isPlatform
        ? `Valid until ${escapeHtml(ticket.valid_until)}`
        : `${escapeHtml(ticket.from_station)} to ${escapeHtml(ticket.to_station)} on ${escapeHtml(ticket.travel_date)}`;
      const ticketUrl = new URL(ticket.ticket_url || `/ticket?pnr=${encodeURIComponent(ticket.pnr)}`, window.location.href).href;

      target.innerHTML = `
        <div class="ticket">
          <strong>${escapeHtml(ticket.ticket_type)} Ticket - ${escapeHtml(ticket.pnr)}</strong>
          <p>${trainLine}</p>
          <p>${journeyLine}</p>
          <p>${escapeHtml(ticket.class_name)} &middot; ${escapeHtml(ticket.passenger_count)} passenger(s) &middot; ${money(ticket.total_fare)}</p>
          <p>Platform: ${escapeHtml(ticket.boarding_platform || "TBA")} &middot; Coach: ${escapeHtml(ticket.coach_position || "TBA")}</p>
          <p>Payment: ${escapeHtml(ticket.payment_method_label)} &middot; ${escapeHtml(ticket.payment_status)} &middot; ${escapeHtml(ticket.payment_ref)}</p>
          ${renderPassengerSeats(ticket)}
          <p>Status: Confirmed</p>
          <div class="ticket-link">
            <span>Ticket link for PC and mobile</span>
            <input type="text" value="${escapeHtml(ticketUrl)}" readonly onclick="this.select()">
          </div>
          <div class="ticket-actions">
            <button class="btn secondary" type="button" onclick="window.print()">Print ticket</button>
            <a class="btn secondary" href="${escapeHtml(ticketUrl)}" target="_blank" rel="noopener">Open ticket link</a>
            <button class="btn secondary" type="button" data-share-ticket="${escapeHtml(ticketUrl)}">Share / copy link</button>
          </div>
        </div>
      `;
    }

"""

JS_PAGE_FOOD = """

    function renderFoodMenu() {
      foodMenuBox.innerHTML = foodMenuItems.map((item) => `
        <article class="food-card">
          <strong>${escapeHtml(item.name)} - ${money(item.price)}</strong>
          <p>${escapeHtml(item.description)}</p>
          <div class="qty-control">
            <button type="button" data-food-step="-1" data-food-id="${escapeHtml(item.id)}">-</button>
            <input type="number" min="0" max="10" value="0" data-food-qty="${escapeHtml(item.id)}" aria-label="${escapeHtml(item.name)} quantity">
            <button type="button" data-food-step="1" data-food-id="${escapeHtml(item.id)}">+</button>
          </div>
        </article>
      `).join("");
      updateFoodTotal();
    }

    function buildFoodItems() {
      return foodMenuItems.map((item) => {
        const input = foodMenuBox.querySelector(`[data-food-qty="${item.id}"]`);
        const quantity = Math.max(0, Math.min(10, Number(input?.value || 0)));
        return {id: item.id, quantity};
      }).filter((item) => item.quantity > 0);
    }

    function updateFoodTotal() {
      const items = buildFoodItems();
      const count = items.reduce((sum, item) => sum + item.quantity, 0);
      const total = items.reduce((sum, item) => {
        const menuItem = foodMenuItems.find((entry) => entry.id === item.id);
        return sum + ((menuItem?.price || 0) * item.quantity);
      }, 0);
      foodCount.textContent = `${count} item${count === 1 ? "" : "s"}`;
      foodTotal.textContent = money(total);
      foodOrderBtn.disabled = !foodBooking || count === 0;
    }

    function resetFoodLookup() {
      foodBooking = null;
      foodOrderPnr.value = "";
      foodJourney.innerHTML = "";
      foodOrderOutput.innerHTML = "";
      foodOrderHistory.innerHTML = "";
      foodStation.innerHTML = "";
      updateFoodTotal();
    }

    function renderFoodJourney(booking) {
      const stations = booking.delivery_stations || [];
      foodStation.disabled = stations.length === 0;
      foodStation.innerHTML = stations.length
        ? stations.map((station) => `<option value="${escapeHtml(station)}">${escapeHtml(station)}</option>`).join("")
        : `<option value="">No delivery stations found</option>`;
      foodOrderPnr.value = booking.pnr;
      foodContactName.value = booking.contact_name || "";
      foodContactPhone.value = booking.contact_phone || "";
      foodJourney.innerHTML = `
        <article class="live-card">
          <strong>${escapeHtml(booking.train_name)} #${escapeHtml(booking.train_no)}</strong>
          <div class="live-grid">
            <div class="meta-chip">PNR<strong>${escapeHtml(booking.pnr)}</strong></div>
            <div class="meta-chip">Journey<strong>${escapeHtml(booking.from_station)} to ${escapeHtml(booking.to_station)}</strong></div>
            <div class="meta-chip">Date<strong>${escapeHtml(booking.travel_date)}</strong></div>
            <div class="meta-chip">Coach<strong>${escapeHtml(booking.coach_position || "TBA")}</strong></div>
          </div>
        </article>
      `;
      updateFoodTotal();
    }

    function renderFoodOrder(order, target) {
      const items = (order.items || []).map((item) => `
        <p>${escapeHtml(item.quantity)} x ${escapeHtml(item.name)} - ${money(item.line_total)}</p>
      `).join("");
      target.innerHTML = `
        <div class="ticket">
          <strong>Food Order - ${escapeHtml(order.order_id)}</strong>
          <p>PNR: ${escapeHtml(order.pnr)} &middot; ${escapeHtml(order.train_name)} #${escapeHtml(order.train_no)}</p>
          <p>Delivery: ${escapeHtml(order.delivery_station)} at ${escapeHtml(order.delivery_time)}</p>
          ${items}
          <p>Total: ${money(order.total_amount)} &middot; ${escapeHtml(order.payment_method_label)} &middot; ${escapeHtml(order.payment_status)}</p>
          <p>Status: ${escapeHtml(order.order_status)}</p>
        </div>
      `;
    }

    function renderFoodHistory(orders) {
      if (!orders.length) {
        foodOrderHistory.innerHTML = `<div class="history-card">No food orders for this PNR yet.</div>`;
        return;
      }

      foodOrderHistory.innerHTML = orders.map((order) => `
        <article class="history-card">
          <strong>${escapeHtml(order.order_id)} - ${money(order.total_amount)}</strong>
          <span>${escapeHtml(order.delivery_station)} &middot; ${escapeHtml(order.delivery_time)}</span>
          <span>${escapeHtml(order.item_count)} item(s) &middot; ${escapeHtml(order.order_status)}</span>
        </article>
      `).join("");
    }

    async function loadFoodOrderHistory(pnr) {
      const response = await fetch(`/api/food-orders?pnr=${encodeURIComponent(pnr)}`);
      const result = await response.json();
      if (response.ok && result.ok) {
        renderFoodHistory(result.orders || []);
      }
    }

"""

JS_EVENT_LISTENERS = """
    if (foodMenuBox) foodMenuBox.addEventListener("click", (event) => {
      const button = event.target.closest("button[data-food-id]");
      if (!button) return;

      const input = foodMenuBox.querySelector(`[data-food-qty="${button.dataset.foodId}"]`);
      const step = Number(button.dataset.foodStep || 0);
      input.value = Math.max(0, Math.min(10, Number(input.value || 0) + step));
      updateFoodTotal();
    });

    if (foodMenuBox) foodMenuBox.addEventListener("input", updateFoodTotal);
    if (foodPaymentMethod) foodPaymentMethod.addEventListener("change", () => setFoodPaymentMethod(foodPaymentMethod.value));

    if (ticketTabs) ticketTabs.forEach((tab) => {
      tab.addEventListener("click", () => setTicketType(tab.dataset.ticketType));
    });

    if (paymentTabs) paymentTabs.forEach((tab) => {
      tab.addEventListener("click", () => setPaymentMethod(tab.dataset.paymentMethod));
    });

    if (document.querySelector("#bookClass")) document.querySelector("#bookClass").addEventListener("change", updateFarePreview);
    if (passengersBox) passengersBox.addEventListener("input", updateFarePreview);

    document.addEventListener("click", async (event) => {
      const shareButton = event.target.closest("[data-share-ticket]");
      if (shareButton) {
        const url = new URL(shareButton.dataset.shareTicket, window.location.href).href;
        try {
          if (navigator.canShare && navigator.canShare({ url })) {
            await navigator.share({title: "Train ticket", url});
          } else {
            await navigator.clipboard.writeText(url);
            bookingStatus.textContent = "Ticket link copied.";
            bookingStatus.className = "status ok";
          }
        } catch (error) {
          bookingStatus.textContent = "Could not share ticket link.";
          bookingStatus.className = "status error";
        }
        return;
      }

      const cancelBtn = event.target.closest("[data-cancel-pnr]");
      if (cancelBtn) {
        const pnr = cancelBtn.dataset.cancelPnr;
        if (!confirm(`Are you sure you want to cancel ticket ${pnr}? This action cannot be undone.`)) {
          return;
        }
        historyStatus.textContent = `Cancelling ticket ${pnr}...`;
        historyStatus.className = "status";
        try {
          const response = await fetch(`/api/cancel-booking?pnr=${encodeURIComponent(pnr)}`, { method: "POST" });
          const result = await response.json();
          if (!response.ok || !result.ok) throw new Error(result.message || "Cancellation failed.");
          historyStatus.textContent = `Ticket ${pnr} has been cancelled. Refund will be processed.`;
          historyStatus.className = "status ok";
          loadHistory();
        } catch (error) {
          historyStatus.textContent = `Cancellation failed: ${error.message}`;
          historyStatus.className = "status error";
        }
      }
    });

    if (addPassengerBtn) addPassengerBtn.addEventListener("click", () => addPassenger());
    if (refreshHistoryBtn) refreshHistoryBtn.addEventListener("click", loadHistory);

    if (accountForm) accountForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      accountStatus.textContent = "Saving account...";
      accountStatus.className = "status";

      const payload = Object.fromEntries(new FormData(accountForm).entries());
      try {
        const response = await fetch("/api/account", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify(payload),
        });
        const result = await response.json();
        if (!response.ok || !result.ok) {
          throw new Error(result.message || "Account save failed.");
        }

        accountStatus.textContent = result.created ? "Account created." : "Account loaded.";
        accountStatus.className = "status ok";
        setAccount(result.account);
      } catch (error) {
        accountStatus.textContent = error.message;
        accountStatus.className = "status error";
      }
    });

    if (foodLookupForm) foodLookupForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      resetFoodLookup();
      foodLookupStatus.textContent = "Finding journey from PNR...";
      foodLookupStatus.className = "status";

      const pnr = foodPnr.value.trim().toUpperCase();
      try {
        const response = await fetch(`/api/booking?pnr=${encodeURIComponent(pnr)}`);
        const result = await response.json();
        if (!response.ok || !result.ok) {
          throw new Error(result.message || "PNR not found.");
        }
        if (result.booking.ticket_type === "Platform" || !result.booking.train_no) {
          throw new Error("Food orders need a train journey PNR.");
        }

        foodBooking = result.booking;
        foodLookupStatus.textContent = "Journey found. Choose food items.";
        foodLookupStatus.className = "status ok";
        renderFoodJourney(result.booking);
        await loadFoodOrderHistory(result.booking.pnr);
      } catch (error) {
        foodLookupStatus.textContent = error.message;
        foodLookupStatus.className = "status error";
      }
    });

    if (foodOrderForm) foodOrderForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      foodOrderStatus.textContent = "Placing food order...";
      foodOrderStatus.className = "status";
      foodOrderOutput.innerHTML = "";

      const payload = Object.fromEntries(new FormData(foodOrderForm).entries());
      payload.pnr = foodBooking?.pnr || payload.pnr;
      payload.items = buildFoodItems();

      try {
        const response = await fetch("/api/food-order", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify(payload),
        });
        const result = await response.json();
        if (!response.ok || !result.ok) {
          throw new Error(result.message || "Food order failed.");
        }

        foodOrderStatus.textContent = "Food order confirmed.";
        foodOrderStatus.className = "status ok";
        renderFoodOrder(result.order, foodOrderOutput);
        foodMenuBox.querySelectorAll("[data-food-qty]").forEach((input) => {
          input.value = "0";
        });
        updateFoodTotal();
        await loadFoodOrderHistory(result.order.pnr);
      } catch (error) {
        foodOrderStatus.textContent = error.message;
        foodOrderStatus.className = "status error";
      }
    });

    if (bookingForm) bookingForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      bookingStatus.textContent = "Booking ticket...";
      bookingStatus.className = "status";
      ticketOutput.innerHTML = "";

      const formData = new FormData(bookingForm);
      const payload = Object.fromEntries(formData.entries());
      payload.ticket_type = selectedTicketType;
      payload.passengers = buildPassengers();

      try {
        const response = await fetch("/api/book", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify(payload),
        });
        const result = await response.json();
        if (!response.ok || !result.ok) {
          throw new Error(result.message || "Booking failed.");
        }

        bookingStatus.textContent = "Ticket booked successfully.";
        bookingStatus.className = "status ok";
        renderTicket(result.booking, ticketOutput);
        await loadHistory();
        await loadTrains();
      } catch (error) {
        bookingStatus.textContent = error.message;
        bookingStatus.className = "status error";
      }
    });

    if (lookupForm) lookupForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      lookupStatus.textContent = "Checking PNR...";
      lookupStatus.className = "status";
      lookupOutput.innerHTML = "";

      const params = new URLSearchParams(new FormData(lookupForm));
      try {
        const response = await fetch(`/api/booking?${params.toString()}`);
        const result = await response.json();
        if (!response.ok || !result.ok) {
          throw new Error(result.message || "PNR not found.");
        }

        lookupStatus.textContent = "PNR found.";
        lookupStatus.className = "status ok";
        renderTicket(result.booking, lookupOutput);
      } catch (error) {
        lookupStatus.textContent = error.message;
        lookupStatus.className = "status error";
      }
    });

"""

JS_PAGE_TRACKING = """
    const urlParams = new URLSearchParams(window.location.search);
    const trainNoFromUrl = urlParams.get('train_no');

    if (trainNoFromUrl) {
        trackingTrainNo.value = trainNoFromUrl;
        trackTrain(trainNoFromUrl);
    }

    if (trackingForm) trackingForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      await trackTrain(trackingTrainNo.value.trim());
    });
"""


def get_page_script(page_name: str) -> str:
    page_initializers = {
        "home": "loadTrains();",
        "account": """
            generateCaptcha();
            addPassenger("Guest Passenger", "21", "Male");
            setTicketType("reserved");
            setPaymentMethod("phonepe");
            prefillBookingForm();
            const savedPhone = localStorage.getItem("railswiftPassengerPhone");
            if (savedPhone) {
              document.querySelector("#accountPhone").value = savedPhone;
            }
        """,
        "food": """
            renderFoodMenu();
            foodPaymentMethod.value = "phonepe";
            setFoodPaymentMethod("phonepe");
        """,
        "tracking": "",
    }
    return f"""
<script>
    {JS_BASE_VARS}
    {JS_BASE_FUNCTIONS}
    document.addEventListener('DOMContentLoaded', () => {{
        {page_initializers.get(page_name, "")}
        {globals().get(f"JS_PAGE_{page_name.upper()}", "")}
        {JS_EVENT_LISTENERS}
    }});
</script>
"""

TRAINS.extend(AP_TELANGANA_TRAINS)
TRAINS.extend(generate_north_indian_trains())

def ensure_booking_file() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    if not BOOKINGS_FILE.exists():
        with BOOKINGS_FILE.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=BOOKING_FIELDS)
            writer.writeheader()
        return

    with BOOKINGS_FILE.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        rows = list(reader)
        existing_fields = reader.fieldnames or []

    if existing_fields == BOOKING_FIELDS:
        return

    with BOOKINGS_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=BOOKING_FIELDS)
        writer.writeheader()
        for row in rows:
            upgraded = {field: row.get(field, "") for field in BOOKING_FIELDS}
            upgraded["ticket_type"] = upgraded["ticket_type"] or "Reserved"
            writer.writerow(upgraded)


def ensure_account_file() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    if not ACCOUNTS_FILE.exists():
        with ACCOUNTS_FILE.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=ACCOUNT_FIELDS)
            writer.writeheader()
        return

    with ACCOUNTS_FILE.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        rows = list(reader)
        existing_fields = reader.fieldnames or []

    if existing_fields == ACCOUNT_FIELDS:
        return

    with ACCOUNTS_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=ACCOUNT_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in ACCOUNT_FIELDS})


def ensure_food_order_file() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    if not FOOD_ORDERS_FILE.exists():
        with FOOD_ORDERS_FILE.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=FOOD_ORDER_FIELDS)
            writer.writeheader()
        return

    with FOOD_ORDERS_FILE.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        rows = list(reader)
        existing_fields = reader.fieldnames or []

    if existing_fields == FOOD_ORDER_FIELDS:
        return

    with FOOD_ORDERS_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FOOD_ORDER_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in FOOD_ORDER_FIELDS})


def station_options() -> str:
    stations = sorted({station for train in TRAINS for station in train["route"]})
    return "\n".join(f'<option value="{station}">{station}</option>' for station in stations)


def html_escape(value: object) -> str:
    return html.escape(str(value or ""), quote=True)


def render_ticket_page(booking: dict[str, str] | None) -> str:
    if not booking:
        return """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Ticket not found</title></head>
<body style="font-family:Arial,sans-serif;margin:32px"><h1>Ticket not found</h1><p>Check the PNR and try again.</p><p><a href="/">Back to RailSwift</a></p></body>
</html>"""

    ticket = public_booking(booking)
    passengers = ticket.get("passengers", [])
    passenger_rows = "\n".join(
        f"""<tr>
          <td data-label="Passenger">{html_escape(item.get("name", ""))}</td>
          <td data-label="Age">{html_escape(item.get("age", ""))}</td>
          <td data-label="Gender">{html_escape(item.get("gender", ""))}</td>
          <td data-label="Seat">{html_escape(item.get("seat_label", "Not allotted"))}</td>
        </tr>"""
        for item in passengers
        if isinstance(item, dict)
    )
    if not passenger_rows:
        passenger_rows = """<tr><td data-label="Passenger" colspan="4">No passenger details found.</td></tr>"""
    journey = (
        f"Valid until {html_escape(ticket.get('valid_until', ''))}"
        if ticket.get("ticket_type") == "Platform"
        else f"{html_escape(ticket.get('from_station', ''))} to {html_escape(ticket.get('to_station', ''))} on {html_escape(ticket.get('travel_date', ''))}"
    )
    train_line = (
        f"Station: {html_escape(ticket.get('platform_station', ''))}"
        if ticket.get("ticket_type") == "Platform"
        else f"{html_escape(ticket.get('train_name', ''))} #{html_escape(ticket.get('train_no', ''))}"
    )
    title = f"{html_escape(ticket.get('ticket_type', 'Train'))} Ticket - {html_escape(ticket.get('pnr', ''))}"
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <style>
    :root {{
      --brand: #4f46e5;
      --brand-dark: #4338ca;
      --accent: #0f9f8e;
      --glow: rgba(79, 70, 229, 0.18);
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: Arial, sans-serif; color: #10233f; background: #f1f5f9; }}
    main {{ width: min(760px, calc(100% - 24px)); margin: 24px auto; }}
    @keyframes ticketRise {{ from {{ opacity: 0; transform: translateY(14px); }} to {{ opacity: 1; transform: translateY(0); }} }}
    @keyframes ticketLogoFloat {{ 0%, 100% {{ transform: translateY(0); }} 50% {{ transform: translateY(-2px); }} }}
    .ticket {{ padding: 18px; border: 1px dashed var(--brand); border-radius: 8px; background: linear-gradient(180deg, #eff6ff, #ecfdf5); }}
    .ticket-brand {{ display: inline-flex; align-items: center; gap: 10px; margin-bottom: 14px; color: #10233f; text-decoration: none; }}
    .ticket-logo {{ width: 42px; height: 42px; border-radius: 8px; box-shadow: 0 8px 18px var(--glow); }}
    .ticket-brand strong {{ display: block; font-size: 16px; line-height: 1; }}
    .ticket-brand small {{ display: block; margin-top: 2px; color: #64748b; font-weight: 800; }}
    h1 {{ margin: 0 0 10px; font-size: clamp(24px, 7vw, 38px); }}
    p {{ margin: 8px 0; color: #475569; line-height: 1.45; }}
    table {{ width: 100%; margin-top: 14px; border-collapse: collapse; background: white; border-radius: 8px; overflow: hidden; }}
    th, td {{ padding: 10px; border-bottom: 1px solid #e2e8f0; text-align: left; font-size: 14px; }}
    th {{ color: #075985; background: #e0f2fe; }}
    .actions {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 16px; }}
    a, button {{ min-height: 42px; padding: 10px 14px; border: 0; border-radius: 8px; color: white; background: var(--brand); font-weight: 800; text-decoration: none; cursor: pointer; }}
    .secondary {{ color: #075985; background: #ccfbf1; }}
    .ticket-link {{ display: grid; gap: 8px; margin-top: 14px; padding: 12px; border: 1px solid #e2e8f0; border-radius: 8px; background: rgba(255, 255, 255, 0.84); }}
    .ticket-link label {{ color: #075985; font-size: 12px; font-weight: 800; text-transform: uppercase; }}
    .link-row {{ display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 8px; }}
    .ticket-link input {{ min-width: 0; width: 100%; padding: 10px 12px; border: 1px solid #cbd5e1; border-radius: 8px; color: #10233f; background: white; font: inherit; }}
    #copyStatus {{ min-height: 20px; margin: 0; color: #0f766e; font-size: 13px; font-weight: 800; }}
    @media (prefers-reduced-motion: no-preference) {{
      .ticket {{ animation: ticketRise 0.42s ease-out both; }}
      .ticket-logo {{ animation: ticketLogoFloat 3.2s ease-in-out infinite; }}
    }}
    @media (max-width: 620px) {{
      main {{ width: min(100% - 16px, 760px); margin: 8px auto; }}
      .ticket {{ padding: 14px; }}
      table, thead, tbody, tr, th, td {{ display: block; width: 100%; }}
      thead {{ display: none; }}
      tr {{ margin-top: 10px; padding: 10px 12px; border: 1px solid #e2e8f0; border-radius: 8px; background: white; }}
      td {{ display: grid; grid-template-columns: 92px minmax(0, 1fr); gap: 8px; padding: 6px 0; border-bottom: 0; overflow-wrap: anywhere; }}
      td::before {{ content: attr(data-label); color: #075985; font-size: 12px; font-weight: 800; text-transform: uppercase; }}
      .actions, .link-row {{ grid-template-columns: 1fr; }}
      .actions a, .actions button, .link-row button {{ width: 100%; }}
    }}
    @media print {{ .actions {{ display: none; }} main {{ width: auto; margin: 0; }} body {{ background: white; }} }}
  </style>
</head>
<body>
  <main>
    <section class="ticket">
      <a class="ticket-brand" href="/">
        <svg class="ticket-logo" viewBox="0 0 120 120" role="img" aria-label="RailSwift">
          <defs>
            <linearGradient id="ticketLogoBg" x1="16" y1="12" x2="104" y2="108" gradientUnits="userSpaceOnUse">
              <stop stop-color="var(--brand-dark)"/>
              <stop offset="0.52" stop-color="var(--brand)"/>
              <stop offset="1" stop-color="var(--accent)"/>
            </linearGradient>
          </defs>
          <rect width="120" height="120" rx="24" fill="url(#ticketLogoBg)"/>
          <path d="M32 26h45c10.5 0 19 8.5 19 19v33c0 7.2-5.8 13-13 13H32c-7.2 0-13-5.8-13-13V39c0-7.2 5.8-13 13-13Z" fill="#fff"/>
          <path d="M32 40h25v22H32V40Zm35 0h15c3.3 0 6 2.7 6 6v16H67V40Z" fill="var(--brand)"/>
          <path d="M34 76h48" stroke="var(--accent)" stroke-width="7" stroke-linecap="round"/>
          <circle cx="39" cy="87" r="6" fill="#132238"/>
          <circle cx="75" cy="87" r="6" fill="#132238"/>
          <path d="M36 95 25 109m51-14 12 14" stroke="#fff" stroke-width="7" stroke-linecap="round"/>
          <path d="m92 16 6-7 4 10 11 2-9 6 3 11-10-6-9 6 3-11-9-6 11-2Z" fill="#f59e0b"/>
        </svg>
        <span><strong>RailSwift</strong><small>Book. Board. Go.</small></span>
      </a>
      <h1>{title}</h1>
      <p>{train_line}</p>
      <p>{journey}</p>
      <p>{html_escape(ticket.get('class_name', ''))} | {html_escape(ticket.get('passenger_count', ''))} passenger(s) | Rs {html_escape(ticket.get('total_fare', ''))}</p>
      <p>Platform: {html_escape(ticket.get('boarding_platform', 'TBA'))} | Coach: {html_escape(ticket.get('coach_position', 'TBA'))}</p>
      <p>Payment: {html_escape(ticket.get('payment_method_label', ''))} | {html_escape(ticket.get('payment_status', ''))} | {html_escape(ticket.get('payment_ref', ''))}</p>
      <table>
        <thead><tr><th>Passenger</th><th>Age</th><th>Gender</th><th>Seat</th></tr></thead>
        <tbody>{passenger_rows}</tbody>
      </table>
      <div class="ticket-link">
        <label for="ticketLink">Shareable Ticket Link</label>
        <div class="link-row">
          <input id="ticketLink" type="text" value="" readonly>
          <button class="secondary" type="button" onclick="copyTicketLink()">Copy link</button>
        </div>
        <p id="copyStatus" aria-live="polite"></p>
      </div>
      <div class="actions">
        <button type="button" onclick="window.print()">Print</button>
        <button class="secondary" type="button" onclick="shareTicketLink()">Share / copy link</button>
        <a class="secondary" href="/">Back to booking</a>
      </div>
    </section>
  </main>
  <script>
    const ticketLink = document.querySelector("#ticketLink");
    const copyStatus = document.querySelector("#copyStatus");
    ticketLink.value = location.href;

    async function copyTicketLink() {{
      try {{
        await navigator.clipboard.writeText(location.href);
        copyStatus.textContent = "Shareable ticket link copied.";
      }} catch (error) {{
        ticketLink.select();
        document.execCommand("copy");
        copyStatus.textContent = "Ticket link copied.";
      }}
    }}

    async function shareTicketLink() {{
      if (navigator.share) {{
        try {{
          await navigator.share({{title: document.title, url: location.href}});
          return;
        }} catch (error) {{
          if (error.name === "AbortError") {{
            return;
          }}
        }}
      }}
      await copyTicketLink();
    }}
  </script>
</body>
</html>"""


def normalize(value: object) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip()).casefold()


def find_train(train_no: str) -> dict[str, object] | None:
    return next((train for train in TRAINS if train["number"] == train_no), None)


def route_can_travel(train: dict[str, object], from_station: str, to_station: str) -> bool:
    route = [normalize(station) for station in train["route"]]
    start = normalize(from_station)
    stop = normalize(to_station)
    return start in route and stop in route and route.index(start) < route.index(stop)


def route_stop_count(train: dict[str, object], from_station: str, to_station: str) -> int:
    route = [normalize(station) for station in train["route"]]
    start = normalize(from_station)
    stop = normalize(to_station)
    if start not in route or stop not in route:
        return max(1, len(route) - 1)
    return max(1, route.index(stop) - route.index(start))


def unreserved_fare(train: dict[str, object], from_station: str, to_station: str) -> int:
    base_fare = 25 + (route_stop_count(train, from_station, to_station) * 18)
    return discounted_fare(base_fare)


def tatkal_fare(base_fare: int) -> int:
    return math.ceil(base_fare * TATKAL_FARE_MULTIPLIER)


def train_departure_datetime(train: dict[str, object], travel_date: str) -> datetime:
    return datetime.strptime(f"{travel_date} {train['departure']}", "%Y-%m-%d %H:%M")


def validate_tatkal_window(train: dict[str, object], travel_date: str) -> None:
    try:
        departure_at = train_departure_datetime(train, travel_date)
    except ValueError:
        raise ValueError("Choose a valid journey date.") from None

    now = datetime.now()
    opens_at = departure_at - timedelta(days=TATKAL_OPEN_DAYS)
    if departure_at < now:
        raise ValueError("Tatkal booking is closed because the train departure time has passed.")
    if now < opens_at:
        raise ValueError(f"Tatkal booking opens on {opens_at.strftime('%Y-%m-%d %H:%M')}, three days before departure.")


def live_tracking(train: dict[str, object]) -> dict[str, object]:
    route = train["route"]
    seed = sum(ord(char) for char in train["number"])
    route_index = (datetime.now().hour + seed) % len(route)
    next_index = min(route_index + 1, len(route) - 1)
    delay_minutes = seed % 17
    progress = int(((route_index + 1) / len(route)) * 100)
    status = "Arrived" if route_index == len(route) - 1 else "Running"
    return {
        "status": status,
        "current_station": route[route_index],
        "next_station": route[next_index],
        "delay_minutes": delay_minutes,
        "progress": progress,
        "platform_number": train_platform(train["number"]),
        "coach_position": train_coach_position(train["number"], "SL"),
        "updated_at": datetime.now().strftime("%H:%M"),
    }


def read_bookings() -> list[dict[str, str]]:
    ensure_booking_file()
    with BOOKINGS_FILE.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def read_accounts() -> list[dict[str, str]]:
    ensure_account_file()
    with ACCOUNTS_FILE.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def read_food_orders() -> list[dict[str, str]]:
    ensure_food_order_file()
    with FOOD_ORDERS_FILE.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def find_booking_by_pnr(pnr: str) -> dict[str, str] | None:
    cleaned_pnr = pnr.strip().upper()
    return next((item for item in read_bookings() if item.get("pnr", "").upper() == cleaned_pnr), None)


def public_account(account: dict[str, str]) -> dict[str, str]:
    return {
        "account_id": account.get("account_id", ""),
        "name": account.get("name", ""),
        "phone": account.get("phone", ""),
        "email": account.get("email", ""),
        "aadhaar_masked": account.get("aadhaar_masked", ""),
        "address": account.get("address", ""),
    }


def generate_account_id() -> str:
    stamp = datetime.now().strftime("%y%m%d%H%M")
    return f"PA{stamp}{secrets.randbelow(9000) + 1000}"


def create_or_load_account(payload: dict[str, object]) -> tuple[dict[str, str], bool]:
    name = str(payload.get("name", "")).strip()
    phone = str(payload.get("phone", "")).strip()
    email = str(payload.get("email", "")).strip()
    aadhaar = str(payload.get("aadhaar", "")).strip()
    address = str(payload.get("address", "")).strip()
    captcha_code = str(payload.get("captcha_code", "")).strip()
    captcha_answer = str(payload.get("captcha_answer", "")).strip()

    if not name or not phone:
        raise ValueError("Passenger name and phone are required.")
    if not re.fullmatch(r"[0-9+\-\s]{8,15}", phone):
        raise ValueError("Enter a valid phone number.")
    if email and "@" not in email:
        raise ValueError("Enter a valid email address.")
    if not captcha_code or not captcha_answer or captcha_code != captcha_answer:
        raise ValueError("Captcha code does not match.")

    aadhaar_digits = re.sub(r"\D", "", aadhaar)
    if aadhaar and not re.fullmatch(r"\d{12}", aadhaar_digits):
        raise ValueError("Enter a valid 12 digit Aadhaar number.")

    accounts = read_accounts()
    existing = next((account for account in accounts if normalize(account.get("phone")) == normalize(phone)), None)
    if existing:
        updated = False
        if name and existing.get("name") != name:
            existing["name"] = name
            updated = True
        if email and existing.get("email") != email:
            existing["email"] = email
            updated = True
        if aadhaar_digits:
            if not re.fullmatch(r"\d{12}", aadhaar_digits):
                raise ValueError("Enter a valid 12 digit Aadhaar number.")
            aadhaar_masked = masked_aadhaar(aadhaar_digits)
            if existing.get("aadhaar_masked") != aadhaar_masked:
                existing["aadhaar_masked"] = aadhaar_masked
                updated = True
        if address and existing.get("address") != address:
            existing["address"] = address
            updated = True
        if updated:
            with ACCOUNTS_FILE.open("w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=ACCOUNT_FIELDS)
                writer.writeheader()
                writer.writerows(accounts)
        return public_account(existing), False

    if not re.fullmatch(r"\d{12}", aadhaar_digits):
        raise ValueError("First-time account creation needs a valid 12 digit Aadhaar number.")
    if not address:
        raise ValueError("First-time account creation needs an address.")

    account = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "account_id": generate_account_id(),
        "name": name,
        "phone": phone,
        "email": email,
        "aadhaar_masked": masked_aadhaar(aadhaar_digits),
        "address": address,
    }
    ensure_account_file()
    with ACCOUNTS_FILE.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=ACCOUNT_FIELDS)
        writer.writerow(account)
    return public_account(account), True


def booked_count(train_no: str, travel_date: str, class_code: str) -> int:
    count = 0
    for booking in read_bookings():
        if (
            booking.get("train_no") == train_no
            and booking.get("travel_date") == travel_date
            and booking.get("class_code") == class_code
        ):
            count += int(booking.get("passenger_count") or 0)
    return count


def train_response(train: dict[str, object], from_station: str, to_station: str, travel_date: str) -> dict[str, object]:
    route = train["route"]
    selected_from = from_station or route[0]
    selected_to = to_station or route[-1]
    classes: dict[str, object] = {}

    for code, item in train["classes"].items():
        available = max(0, item["seats"] - booked_count(train["number"], travel_date, code))
        fare = discounted_fare(item["fare"])
        classes[code] = {
            "name": item["name"],
            "fare": fare,
            "tatkal_fare": tatkal_fare(fare),
            "available": available,
            "coach_position": train_coach_position(train["number"], code),
        }

    tracking = live_tracking(train)
    return {
        "number": train["number"],
        "name": train["name"],
        "from_station": selected_from,
        "to_station": selected_to,
        "departure": train["departure"],
        "arrival": train["arrival"],
        "duration": train["duration"],
        "days": train["days"],
        "route_summary": " - ".join(route),
        "unreserved_fare": unreserved_fare(train, selected_from, selected_to),
        "platform_number": tracking["platform_number"],
        "coach_position": tracking["coach_position"],
        "live_status": tracking["status"],
        "current_station": tracking["current_station"],
        "next_station": tracking["next_station"],
        "delay_minutes": tracking["delay_minutes"],
        "progress": tracking["progress"],
        "classes": classes,
    }


def search_trains(from_station: str, to_station: str, travel_date: str) -> list[dict[str, object]]:
    results = []
    for train in TRAINS:
        if from_station and normalize(from_station) not in [normalize(station) for station in train["route"]]:
            continue
        if to_station and normalize(to_station) not in [normalize(station) for station in train["route"]]:
            continue
        if from_station and to_station and not route_can_travel(train, from_station, to_station):
            continue
        results.append(train_response(train, from_station, to_station, travel_date))
    return results


def generate_pnr() -> str:
    stamp = datetime.now().strftime("%y%m%d%H%M")
    return f"RS{stamp}{secrets.randbelow(9000) + 1000}"


PAYMENT_METHODS = {
    "upi": "UPI ID",
    "paytm": "Paytm",
    "phonepe": "PhonePe",
    "gpay": "GPay",
    "card": "Card",
}


def generate_payment_ref() -> str:
    stamp = datetime.now().strftime("%y%m%d")
    return f"PAY{stamp}{secrets.randbelow(900000) + 100000}"


def clean_payment(payload: dict[str, object]) -> tuple[str, str]:
    method = str(payload.get("payment_method", "upi")).strip().lower()
    detail = str(payload.get("payment_detail", "")).strip()

    if method not in PAYMENT_METHODS:
        raise ValueError("Choose a valid payment method.")
    if not detail:
        raise ValueError("Enter payment details.")
    if method == "card" and len(re.sub(r"\D", "", detail)) < 12:
        raise ValueError("Enter a valid card number.")
    if method == "phonepe" and len(detail) < 6:
        raise ValueError(f"{PHONEPE_PAYMENT_INSTRUCTION} Use a valid transaction/reference ID.")
    if method != "card" and len(detail) < 4:
        raise ValueError("Enter valid payment details.")

    if method == "card":
        digits = re.sub(r"\D", "", detail)
        detail = f"Card ending {digits[-4:]}"
    elif method == "phonepe":
        detail = f"Receiver {PHONEPE_RECEIVER_NUMBER}; ref {detail}"
    return method, detail


def payment_status_for(method: str) -> str:
    if method == "phonepe":
        return "Pending PhonePe verification"
    return "Paid"


def generate_food_order_id() -> str:
    stamp = datetime.now().strftime("%y%m%d%H%M")
    return f"FD{stamp}{secrets.randbelow(9000) + 1000}"


def food_menu_map() -> dict[str, dict[str, object]]:
    return {str(item["id"]): item for item in FOOD_MENU}


def food_delivery_stations(booking: dict[str, str]) -> list[str]:
    train = find_train(booking.get("train_no", ""))
    if not train:
        return []

    route = list(train["route"])
    from_station = normalize(booking.get("from_station"))
    to_station = normalize(booking.get("to_station"))
    normalized_route = [normalize(station) for station in route]

    if from_station in normalized_route and to_station in normalized_route:
        start = normalized_route.index(from_station)
        stop = normalized_route.index(to_station)
        if start <= stop:
            return route[start : stop + 1]

    return route


def delivery_time_for_station(booking: dict[str, str], delivery_station: str) -> str:
    train = find_train(booking.get("train_no", ""))
    if not train:
        return "To be confirmed"

    route = list(train["route"])
    normalized_route = [normalize(station) for station in route]
    from_station = normalize(booking.get("from_station"))
    station = normalize(delivery_station)
    try:
        start_index = normalized_route.index(from_station)
    except ValueError:
        start_index = 0
    try:
        station_index = normalized_route.index(station)
    except ValueError:
        station_index = start_index

    try:
        departure = datetime.strptime(
            f"{booking.get('travel_date', date.today().isoformat())} {train['departure']}",
            "%Y-%m-%d %H:%M",
        )
    except ValueError:
        departure = datetime.now()

    offset_minutes = max(0, station_index - start_index) * 45 + 20
    return (departure + timedelta(minutes=offset_minutes)).strftime("%Y-%m-%d %H:%M")


def clean_food_items(items: object) -> tuple[list[dict[str, object]], int, int]:
    if not isinstance(items, list):
        raise ValueError("Choose at least one food item.")

    menu = food_menu_map()
    grouped: dict[str, int] = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        item_id = str(item.get("id", "")).strip()
        try:
            quantity = int(item.get("quantity", 0))
        except (TypeError, ValueError):
            raise ValueError("Enter a valid food quantity.")
        if quantity <= 0:
            continue
        if quantity > 10:
            raise ValueError("Maximum 10 quantity allowed for one menu item.")
        if item_id not in menu:
            raise ValueError("Choose a valid food item.")
        grouped[item_id] = grouped.get(item_id, 0) + quantity

    cleaned = []
    total_quantity = 0
    total_amount = 0
    for item_id, quantity in grouped.items():
        menu_item = menu[item_id]
        price = int(menu_item["price"])
        line_total = price * quantity
        total_quantity += quantity
        total_amount += line_total
        cleaned.append(
            {
                "id": item_id,
                "name": str(menu_item["name"]),
                "price": price,
                "quantity": quantity,
                "line_total": line_total,
            }
        )

    if not cleaned:
        raise ValueError("Choose at least one food item.")

    return cleaned, total_quantity, total_amount


def clean_passengers(passengers: object) -> list[dict[str, str]]:
    if not isinstance(passengers, list):
        return []

    cleaned = []
    for passenger in passengers[:6]:
        if not isinstance(passenger, dict):
            continue
        name = str(passenger.get("name", "")).strip()
        age = str(passenger.get("age", "")).strip()
        gender = str(passenger.get("gender", "")).strip()
        preference = str(passenger.get("preference", "any")).strip()
        if name and age and gender:
            cleaned.append({"name": name, "age": age, "gender": gender, "preference": preference})
    return cleaned


def validate_future_date(value: str) -> bool:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date() >= date.today()
    except ValueError:
        return False


def create_booking(payload: dict[str, object]) -> dict[str, object]:
    ticket_type = str(payload.get("ticket_type", "reserved")).strip().lower()
    if ticket_type not in {"reserved", "tatkal", "unreserved", "platform"}:
        raise ValueError("Choose a valid ticket type.")

    account_id = str(payload.get("account_id", "")).strip()
    contact_name = str(payload.get("contact_name", "")).strip()
    contact_phone = str(payload.get("contact_phone", "")).strip()
    payment_method, payment_detail = clean_payment(payload)
    payment_ref = generate_payment_ref()
    passengers = clean_passengers(payload.get("passengers"))

    if not contact_name or not contact_phone:
        raise ValueError("Contact name and phone are required.")
    if not passengers:
        raise ValueError("Add at least one passenger.")
    if account_id:
        account = next((item for item in read_accounts() if item.get("account_id") == account_id), None)
        if not account:
            raise ValueError("Create or load a passenger account again.")

    if ticket_type == "platform":
        platform_station = str(payload.get("platform_station", "")).strip()
        if not platform_station:
            raise ValueError("Choose a platform station.")

        valid_until = (datetime.now() + timedelta(hours=2)).strftime("%Y-%m-%d %H:%M")
        total_fare = discounted_fare(PLATFORM_TICKET_BASE_FARE) * len(passengers)
        passengers = _allot_passenger_seats_sequentially(passengers, "PF")
        booking = {
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "account_id": account_id,
            "pnr": generate_pnr(),
            "ticket_type": "Platform",
            "train_no": "",
            "train_name": "",
            "from_station": "",
            "to_station": "",
            "platform_station": platform_station,
            "valid_until": valid_until,
            "travel_date": date.today().isoformat(),
            "class_code": "PF",
            "class_name": "Platform Entry",
            "passenger_count": str(len(passengers)),
            "total_fare": str(total_fare),
            "contact_name": contact_name,
            "contact_phone": contact_phone,
            "payment_method": payment_method,
            "payment_detail": payment_detail,
            "payment_status": payment_status_for(payment_method),
            "payment_ref": payment_ref,
            "boarding_platform": train_platform(platform_station),
            "cancellation_status": "",
            "coach_position": "Platform entry gate",
            "passengers_json": json.dumps(passengers),
        }

        ensure_booking_file()
        with BOOKINGS_FILE.open("a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=BOOKING_FIELDS)
            writer.writerow(booking)

        return public_booking(booking)

    train_no = str(payload.get("train_no", "")).strip()
    train = find_train(train_no)
    if not train:
        raise ValueError("Please select a valid train.")

    from_station = str(payload.get("from", "")).strip()
    to_station = str(payload.get("to", "")).strip()
    travel_date = str(payload.get("date", "")).strip()
    class_code = str(payload.get("class_code", "")).strip()

    if not route_can_travel(train, from_station, to_station):
        raise ValueError("Selected train does not travel on this route.")
    if not validate_future_date(travel_date):
        raise ValueError("Choose today or a future journey date.")
    if ticket_type == "tatkal":
        validate_tatkal_window(train, travel_date)

    if ticket_type == "unreserved":
        class_code = "UR"
        class_name = "Unreserved General"
        total_fare = unreserved_fare(train, from_station, to_station) * len(passengers)
    else:
        if class_code not in train["classes"]:
            raise ValueError("Choose a valid travel class.")

        class_info = train["classes"][class_code]
        seat_start_index = booked_count(train_no, travel_date, class_code)
        available = class_info["seats"] - len(get_booked_seat_indices(train_no, travel_date, class_code))
        if available < len(passengers):
            raise ValueError(f"Only {max(0, available)} seats are available in this class.")

        if ticket_type == "tatkal":
            class_name = f"Tatkal {class_info['name']}"
            total_fare = tatkal_fare(discounted_fare(class_info["fare"])) * len(passengers)
        else:
            class_name = class_info["name"]
            total_fare = discounted_fare(class_info["fare"]) * len(passengers)

    boarding_platform = train_platform(train["number"])
    coach_position = train_coach_position(train["number"], class_code)
    passengers = allot_passenger_seats(passengers, class_code, train["number"], travel_date)
    booking = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "account_id": account_id,
        "pnr": generate_pnr(),
        "ticket_type": "Unreserved" if ticket_type == "unreserved" else "Tatkal" if ticket_type == "tatkal" else "Reserved",
        "train_no": train["number"],
        "train_name": train["name"],
        "from_station": from_station,
        "to_station": to_station,
        "platform_station": "",
        "valid_until": "",
        "travel_date": travel_date,
        "class_code": class_code,
        "class_name": class_name,
        "passenger_count": str(len(passengers)),
        "total_fare": str(total_fare),
        "contact_name": contact_name,
        "contact_phone": contact_phone,
        "payment_method": payment_method,
        "payment_detail": payment_detail,
        "payment_status": payment_status_for(payment_method),
        "payment_ref": payment_ref,
        "boarding_platform": boarding_platform,
        "cancellation_status": "",
        "coach_position": coach_position,
        "passengers_json": json.dumps(passengers),
    }

    ensure_booking_file()
    with BOOKINGS_FILE.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=BOOKING_FIELDS)
        writer.writerow(booking)

    return public_booking(booking)


def create_food_order(payload: dict[str, object]) -> dict[str, object]:
    pnr = str(payload.get("pnr", "")).strip().upper()
    if not pnr:
        raise ValueError("Enter a PNR number.")

    booking = find_booking_by_pnr(pnr)
    if not booking:
        raise ValueError("PNR not found.")
    if booking.get("ticket_type") == "Platform" or not booking.get("train_no"):
        raise ValueError("Food orders need a train journey PNR.")

    stations = food_delivery_stations(booking)
    delivery_station_input = str(payload.get("delivery_station", "")).strip()
    delivery_station = next(
        (station for station in stations if normalize(station) == normalize(delivery_station_input)),
        "",
    )
    if not delivery_station:
        raise ValueError("Choose a delivery station from your train route.")

    contact_name = str(payload.get("contact_name") or booking.get("contact_name") or "").strip()
    contact_phone = str(payload.get("contact_phone") or booking.get("contact_phone") or "").strip()
    seat_note = str(payload.get("seat_note", "")).strip()[:80]
    if not contact_name or not contact_phone:
        raise ValueError("Contact name and phone are required.")
    if not re.fullmatch(r"[0-9+\-\s]{8,15}", contact_phone):
        raise ValueError("Enter a valid phone number.")

    items, item_count, total_amount = clean_food_items(payload.get("items"))
    payment_method, payment_detail = clean_payment(payload)
    payment_ref = generate_payment_ref()

    order = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "order_id": generate_food_order_id(),
        "pnr": pnr,
        "train_no": booking.get("train_no", ""),
        "train_name": booking.get("train_name", ""),
        "delivery_station": delivery_station,
        "delivery_time": delivery_time_for_station(booking, delivery_station),
        "contact_name": contact_name,
        "contact_phone": contact_phone,
        "seat_note": seat_note,
        "items_json": json.dumps(items),
        "item_count": str(item_count),
        "total_amount": str(total_amount),
        "payment_method": payment_method,
        "payment_detail": payment_detail,
        "payment_status": payment_status_for(payment_method),
        "payment_ref": payment_ref,
        "order_status": "Confirmed",
    }

    ensure_food_order_file()
    with FOOD_ORDERS_FILE.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FOOD_ORDER_FIELDS)
        writer.writerow(order)

    return public_food_order(order)


def cancel_booking(pnr: str) -> dict[str, str]:
    pnr = pnr.strip().upper()
    if not pnr:
        raise ValueError("PNR is required for cancellation.")

    bookings = read_bookings()
    booking_to_cancel = next((b for b in bookings if b.get("pnr", "").upper() == pnr), None)

    if not booking_to_cancel:
        raise ValueError("Booking not found.")
    if booking_to_cancel.get("cancellation_status"):
        raise ValueError("This ticket has already been cancelled.")

    booking_to_cancel["cancellation_status"] = f"Cancelled on {datetime.now().isoformat(timespec='seconds')}"
    with BOOKINGS_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=BOOKING_FIELDS)
        writer.writeheader()
        writer.writerows(bookings)
    return booking_to_cancel

def public_booking(booking: dict[str, str]) -> dict[str, object]:
    payment_method = booking.get("payment_method", "")
    passengers = public_passengers_for_booking(booking)
    pnr = booking["pnr"]
    return {
        "account_id": booking.get("account_id", ""),
        "pnr": pnr,
        "ticket_type": booking.get("ticket_type") or "Reserved",
        "train_no": booking.get("train_no", ""),
        "train_name": booking.get("train_name", ""),
        "from_station": booking.get("from_station", ""),
        "to_station": booking.get("to_station", ""),
        "platform_station": booking.get("platform_station", ""),
        "valid_until": booking.get("valid_until", ""),
        "travel_date": booking.get("travel_date", ""),
        "class_name": booking.get("class_name", ""),
        "passenger_count": int(booking.get("passenger_count") or 0),
        "total_fare": int(booking.get("total_fare") or 0),
        "contact_name": booking.get("contact_name", ""),
        "contact_phone": booking.get("contact_phone", ""),
        "payment_method": payment_method,
        "payment_method_label": PAYMENT_METHODS.get(payment_method, payment_method or "Payment"),
        "payment_detail": booking.get("payment_detail", ""),
        "payment_status": booking.get("payment_status", "Paid"),
        "payment_ref": booking.get("payment_ref", ""),
        "boarding_platform": booking.get("boarding_platform", ""),
        "cancellation_status": booking.get("cancellation_status", ""),
        "coach_position": booking.get("coach_position", ""),
        "passengers": passengers,
        "ticket_url": f"/ticket?pnr={quote(pnr)}",
        "delivery_stations": food_delivery_stations(booking),
    }


def public_food_order(order: dict[str, str]) -> dict[str, object]:
    payment_method = order.get("payment_method", "")
    try:
        items = json.loads(order.get("items_json", "[]"))
    except json.JSONDecodeError:
        items = []

    return {
        "created_at": order.get("created_at", ""),
        "order_id": order.get("order_id", ""),
        "pnr": order.get("pnr", ""),
        "train_no": order.get("train_no", ""),
        "train_name": order.get("train_name", ""),
        "delivery_station": order.get("delivery_station", ""),
        "delivery_time": order.get("delivery_time", ""),
        "contact_name": order.get("contact_name", ""),
        "contact_phone": order.get("contact_phone", ""),
        "seat_note": order.get("seat_note", ""),
        "items": items,
        "item_count": int(order.get("item_count") or 0),
        "total_amount": int(order.get("total_amount") or 0),
        "payment_method": payment_method,
        "payment_method_label": PAYMENT_METHODS.get(payment_method, payment_method or "Payment"),
        "payment_detail": order.get("payment_detail", ""),
        "payment_status": order.get("payment_status", "Paid"),
        "payment_ref": order.get("payment_ref", ""),
        "order_status": order.get("order_status", "Confirmed"),
    }


class TrainBookingHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)

        if parsed.path == "/":
            self.render_page("RailSwift Ticket Booking", HOME_PAGE_CONTENT, "home")
            return

        if parsed.path == "/tracking":
            self.render_page("Live Train Tracking", TRACKING_PAGE_CONTENT, "tracking")
            return

        if parsed.path == "/food":
            self.render_page("Order Food By PNR", FOOD_PAGE_CONTENT, "food")
            return

        if parsed.path == "/account":
            self.render_page("Account & Bookings", ACCOUNT_PAGE_CONTENT, "account")
            return

        if parsed.path == "/ticket":
            pnr = query.get("pnr", [""])[0].strip().upper()
            booking = find_booking_by_pnr(pnr) if pnr else None
            self.send_html(render_ticket_page(booking), 200 if booking else 404)
            return

        if parsed.path == "/api/trains":
            travel_date = query.get("date", [date.today().isoformat()])[0] or date.today().isoformat()
            trains = search_trains(
                query.get("from", [""])[0],
                query.get("to", [""])[0],
                travel_date,
            )
            self.send_json({"ok": True, "trains": trains})
            return

        if parsed.path == "/api/train-details":
            train_no = query.get("train_no", [""])[0].strip()
            travel_date = query.get("date", [date.today().isoformat()])[0] or date.today().isoformat()
            train = find_train(train_no)
            if not train:
                self.send_json({"ok": False, "message": "Train not found."}, 404)
                return
            from_station = query.get("from", [""])[0]
            to_station = query.get("to", [""])[0]
            response = train_response(train, from_station, to_station, travel_date)
            self.send_json({"ok": True, "train": response})
            return

        if parsed.path == "/api/booking":
            pnr = query.get("pnr", [""])[0].strip().upper()
            booking = find_booking_by_pnr(pnr)
            if not booking:
                self.send_json({"ok": False, "message": "PNR not found."}, 404)
                return
            self.send_json({"ok": True, "booking": public_booking(booking)})
            return

        if parsed.path == "/api/live-train":
            train_no = query.get("train_no", [""])[0].strip()
            train = find_train(train_no)
            if not train:
                self.send_json({"ok": False, "message": "Train not found."}, 404)
                return
            self.send_json({"ok": True, "train": train_response(train, "", "", date.today().isoformat()), "tracking": live_tracking(train)})
            return

        if parsed.path == "/api/account/history":
            account_id = query.get("account_id", [""])[0].strip()
            phone = query.get("phone", [""])[0].strip()
            bookings = []
            for booking in read_bookings():
                if account_id and booking.get("account_id") == account_id:
                    bookings.append(public_booking(booking))
                elif phone and normalize(booking.get("contact_phone")) == normalize(phone):
                    bookings.append(public_booking(booking))
            bookings.sort(key=lambda item: str(item.get("pnr", "")), reverse=True)
            self.send_json({"ok": True, "bookings": bookings})
            return

        if parsed.path == "/api/food-orders":
            pnr = query.get("pnr", [""])[0].strip().upper()
            orders = []
            for order in read_food_orders():
                if pnr and order.get("pnr", "").upper() != pnr:
                    continue
                orders.append(public_food_order(order))
            orders.sort(key=lambda item: str(item.get("created_at", "")), reverse=True)
            self.send_json({"ok": True, "orders": orders})
            return

        self.send_error(404, "Page not found")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path not in {"/api/book", "/api/account", "/api/food-order", "/api/cancel-booking"}:
            self.send_error(404, "API route not found")
            return

        try:
            if parsed.path == "/api/cancel-booking":
                query = parse_qs(parsed.query)
                pnr = query.get("pnr", [""])[0]
                cancelled_booking = cancel_booking(pnr)
                self.send_json({"ok": True, "booking": public_booking(cancelled_booking)})
                return

            payload = self.read_json_payload()
            if parsed.path == "/api/account":
                account, created = create_or_load_account(payload)
                self.send_json({"ok": True, "created": created, "account": account})
                return
            if parsed.path == "/api/food-order":
                order = create_food_order(payload)
                self.send_json({"ok": True, "order": order})
                return

            # This handles /api/book
            booking = create_booking(payload)
            self.send_json({"ok": True, "booking": booking})
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            self.send_json({"ok": False, "message": str(error)}, 400)
            return

    def read_json_payload(self) -> dict[str, object]:
        content_length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(content_length).decode("utf-8")
        payload = json.loads(raw_body or "{}")
        if not isinstance(payload, dict):
            raise ValueError("Request body must be a JSON object.")
        return payload

    def send_html(self, html: str, status: int = 200) -> None:
        encoded = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)

    def send_json(self, payload: dict[str, object], status: int = 200) -> None:
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)

    def render_page(self, title: str, content: str, page_name: str) -> None:
        page_script = get_page_script(page_name)
        html = (
            HTML_LAYOUT.format(title=title, content=content, page_script=page_script)
            .replace("__STATION_OPTIONS__", station_options())
            .replace("__MIN_DATE__", date.today().isoformat())
            .replace("__TATKAL_MAX_DATE__", (date.today() + timedelta(days=TATKAL_OPEN_DAYS)).isoformat())
            .replace("__FOOD_MENU_JSON__", json.dumps(FOOD_MENU))
            .replace("__PHONEPE_RECEIVER_NUMBER__", PHONEPE_RECEIVER_NUMBER)
            .replace("__PHONEPE_PAYMENT_INSTRUCTION__", PHONEPE_PAYMENT_INSTRUCTION)
            .replace("__PLATFORM_TICKET_FARE__", str(discounted_fare(PLATFORM_TICKET_BASE_FARE)))
        )
        self.send_html(html)

    def log_message(self, format: str, *args: object) -> None:
        print(f"{self.address_string()} - {format % args}")


class TrainBookingServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 100


def run(host: str = "0.0.0.0", port: int = 8080) -> None:
    ensure_booking_file()
    ensure_account_file()
    ensure_food_order_file()
    mimetypes.add_type("text/html", ".html")
    server = TrainBookingServer((host, port), TrainBookingHandler)
    display_host = "0.0.0.0" if host in {"0.0.0.0", "::"} else host
    print(f"Train ticket booking website running at http://{display_host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the train ticket booking website.")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", default=8080, type=int)
    args = parser.parse_args()
    run(args.host, args.port)
