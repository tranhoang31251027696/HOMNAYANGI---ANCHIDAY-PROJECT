# -*- coding: utf-8 -*-

import numpy as np
import skfuzzy as fuzz
import skfuzzy.control as ctrl
import requests
import time
import unicodedata
from geopy.distance import geodesic
import streamlit as st

LOCATIONIQ_API_KEY = "pk.eb40b53e9d61d7fe10499162a098f0f6"
GEOAPIFY_API_KEY = "8e41ba13c9b847a383eefe528968d4b0"

# Biến đầu vào
budget = ctrl.Antecedent(np.arange(0, 2001000, 1000), 'budget')
hungerlv = ctrl.Antecedent(np.arange(0, 11, 1), 'hunger_level')
weather = ctrl.Antecedent(np.arange(0, 11, 1), 'weather')
timeavail = ctrl.Antecedent(np.arange(0, 60.5, 0.5), 'time_available')
healthgoal = ctrl.Antecedent(np.arange(0, 11, 1), 'health_goal')

# Biến đầu ra
price = ctrl.Consequent(np.arange(0, 2001000, 1000), 'price')
calories = ctrl.Consequent(np.arange(0, 1001, 1), 'calories')
restaurant = ctrl.Consequent(np.arange(0, 11, 1), 'restaurant')

# Loại bữa ăn
snack_score = ctrl.Consequent(np.arange(0, 11, 1), 'snack')
fastfood_score = ctrl.Consequent(np.arange(0, 11, 1), 'fast_food')
fullmeal_score = ctrl.Consequent(np.arange(0, 11, 1), 'full_meal')
healthymeal_score = ctrl.Consequent(np.arange(0, 11, 1), 'healthy_meal')

# Ẩm thực
vn_score = ctrl.Consequent(np.arange(0, 11, 1), 'vietnamese')
jp_score = ctrl.Consequent(np.arange(0, 11, 1), 'japanese')
kr_score = ctrl.Consequent(np.arange(0, 11, 1), 'korean')
wt_score = ctrl.Consequent(np.arange(0, 11, 1), 'western')
drink_score = ctrl.Consequent(np.arange(0, 11, 1), 'drink')
dessert_score = ctrl.Consequent(np.arange(0, 11, 1), 'dessert')

# Hàm thành viên
budget['very_low'] = fuzz.trapmf(budget.universe, [0, 0, 30000, 50000])
budget['low'] = fuzz.trimf(budget.universe, [30000, 60000, 100000])
budget['medium'] = fuzz.trimf(budget.universe, [80000, 150000, 300000])
budget['high'] = fuzz.trimf(budget.universe, [250000, 500000, 800000])
budget['very_high'] = fuzz.trapmf(budget.universe, [600000, 1000000, 2000000, 2000000])

hungerlv['light'] = fuzz.trapmf(hungerlv.universe, [0, 0, 1, 2])
hungerlv['hungry'] = fuzz.trimf(hungerlv.universe, [1, 3, 5])
hungerlv['very_hungry'] = fuzz.trimf(hungerlv.universe, [4, 6, 8])
hungerlv['starving'] = fuzz.trapmf(hungerlv.universe, [7, 9, 10, 10])

weather['hot'] = fuzz.trapmf(weather.universe, [0, 0, 1, 2])
weather['normal'] = fuzz.trimf(weather.universe, [1, 3, 5])
weather['cold'] = fuzz.trimf(weather.universe, [4, 6, 8])
weather['rainy'] = fuzz.trapmf(weather.universe, [7, 9, 10, 10])

timeavail['very_short'] = fuzz.trapmf(timeavail.universe, [0, 0, 10, 15])
timeavail['short'] = fuzz.trimf(timeavail.universe, [10, 20, 30])
timeavail['medium'] = fuzz.trimf(timeavail.universe, [25, 40, 50])
timeavail['long'] = fuzz.trimf(timeavail.universe, [45, 50, 60.5])

healthgoal['diet'] = fuzz.trapmf(healthgoal.universe, [0, 0, 2, 4])
healthgoal['balanced'] = fuzz.trimf(healthgoal.universe, [3, 5, 7])
healthgoal['bulking'] = fuzz.trapmf(healthgoal.universe, [6, 8, 9, 10])

