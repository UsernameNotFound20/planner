import requests
import sqlite3
import os
from dotenv import load_dotenv

# Load environment variables from the .env file
load_dotenv()

# --- API Configuration ---
# Safely load the API key from the environment
API_KEY = os.getenv("API_KEY")
BASE_URL = "https://api.openweathermap.org/data/2.5/weather"

# Check if the API key was loaded correctly
if not API_KEY:
    raise ValueError("API_KEY not found. Please ensure you have a .env file with your API_KEY.")

def setup_database():
    """Connects to the database and creates the trips table if it doesn't exist."""
    conn = sqlite3.connect("trips.db")
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS trips (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        city TEXT,
        date TEXT,
        weather TEXT,
        recommendation TEXT
    )
    """)
    return conn, cursor

def get_weather(city):
    """Fetches the current weather for a given city from the OpenWeatherMap API."""
    params = {"q": city, "appid": API_KEY, "units": "metric"}
    try:
        resp = requests.get(BASE_URL, params=params, timeout=10)
        resp.raise_for_status()  # Raises an exception for bad status codes (4xx or 5xx)
        data = resp.json()
        weather_list = data.get("weather")
        if not weather_list:
            return None
        return weather_list[0].get("main")
    except requests.exceptions.RequestException as e:
        print(f"API request error: {e}")
        return None

def trip_planner(cursor, city, date):
    """Generates a trip recommendation based on weather and saves it to the database."""
    weather = get_weather(city)
    if not weather:
        return "Invalid city or API error. Could not get weather data."

    if weather in ["Clear", "Clouds"]:
        recommendation = "Good to go ☀️"
    elif weather in ["Rain", "Drizzle", "Mist"]:
        recommendation = "Risky - carry an umbrella ☂️"
    elif weather in ["Thunderstorm", "Snow"]:
        recommendation = "Not recommended ❌"
    else:
        recommendation = "Check manually"

    # Insert the new trip record into the database
    cursor.execute(
        "INSERT INTO trips (city, date, weather, recommendation) VALUES (?, ?, ?, ?)",
        (city, date, weather, recommendation)
    )
    return f"Weather in {city} on {date}: {weather} -> Recommendation: {recommendation}"

# --- Main Execution Block ---
if __name__ == "__main__":
    conn, cursor = setup_database()
    try:
        city = input("Enter city: ")
        date = input("Enter trip date (YYYY-MM-DD): ")
        
        # Get and print the recommendation for the current trip
        result = trip_planner(cursor, city, date)
        print(result)
        
        # Commit the transaction to save the new entry
        conn.commit()
        
        # Display all past trips from the database
        print("\n--- Your Trip History ---")
        for row in cursor.execute("SELECT id, city, date, weather, recommendation FROM trips ORDER BY id"):
            print(f"ID {row[0]}: {row[1]} on {row[2]} - Weather: {row[3]} ({row[4]})")

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        # Ensure the database connection is closed
        conn.close()
        print("\nDatabase connection closed.")