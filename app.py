import os
import sys
import io
import re
import requests
import streamlit as st
from dotenv import load_dotenv
import unicodedata

import google.generativeai as genai
try:
    if hasattr(sys.stdout, "buffer"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
    if hasattr(sys.stderr, "buffer"):
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace", line_buffering=True)
except Exception:
    pass

load_dotenv(encoding="utf-8")


def sanitize_text(value):
    if value is None:
        return ""
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="replace")
    text = str(value)
    # Remove control characters 0-8, 11-12, 14-31 that cause codec errors
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
    text = unicodedata.normalize('NFC', text)
    return text.strip()


def get_gemini_key():
    key = os.getenv("GEMINI_API_KEY", "")
    if not key and "manual_gemini_key" in st.session_state:
        key = st.session_state.manual_gemini_key
    return key.strip() # DON'T sanitize API keys


def get_weather_key():
    key = os.getenv("OPENWEATHER_API_KEY", "")
    if not key and "manual_weather_key" in st.session_state:
        key = st.session_state.manual_weather_key
    return key.strip()


st.set_page_config(page_title="AI Weather & Chat Assistant", page_icon="🌤️")
st.title("🌤️ AI Weather & Chat Assistant")
st.write("Check the weather in your city or chat with Gemini AI.")

if "messages" not in st.session_state:
    st.session_state.messages = []

# Sidebar
with st.sidebar:
    st.header("🔐 API Keys")
    gemini_key_input = st.text_input("Gemini API Key", type="password", key="manual_gemini_key")
    weather_key_input = st.text_input("OpenWeather API Key", type="password", key="manual_weather_key")

    st.header("🌍 Weather Checker")
    city = st.text_input("City Name", value="Faisalabad", key="weather_city")

    if st.button("Fetch Weather"):
        w_key = get_weather_key()
        if not w_key:
            st.sidebar.error("OpenWeather key missing!")
        else:
            safe_city = sanitize_text(city).strip()
            params = {"q": safe_city, "appid": w_key, "units": "metric"}
            try:
                res = requests.get("https://api.openweathermap.org/data/2.5/weather", params=params, timeout=10)
                data = res.json()
                if res.status_code == 200:
                    st.sidebar.success(f"Weather in {data.get('name')}")
                    st.sidebar.metric("Temperature", f"{data['main']['temp']} °C")
                    st.sidebar.write(f"**Condition:** {data['weather'][0]['description'].title()}")
                    st.sidebar.write(f"**Humidity:** {data['main']['humidity']}%")
                else:
                    st.sidebar.error(data.get("message", "Error fetching weather"))
            except Exception as e:
                st.sidebar.error(f"Failed: {e}")

st.divider()
st.subheader("🤖 AI Assistant")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

user_input = st.chat_input("Ask me anything...")

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    g_key = get_gemini_key()

    if not g_key:
        with st.chat_message("assistant"):
            st.error("Please add your Gemini API key in the sidebar.")
    else:
        with st.chat_message("assistant"):
            try:
                genai.configure(api_key=g_key)
                safe_user_input = sanitize_text(user_input)

                model = genai.GenerativeModel(model_name="gemini-2.5-flash")
                response = model.generate_content(safe_user_input)

                bot_reply = sanitize_text(response.text or "No response generated.")
                st.markdown(bot_reply)
                st.session_state.messages.append({"role": "assistant", "content": bot_reply})
            except Exception as exc:
                st.error(f"Error: {exc}")