price['cheap'] = fuzz.trapmf(price.universe, [0, 0, 40000, 80000])
price['moderate'] = fuzz.trimf(price.universe, [60000, 150000, 350000])
price['expensive'] = fuzz.trapmf(price.universe, [250000, 800000, 2000000, 2000000])

calories['low'] = fuzz.trapmf(calories.universe, [0, 0, 100, 400])
calories['medium'] = fuzz.trimf(calories.universe, [300, 500, 700])
calories['high'] = fuzz.trapmf(calories.universe, [600, 800, 1000, 1000])

score_vars = [
    restaurant, snack_score, fastfood_score, fullmeal_score, healthymeal_score,
    vn_score, jp_score, kr_score, wt_score, drink_score, dessert_score
]
for var in score_vars:
    var['low'] = fuzz.trapmf(var.universe, [0, 0, 2, 4])
    var['medium'] = fuzz.trimf(var.universe, [3, 5, 7])
    var['high'] = fuzz.trapmf(var.universe, [6, 8, 10, 10])

# Luật fuzzy
price_rule = [
    ctrl.Rule(budget['very_low'], price['cheap']),
    ctrl.Rule(budget['low'], price['cheap']),
    ctrl.Rule(budget['medium'], price['moderate']),
    ctrl.Rule(budget['high'], price['expensive']),
    ctrl.Rule(budget['very_high'], price['expensive']),
]

calories_rule = [
    ctrl.Rule(hungerlv['light'], calories['low']),
    ctrl.Rule(hungerlv['hungry'], calories['medium']),
    ctrl.Rule(hungerlv['very_hungry'], calories['high']),
    ctrl.Rule(hungerlv['starving'], calories['high']),
    ctrl.Rule(healthgoal['bulking'] & hungerlv['hungry'], calories['high']),
    ctrl.Rule(healthgoal['diet'], calories['low']),
]

snack_rule = [
    ctrl.Rule(hungerlv['light'] & timeavail['very_short'], snack_score['high']),
    ctrl.Rule(hungerlv['light'] & budget['very_low'], snack_score['high']),
    ctrl.Rule(hungerlv['light'] & timeavail['short'], snack_score['medium']),
    ctrl.Rule(hungerlv['hungry'] & timeavail['very_short'], snack_score['medium']),
    ctrl.Rule(hungerlv['very_hungry'], snack_score['low']),
    ctrl.Rule(hungerlv['starving'], snack_score['low']),
    ctrl.Rule(hungerlv['hungry'] & timeavail['medium'], snack_score['low']),
]

fastfood_rule = [
    ctrl.Rule(hungerlv['hungry'] & timeavail['very_short'], fastfood_score['high']),
    ctrl.Rule(hungerlv['hungry'] & timeavail['short'] & budget['low'], fastfood_score['high']),
    ctrl.Rule(hungerlv['very_hungry'] & timeavail['very_short'], fastfood_score['high']),
    ctrl.Rule(hungerlv['very_hungry'] & timeavail['short'], fastfood_score['medium']),
    ctrl.Rule(budget['very_low'] & hungerlv['hungry'], fastfood_score['medium']),
    ctrl.Rule(healthgoal['diet'], fastfood_score['low']),
    ctrl.Rule(hungerlv['light'], fastfood_score['low']),
]

fullmeal_rule = [
    ctrl.Rule(hungerlv['very_hungry'] & timeavail['medium'], fullmeal_score['high']),
    ctrl.Rule(hungerlv['starving'] & timeavail['medium'], fullmeal_score['high']),
    ctrl.Rule(hungerlv['starving'] & timeavail['long'], fullmeal_score['high']),
    ctrl.Rule(hungerlv['very_hungry'] & timeavail['long'] & budget['medium'], fullmeal_score['high']),
    ctrl.Rule(hungerlv['hungry'] & timeavail['medium'], fullmeal_score['medium']),
    ctrl.Rule(hungerlv['very_hungry'] & timeavail['short'], fullmeal_score['medium']),
    ctrl.Rule(timeavail['very_short'], fullmeal_score['low']),
    ctrl.Rule(timeavail['short'], fullmeal_score['low']),
    ctrl.Rule(hungerlv['hungry'] & timeavail['very_short'], fullmeal_score['low']),
    ctrl.Rule(hungerlv['starving'] & timeavail['very_short'], fullmeal_score['low']),
]

