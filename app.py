# =====================================================
# 🌾 SMART VOICE VEGETABLE PRICE ASSISTANT
# Built by Muthu Kutty
# Data Source: Government of India - AGMARKNET (DAC&FW)
# =====================================================

import streamlit as st
import pandas as pd
import joblib
import datetime
import requests
import speech_recognition as sr
import pyttsx3
import threading
# =====================================================
# CONFIG
# =====================================================
st.set_page_config(page_title="Smart Price Assistant", layout="wide")

# =====================================================
# LOAD FILES (LOAD ONCE ONLY)
# =====================================================
@st.cache_data
def load_data():
    df = pd.read_csv("cleaned_prices.csv")
    df["Date"] = pd.to_datetime(df["Date"])
    return df

df = load_data()

model = joblib.load("price_model.pkl")


# =====================================================
# INIT TTS ENGINE (only once)
# =====================================================
engine = pyttsx3.init()
engine.setProperty("rate", 160)



def speak(text):
    def run():
        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()

    threading.Thread(target=run).start()


# =====================================================
# SPEECH INPUT
# =====================================================
def listen():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        st.info("🎤 Listening... Speak vegetable name")
        audio = r.listen(source)

    try:
        return r.recognize_google(audio).lower()
    except:
        return ""


# =====================================================
# GOVERNMENT AGMARKNET API
# price comes in ₹ / QUINTAL
# =====================================================
def get_today_price_api(veg):

    API_KEY = "579b464db66ec23bdd000001a45fe2066dc849a26b84d2d02ae2af5a"

    try:
        url = (
            f"https://api.data.gov.in/resource/"
            f"35985678-0d79-46b4-9ed6-6f13308a1d24"
            f"?api-key={API_KEY}"
            f"&format=json"
            f"&filters[Commodity]={veg.upper()}"
            f"&limit=1"
        )

        res = requests.get(url, timeout=10)
        data = res.json()

        records = data.get("records", [])

        if records:
            r = records[0]

            price = float(r.get("modal_price", 0))
            market = r.get("market", "")
            district = r.get("district", "")

            return price, market, district

    except Exception as e:
        print(e)

    return None, None, None# =====================================================
# FALLBACK USING LOCAL DATASET
# =====================================================
def get_local_latest_price(veg):

    latest = (
        df[df["Commodity"] == veg]
        .sort_values("Date")
        .iloc[-1]
    )

    # dataset also quintal → convert
    return float(latest["Modal_Price"]) / 100


# =====================================================
# ML PREDICTION (per kg)
# =====================================================
def predict_tomorrow_price(veg):

    tomorrow = datetime.date.today() + datetime.timedelta(days=1)

    veg_dict = {"Potato": 0, "Tomato": 1, "Onion": 2}

    latest = df[df["Commodity"] == veg].iloc[-1]

    X = [[
        veg_dict[veg],
        tomorrow.day,
        tomorrow.month,
        tomorrow.year,
        tomorrow.weekday(),
        latest["Min_Price"],
        latest["Max_Price"]
    ]]

    pred_quintal = model.predict(X)[0]

    return pred_quintal / 100


# =====================================================
# UI
# =====================================================
st.title("🌾 Smart Voice Assistant for Vegetable Prices")

st.caption(
    "📊 Data Source: Government of India – AGMARKNET (Department of Agriculture & Farmers Welfare)\n"
    "All prices displayed in ₹ per kg"
)

col1, col2 = st.columns(2)

veg_list = ["Potato", "Tomato", "Onion"]

# =====================================================
# SELECT / SPEAK
# =====================================================
with col1:

    st.subheader("Select or Speak Vegetable")

    veg = st.selectbox("Choose vegetable", veg_list)

    if st.button("🎤 Speak"):
        spoken = listen()

        for v in veg_list:
            if v.lower() in spoken:
                veg = v
                st.success(f"You said: {v}")
                break


# =====================================================
# MODE
# =====================================================
with col2:

    mode = st.radio(
        "Choose option",
        ["Today's Price (Live API)", "Tomorrow Prediction (ML)"]
    )


# =====================================================
# TODAY PRICE
# =====================================================
if mode == "Today's Price (Live API)":

    if st.button("Get Today Price"):

        price, market, district = get_today_price_api(veg)

        if price:
            msg = f"Today's {veg} price is ₹ {round(price,2)} per kg at {market}, {district}"

            st.success(msg)
            speak(msg)

        else:
            st.error("⚠ Could not fetch live price")

# =====================================================
# PREDICTION
# =====================================================
else:

    if st.button("Predict Tomorrow Price"):

        pred = predict_tomorrow_price(veg)

        msg = f"Tomorrow predicted price of {veg} is ₹ {round(pred,2)} per kg"

        st.info(msg)
        speak(msg)


# =====================================================
# FOOTER
# =====================================================
st.markdown("---")
st.caption(
    "AI + ML + Voice Enabled Market Price Assistant | Built by Muthu Kutty"
)