import os
from typing import Any, Dict, Optional

import httpx
from openai import OpenAI


async def fetch_weather(lat: float, lon: float) -> Dict[str, Any]:
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}&current=temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m"
    )
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(url)
        response.raise_for_status()
    data = response.json()
    return data.get("current", {})


async def fetch_air_quality(lat: float, lon: float) -> Dict[str, Any]:
    url = (
        "https://air-quality-api.open-meteo.com/v1/air-quality"
        f"?latitude={lat}&longitude={lon}&hourly=pm10,pm2_5,carbon_monoxide,us_aqi"
    )
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(url)
        response.raise_for_status()
    data = response.json()
    hourly = data.get("hourly", {})
    return {
        "pm10": hourly.get("pm10", [None])[0],
        "pm2_5": hourly.get("pm2_5", [None])[0],
        "carbon_monoxide": hourly.get("carbon_monoxide", [None])[0],
        "us_aqi": hourly.get("us_aqi", [None])[0],
    }


async def call_openai(prompt: str, language: str) -> Optional[str]:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None

    client = OpenAI(api_key=api_key)
    completion = client.responses.create(
        model="gpt-4o-mini",
        input=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "text",
                        "text": f"Respond in language: {language or 'fr'}",
                    },
                ],
            }
        ],
    )
    if not completion.output_text:
        return None
    return completion.output_text