healthymeal_rule = [
    ctrl.Rule(healthgoal['diet'] & timeavail['medium'], healthymeal_score['high']),
    ctrl.Rule(healthgoal['diet'] & timeavail['long'], healthymeal_score['high']),
    ctrl.Rule(healthgoal['balanced'] & timeavail['medium'], healthymeal_score['medium']),
    ctrl.Rule(healthgoal['balanced'] & timeavail['long'], healthymeal_score['high']),
    ctrl.Rule(healthgoal['bulking'] & hungerlv['starving'], healthymeal_score['low']),
    ctrl.Rule(timeavail['very_short'], healthymeal_score['low']),
    ctrl.Rule(healthgoal['diet'] & timeavail['short'], healthymeal_score['medium']),
    ctrl.Rule(healthgoal['balanced'] & timeavail['short'], healthymeal_score['low']),
    ctrl.Rule(healthgoal['bulking'], healthymeal_score['low']),
]

vietnamese_rule = [
    ctrl.Rule(budget['very_low'], vn_score['high']),
    ctrl.Rule(budget['low'] & weather['hot'], vn_score['high']),
    ctrl.Rule(weather['rainy'] & budget['low'], vn_score['high']),
    ctrl.Rule(budget['medium'] & timeavail['medium'], vn_score['medium']),
    ctrl.Rule(budget['very_high'], vn_score['low']),
    ctrl.Rule(budget['low'] & weather['normal'], vn_score['medium']),
    ctrl.Rule(budget['low'] & weather['cold'], vn_score['medium']),
    ctrl.Rule(budget['medium'] & weather['hot'], vn_score['medium']),
]

japanese_rule = [
    ctrl.Rule(budget['medium'] & healthgoal['balanced'], jp_score['medium']),
    ctrl.Rule(budget['high'] & healthgoal['diet'], jp_score['high']),
    ctrl.Rule(budget['high'] & healthgoal['balanced'], jp_score['high']),
    ctrl.Rule(budget['very_low'], jp_score['low']),
    ctrl.Rule(weather['cold'] & budget['medium'], jp_score['medium']),
    ctrl.Rule(budget['low'], jp_score['low']),
    ctrl.Rule(budget['high'] & healthgoal['bulking'], jp_score['medium']),
]

korean_rule = [
    ctrl.Rule(weather['cold'] & budget['medium'], kr_score['medium']),
    ctrl.Rule(weather['rainy'] & hungerlv['very_hungry'], kr_score['high']),
    ctrl.Rule(weather['cold'] & hungerlv['starving'], kr_score['high']),
    ctrl.Rule(healthgoal['bulking'] & budget['medium'], kr_score['medium']),
    ctrl.Rule(budget['very_low'], kr_score['low']),
    ctrl.Rule(budget['low'], kr_score['low']),
    ctrl.Rule(weather['hot'], kr_score['low']),
    ctrl.Rule(weather['rainy'] & budget['medium'], kr_score['medium']),
]

western_rule = [
    ctrl.Rule(budget['high'], wt_score['high']),
    ctrl.Rule(budget['very_high'], wt_score['high']),
    ctrl.Rule(budget['medium'] & hungerlv['very_hungry'], wt_score['medium']),
    ctrl.Rule(healthgoal['bulking'] & budget['high'], wt_score['high']),
    ctrl.Rule(budget['very_low'], wt_score['low']),
    ctrl.Rule(budget['low'], wt_score['low']),
    ctrl.Rule(budget['medium'] & hungerlv['hungry'], wt_score['low']),
]

