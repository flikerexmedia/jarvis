import os
import re
from typing import Any

import requests
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel
from google import genai

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing from .env")

if not TAVILY_API_KEY:
    raise RuntimeError("TAVILY_API_KEY is missing from .env")

client = genai.Client(api_key=GEMINI_API_KEY)

app = FastAPI()

SYSTEM_INSTRUCTION = """
You are JARVIS, a helpful, intelligent, calm personal AI assistant.

Rules:
- Be clear, practical, and concise.
- Use live weather data when it is provided.
- Use live search results when they are provided.
- Never claim an action was completed unless it actually was.
- If live information is unavailable, say so honestly.
- Never expose API keys, passwords, cookies, or private system information.
- Ask for confirmation before risky actions such as deleting files, sending messages,
  making purchases, shutting down the computer, or changing important settings.
"""

CURRENT_KEYWORDS = [
    "today",
    "latest",
    "current",
    "right now",
    "recent",
    "news",
    "price",
    "stock",
    "flight",
    "update",
    "this week",
    "live",
]


class ChatRequest(BaseModel):
    message: str


def needs_web_search(message: str) -> bool:
    lowered = message.lower()
    return any(keyword in lowered for keyword in CURRENT_KEYWORDS)


def weather_description(code: int | None) -> str:
    descriptions = {
        0: "clear sky",
        1: "mainly clear",
        2: "partly cloudy",
        3: "overcast",
        45: "fog",
        48: "depositing rime fog",
        51: "light drizzle",
        53: "moderate drizzle",
        55: "dense drizzle",
        61: "light rain",
        63: "moderate rain",
        65: "heavy rain",
        71: "light snow",
        73: "moderate snow",
        75: "heavy snow",
        80: "light rain showers",
        81: "moderate rain showers",
        82: "violent rain showers",
        95: "thunderstorm",
        96: "thunderstorm with light hail",
        99: "thunderstorm with heavy hail",
    }

    return descriptions.get(code, "unknown conditions")


def extract_weather_location(message: str) -> str:
    patterns = [
        r"weather\s+(?:in|for|at)\s+(.+)",
        r"temperature\s+(?:in|for|at)\s+(.+)",
        r"forecast\s+(?:in|for|at)\s+(.+)",
    ]

    for pattern in patterns:
        match = re.search(pattern, message, flags=re.IGNORECASE)

        if match:
            location = match.group(1)
            location = re.split(
                r"\b(?:today|now|right now|currently|tomorrow)\b",
                location,
                flags=re.IGNORECASE,
            )[0].strip(" .,?!")

            if location:
                return location

    return "Kolkata"


def get_weather(city: str) -> str:
    try:
        geocoding_response = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={
                "name": city,
                "count": 1,
                "language": "en",
                "format": "json",
            },
            timeout=15,
        )
        geocoding_response.raise_for_status()
        geocoding_data = geocoding_response.json()

        locations = geocoding_data.get("results", [])

        if not locations:
            return f"I could not find a location named {city}."

        location = locations[0]
        latitude = location["latitude"]
        longitude = location["longitude"]
        location_name = location.get("name", city)
        country = location.get("country", "")

        weather_response = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": latitude,
                "longitude": longitude,
                "current": (
                    "temperature_2m,"
                    "relative_humidity_2m,"
                    "apparent_temperature,"
                    "weather_code,"
                    "wind_speed_10m"
                ),
                "temperature_unit": "celsius",
                "wind_speed_unit": "kmh",
                "timezone": "auto",
            },
            timeout=15,
        )
        weather_response.raise_for_status()
        weather_data = weather_response.json()

        current = weather_data.get("current", {})

        temperature = current.get("temperature_2m")
        feels_like = current.get("apparent_temperature")
        humidity = current.get("relative_humidity_2m")
        wind_speed = current.get("wind_speed_10m")
        weather_code = current.get("weather_code")
        observed_at = current.get("time")

        return f"""
Location: {location_name}, {country}
Observed at: {observed_at}
Conditions: {weather_description(weather_code)}
Temperature: {temperature}°C
Feels like: {feels_like}°C
Humidity: {humidity}%
Wind speed: {wind_speed} km/h
Source: Open-Meteo
""".strip()

    except requests.RequestException as error:
        return f"Weather service error: {error}"
    except Exception as error:
        return f"Unexpected weather error: {error}"


def search_tavily(query: str) -> str:
    response = requests.post(
        "https://api.tavily.com/search",
        json={
            "api_key": TAVILY_API_KEY,
            "query": query,
            "search_depth": "basic",
            "include_answer": True,
            "include_raw_content": False,
            "max_results": 5,
        },
        timeout=20,
    )

    response.raise_for_status()
    data = response.json()

    parts = []

    if data.get("answer"):
        parts.append(f"Search answer:\n{data['answer']}")

    for index, result in enumerate(data.get("results", []), start=1):
        parts.append(
            f"Result {index}:\n"
            f"Title: {result.get('title', '')}\n"
            f"Content: {result.get('content', '')}\n"
            f"URL: {result.get('url', '')}"
        )

    return "\n\n".join(parts) or "No useful search results were returned."


@app.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "jarvis",
    }


@app.get("/")
def home() -> FileResponse:
    return FileResponse(
        "/Users/ankitchowdhury/Jarvis/static/index.html"
    )


@app.post("/chat")
def chat(request: ChatRequest) -> dict[str, Any]:
    user_message = request.message.strip()

    if not user_message:
        return {"reply": "Please type a message."}

    lowered_message = user_message.lower()
    prompt = user_message
    live_search_used = False

    if "weather" in lowered_message or "temperature" in lowered_message:
        city = extract_weather_location(user_message)
        live_weather = get_weather(city)

        prompt = f"""
User request:
{user_message}

LIVE WEATHER DATA:
{live_weather}

Answer using the live weather data above.
Do not invent weather details.
Mention the location and temperature clearly.
"""

        live_search_used = True

    elif needs_web_search(user_message):
        live_results = search_tavily(user_message)

        prompt = f"""
User request:
{user_message}

LIVE SEARCH RESULTS:
{live_results}

Answer the user's request using the live search results when relevant.
Clearly distinguish confirmed information from uncertainty.
If the search results are insufficient, say that live information could not be confirmed.
"""

        live_search_used = True

    try:
        response = client.models.generate_content(
            model="gemini-3.6-flash",
            contents=prompt,
            config={
                "system_instruction": SYSTEM_INSTRUCTION,
                "temperature": 0.4,
            },
        )

        return {
            "reply": response.text or "I could not generate a response.",
            "live_search_used": live_search_used,
        }

    except Exception as error:
        return {
            "reply": f"Gemini error: {error}",
            "live_search_used": False,
        }