drink_rule = [
    ctrl.Rule(hungerlv['light'] & weather['hot'], drink_score['high']),
    ctrl.Rule(timeavail['very_short'] & hungerlv['light'], drink_score['high']),
    ctrl.Rule(weather['hot'] & timeavail['short'], drink_score['medium']),
    ctrl.Rule(hungerlv['starving'], drink_score['low']),
    ctrl.Rule(healthgoal['diet'] & hungerlv['light'], drink_score['medium']),
    ctrl.Rule(hungerlv['very_hungry'], drink_score['low']),
    ctrl.Rule(hungerlv['hungry'] & weather['normal'], drink_score['low']),
    ctrl.Rule(hungerlv['hungry'] & weather['cold'], drink_score['low']),
]

dessert_rule = [
    ctrl.Rule(hungerlv['light'] & budget['medium'], dessert_score['high']),
    ctrl.Rule(hungerlv['light'] & weather['hot'], dessert_score['medium']),
    ctrl.Rule(hungerlv['light'] & weather['normal'], dessert_score['medium']),
    ctrl.Rule(hungerlv['starving'], dessert_score['low']),
    ctrl.Rule(budget['very_low'], dessert_score['low']),
    ctrl.Rule(hungerlv['very_hungry'], dessert_score['low']),
    ctrl.Rule(hungerlv['hungry'] & budget['low'], dessert_score['low']),
    ctrl.Rule(hungerlv['light'] & weather['rainy'], dessert_score['medium']),
    ctrl.Rule(hungerlv['light'] & weather['cold'], dessert_score['medium']),
]

restaurant_rule = [
    ctrl.Rule(budget['very_low'], restaurant['low']),
    ctrl.Rule(budget['low'], restaurant['low']),
    ctrl.Rule(budget['medium'], restaurant['medium']),
    ctrl.Rule(budget['high'], restaurant['high']),
    ctrl.Rule(budget['very_high'], restaurant['high']),
    ctrl.Rule(timeavail['very_short'] & budget['medium'], restaurant['low']),
    ctrl.Rule(healthgoal['diet'] & budget['medium'], restaurant['medium']),
]

all_rules = (
    price_rule + calories_rule +
    snack_rule + fastfood_rule + fullmeal_rule + healthymeal_rule +
    vietnamese_rule + japanese_rule + korean_rule + western_rule +
    drink_rule + dessert_rule + restaurant_rule
)

food_recommendation_ctrl = ctrl.ControlSystem(all_rules)

def build_fuzzy_system():
    return ctrl.ControlSystemSimulation(food_recommendation_ctrl)

# Geocoding
def get_coordinates(address: str):
    url = "https://us1.locationiq.com/v1/search.php"
    params = {
        "key": LOCATIONIQ_API_KEY,
        "q": address,
        "format": "json",
        "addressdetails": 1,
        "limit": 1,
        "countrycodes": "vn",
        "accept-language": "vi",
    }
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    if not data:
        raise ValueError(f"Không tìm thấy địa chỉ: {address}")
    location = data[0]
    return float(location["lat"]), float(location["lon"]), location["display_name"]

# Thời tiết
@st.cache_data(ttl=600)
def get_weather_score(lat: float, lon: float):
    try:
        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": lat, "longitude": lon,
            "current": "temperature_2m,precipitation,weathercode",
            "timezone": "auto"
        }
        data = requests.get(url, params=params, timeout=10).json()["current"]
        temp   = data["temperature_2m"]
        precip = data["precipitation"]
        code   = data["weathercode"]
        is_rainy = (precip > 0.5) or (51 <= code <= 67) or (80 <= code <= 99)
        if is_rainy:       score = 9.0
        elif temp >= 35:   score = 0.5
        elif temp >= 30:   score = 1.5
        elif temp >= 25:   score = 3.5
        elif temp >= 20:   score = 5.0
        elif temp >= 15:   score = 6.5
        else:              score = 8.0
        label = "🌧️ Mưa" if is_rainy else ("🌡️ Nóng" if temp >= 30 else ("🌤️ Bình thường" if temp >= 20 else "🌨️ Mát/Lạnh"))
        return score, temp, precip, label
    except Exception:
        return 3.5, None, None, "🌤️ Không lấy được thời tiết"

# Tìm kiếm nhà hàng
CUISINE_OSM = {
    "vietnamese": "vietnamese",
    "japanese":   "japanese|sushi|ramen|udon|tempura|okonomiyaki",
    "korean":     "korean|bibimbap|kimchi",
    "western":    "burger|pizza|steak|american|italian|french|mexican|grill",
    "drink":      "coffee|tea|juice|bubble_tea",
    "dessert":    "ice_cream|cake|bakery|patisserie|dessert|chocolate",
}

MEAL_OSM = {
    "snack": "sandwich|kebab|dimsum|bakery|pastry|coffee|tea|snack|street_food|juice|salad",
    "fast_food": "burger|pizza|sandwich|chicken|fried|hotdog|fish_and_chips|tacos|american|mexican",
    "full_meal": "",
    "healthy_meal": "salad|vegetarian|vegan|organic|healthy|bowl|poke|smoothie",
}

def _geoapify_categories(top_cuisine, top_meal, restaurant_score):
    if top_cuisine == "drink":
        return "catering.cafe,catering.bar,catering.pub"
    if top_cuisine == "dessert":
        return "catering.cafe,catering.ice_cream"
    if top_meal == "fast_food" or restaurant_score < 3.5:
        return "catering.fast_food,catering.food_court,catering.restaurant,catering.cafe"
    if top_meal == "snack":
        return "catering.fast_food,catering.cafe,catering.food_court"
    return "catering.restaurant,catering.fast_food,catering.cafe,catering.food_court"


def _geoapify_named_queries(top_cuisine):
    return {
        "japanese": ("sushi", "ramen", "japanese"),
        "korean": ("korean", "kimchi", "tteokbokki"),
        "western": ("burger", "pizza", "steak", "pasta"),
        "drink": ("coffee", "tea", "milk tea"),
        "dessert": ("ice cream", "bakery", "dessert"),
    }.get(top_cuisine, ())


def _fold_text(value):
    text = unicodedata.normalize("NFD", str(value or "").lower())
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return text.replace("đ", "d")


def _clean_text(value, default=""):
    if value is None:
        return default
    return str(value).strip()


def _keyword_score(text, keywords, weight):
    return sum(weight for keyword in keywords if keyword in text)


CATEGORY_KEYWORDS = {
    "vietnamese": (
        "vietnamese", "viet nam", "com", "pho", "bun", "mi ", "hu tieu",
        "chao", "banh mi", "lau", "banh canh", "bun bo", "bun cha",
        "com tam", "goi cuon", "banh xeo"
    ),
    "japanese": ("japanese", "sushi", "ramen", "udon", "tempura", "sashimi", "takoyaki", "okonomiyaki"),
    "korean": ("korean", "kimchi", "bibimbap", "tteokbokki", "kimbap", "bbq korea"),
    "western": ("western", "burger", "pizza", "steak", "american", "italian", "french", "mexican", "grill", "pasta"),
    "drink": ("coffee", "cafe", "ca phe", "tea", "tra ", "juice", "smoothie", "milk tea", "tra sua"),
    "dessert": ("dessert", "ice cream", "kem", "cake", "banh", "bakery", "patisserie", "che "),
}


def _matches_top_cuisine(text, top_cuisine):
    keywords = CATEGORY_KEYWORDS.get(top_cuisine)
    return bool(keywords and any(keyword in text for keyword in keywords))


def _restaurant_match_score(text, categories, distance, radius,
                            top_cuisine, top_meal, is_tight_budget):
    meal_keywords = {
        "snack": ("snack", "an vat", "banh mi", "sandwich", "kebab", "dimsum", "bakery", "pastry", "coffee", "tea", "juice"),
        "fast_food": ("fast_food", "fast food", "burger", "pizza", "fried", "chicken", "ga ran", "hotdog", "sandwich", "kfc", "lotteria", "jollibee"),
        "full_meal": ("restaurant", "com", "pho", "bun", "mi ", "hu tieu", "lau", "noodle", "rice", "quan"),
        "healthy_meal": ("healthy", "salad", "vegetarian", "vegan", "organic", "bowl", "poke", "smoothie", "chay"),
    }
    budget_keywords = (
        "quan", "binh dan", "com", "bun", "pho", "mi ", "hu tieu",
        "chao", "banh mi", "an vat", "street", "food_court", "fast_food",
        "cafe", "coffee"
    )
    expensive_keywords = ("buffet", "steakhouse", "hotel", "fine dining", "wine", "bar")

    score = 0.0
    category_text = " ".join(categories)
    if top_cuisine in CATEGORY_KEYWORDS:
        score += _keyword_score(text, CATEGORY_KEYWORDS[top_cuisine], 4.0)
    if top_meal in meal_keywords:
        score += _keyword_score(text, meal_keywords[top_meal], 3.0)

    if "catering.restaurant" in category_text and top_meal == "full_meal":
        score += 3.0
    if "catering.fast_food" in category_text and top_meal in ("fast_food", "snack"):
        score += 3.0
    if "catering.cafe" in category_text and top_cuisine in ("drink", "dessert"):
        score += 3.0
    if "catering.ice_cream" in category_text and top_cuisine == "dessert":
        score += 4.0

    if is_tight_budget:
        if any(keyword in text for keyword in budget_keywords):
            score += 2.0
        score -= _keyword_score(text, expensive_keywords, 3.0)

    distance_score = max(0.0, 1.0 - (float(distance) / float(radius))) * 2.0
    return score + distance_score


def search_restaurants_overpass(lat, lon, restaurant_score, top_cuisine,
                                top_meal="full_meal", top_n=10, budget_vnd=None):
    radius = 3500
    categories = _geoapify_categories(top_cuisine, top_meal, restaurant_score)
    is_tight_budget = budget_vnd is not None and budget_vnd <= 100000

    params = {
        "categories": categories,
        "filter": f"circle:{lon},{lat},{radius}",
        "bias": f"proximity:{lon},{lat}",
        "limit": min(max(top_n * 8, 40), 100),
        "apiKey": GEOAPIFY_API_KEY,
    }

    try:
        response = requests.get(
            "https://api.geoapify.com/v2/places",
            params=params,
            headers={"Accept": "application/json"},
            timeout=20,
        )
        response.raise_for_status()
        features = response.json().get("features", [])

        for query_name in _geoapify_named_queries(top_cuisine):
            named_params = {
                "categories": "catering.restaurant,catering.fast_food,catering.cafe,catering.food_court,catering.ice_cream",
                "filter": f"circle:{lon},{lat},{radius}",
                "bias": f"proximity:{lon},{lat}",
                "name": query_name,
                "limit": 20,
                "apiKey": GEOAPIFY_API_KEY,
            }
            named_response = requests.get(
                "https://api.geoapify.com/v2/places",
                params=named_params,
                headers={"Accept": "application/json"},
                timeout=20,
            )
            named_response.raise_for_status()
            features.extend(named_response.json().get("features", []))
    except Exception:
        st.warning("He thong tim quan Geoapify dang loi. Thu lai sau nhe!")
        return []

    results = []
    seen = set()
    for feature in features:
        if not isinstance(feature, dict):
            continue
        props = feature.get("properties", {})
        if not isinstance(props, dict):
            continue
        datasource = props.get("datasource") or {}
        if not isinstance(datasource, dict):
            datasource = {}
        raw = datasource.get("raw") or {}
        if not isinstance(raw, dict):
            raw = {}
        rlat = props.get("lat")
        rlon = props.get("lon")
        if rlat is None or rlon is None:
            geometry = feature.get("geometry", {})
            if not isinstance(geometry, dict):
                geometry = {}
            coords = geometry.get("coordinates", [])
            if len(coords) >= 2:
                rlon, rlat = coords[0], coords[1]
        if rlat is None or rlon is None:
            continue
        try:
            rlat = float(rlat)
            rlon = float(rlon)
        except (TypeError, ValueError):
            continue

        name = _clean_text(props.get("name"))
        if not name:
            continue
        key = f"{name.lower()}|{round(rlat, 5)}|{round(rlon, 5)}"
        if key in seen:
            continue
        seen.add(key)

        place_categories = props.get("categories", [])
        if not isinstance(place_categories, list):
            place_categories = []
        cuisine = ", ".join(
            category.replace("catering.", "").replace("_", " ")
            for category in place_categories
            if isinstance(category, str) and category.startswith("catering.")
        ) or "quan an"
        search_text = _fold_text(
            f"{name} {cuisine} {place_categories} {props.get('commercial', {})} "
            f"{raw.get('cuisine', '')} {raw.get('amenity', '')} {raw.get('shop', '')} "
            f"{raw.get('description', '')}"
        )
        cuisine_match = _matches_top_cuisine(search_text, top_cuisine)

        distance = props.get("distance")
        if distance is None:
            distance = geodesic((lat, lon), (rlat, rlon)).meters
        else:
            try:
                distance = float(distance)
            except (TypeError, ValueError):
                distance = geodesic((lat, lon), (rlat, rlon)).meters
        match_score = _restaurant_match_score(
            search_text,
            place_categories,
            distance,
            radius,
            top_cuisine,
            top_meal,
            is_tight_budget,
        )

        contact = props.get("contact") or {}
        if not isinstance(contact, dict):
            contact = {}
        results.append({
            "name": name,
            "cuisine": cuisine,
            "address": _clean_text(props.get("formatted") or props.get("address_line2")),
            "phone": _clean_text(contact.get("phone"), "—"),
            "distance": round(float(distance)),
            "lat": rlat,
            "lon": rlon,
            "place_id": props.get("place_id", ""),
            "_cuisine_match": cuisine_match,
            "_match_score": match_score,
        })

    strict_cuisines = {"japanese", "korean", "western", "drink", "dessert"}
    if top_cuisine in strict_cuisines:
        matched_results = [item for item in results if item["_cuisine_match"]]
        if matched_results:
            fallback_results = [item for item in results if not item["_cuisine_match"]]
            results = matched_results + fallback_results

    if top_cuisine in strict_cuisines:
        results.sort(key=lambda item: (
            0 if item["_cuisine_match"] else 1,
            -item["_match_score"],
            item["distance"],
        ))
    else:
        results.sort(key=lambda item: (-item["_match_score"], item["distance"]))
    for index, item in enumerate(results):
        item["_rank"] = index
        item.pop("_cuisine_match", None)
        item.pop("_match_score", None)
    return results[:top_n]

def display_results(fuzzy_results, restaurants, address):
    pass

def recommend(location_data, budget_vnd, hunger, time_min, health):
    if isinstance(location_data, dict):
        lat = location_data["lat"]
        lon = location_data["lon"]
        full_addr = location_data["address"]
    else:
        lat, lon, full_addr = get_coordinates(location_data)

    weather_score, _, _, _ = get_weather_score(lat, lon)
    food_sim = build_fuzzy_system()
    safe_budget = min(budget_vnd, 2000000)
    food_sim.input['budget'] = safe_budget
    food_sim.input['hunger_level'] = hunger
    food_sim.input['weather'] = weather_score
    food_sim.input['time_available'] = time_min
    food_sim.input['health_goal'] = health
    food_sim.compute()

    fuzzy_results = {
        "price":    food_sim.output['price'],
        "calories": food_sim.output['calories'],
        "meal_types": {
            "snack":        food_sim.output.get('snack', 0.0),
            "fast_food":    food_sim.output.get('fast_food', 0.0),
            "full_meal":    food_sim.output.get('full_meal', 0.0),
            "healthy_meal": food_sim.output.get('healthy_meal', 0.0),
        },
        "cuisines": {
            "vietnamese": food_sim.output.get('vietnamese', 0.0),
            "japanese":   food_sim.output.get('japanese', 0.0),
            "korean":     food_sim.output.get('korean', 0.0),
            "western":    food_sim.output.get('western', 0.0),
            "drink":      food_sim.output.get('drink', 0.0),
            "dessert":    food_sim.output.get('dessert', 0.0),
        }
    }

    top_cuisine = max(fuzzy_results["cuisines"], key=fuzzy_results["cuisines"].get)
    top_meal = max(fuzzy_results["meal_types"], key=fuzzy_results["meal_types"].get)
    restaurant_score = food_sim.output.get('restaurant', 0.0)

    restaurants = search_restaurants_overpass(
        lat, lon, restaurant_score, top_cuisine, top_meal, budget_vnd=budget_vnd
    )
    display_results(fuzzy_results, restaurants, full_addr)
    return fuzzy_results, restaurants