import gradio as gr
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import google.generativeai as genai

# Configure Gemini
genai.configure(api_key="enter your api key here")
model = genai.GenerativeModel("gemini-1.5-flash")

# Zodiac mapping
zodiac_mapping = {
    "Aries": 1, "Taurus": 2, "Gemini": 3, "Cancer": 4,
    "Leo": 5, "Virgo": 6, "Libra": 7, "Scorpio": 8,
    "Sagittarius": 9, "Capricorn": 10, "Aquarius": 11, "Pisces": 12
}

# Get Zodiac sign from date
def get_zodiac_sign(dob):
    month, day = dob.month, dob.day
    zodiac_dates = [
        (1, 19, "Capricorn"), (2, 18, "Aquarius"), (3, 20, "Pisces"), (4, 19, "Aries"),
        (5, 20, "Taurus"), (6, 20, "Gemini"), (7, 22, "Cancer"), (8, 22, "Leo"),
        (9, 22, "Virgo"), (10, 22, "Libra"), (11, 21, "Scorpio"), (12, 21, "Sagittarius"),
        (12, 31, "Capricorn")
    ]
    for end_month, end_day, sign in zodiac_dates:
        if (month < end_month) or (month == end_month and day <= end_day):
            return sign
    return "Capricorn"

# Scrape horoscope.com
def fetch_horoscope(zodiac_sign, day):
    try:
        sign_number = zodiac_mapping[zodiac_sign]
        url = f"https://www.horoscope.com/us/horoscopes/general/horoscope-general-daily-{day}.aspx?sign={sign_number}"
        response = requests.get(url)
        soup = BeautifulSoup(response.content, "html.parser")
        horoscope_text = soup.find("div", class_="main-horoscope")
        if horoscope_text:
            return horoscope_text.p.text.strip()
        else:
            return "Horoscope not available."
    except Exception:
        return "Error fetching horoscope."

chat_sessions = {}

# Enhanced chatbot function
def chatbot_fn(message, chat_history):
    global chat_sessions

    if not chat_history:
        try:
            dob_str, day = message.split(",")
            dob = datetime.strptime(dob_str.strip(), "%Y-%m-%d")
            day = day.strip().lower()
            zodiac_sign = get_zodiac_sign(dob)
        except Exception:
            yield " Please start with: `YYYY-MM-DD, today|yesterday|tomorrow`"
            return

        horoscope = fetch_horoscope(zodiac_sign, day)

        prompt = f"""
You are a compassionate and wise astrologer AI Assistant , answer in 150 words . Below is the horoscope for a person with zodiac sign {zodiac_sign} born on {dob_str}, for {day.capitalize()}.
Horoscope: \"{horoscope}\"Create a detailed, heartfelt interpretation of this horoscope. Your reply must:
Begin with a warm greeting addressing the {zodiac_sign},Quote phrases from the horoscope to show connection.,Dive into emotional, relational, and practical impacts of this energy,Offer reflection, encouragement, and meaningful insights,Close with a heartfelt affirmation,Your tone should feel like a caring guide or friend giving spiritual advice. Avoid repetition and vague summaries.
"""

        chat = model.start_chat(history=[])
        chat_sessions[message] = chat
        stream = chat.send_message(prompt, stream=True)
        for chunk in stream:
            yield chunk.text
    else:
        session_key = chat_history[0][0]
        if session_key in chat_sessions:
            chat = chat_sessions[session_key]
            stream = chat.send_message(message, stream=True)
            for chunk in stream:
                yield chunk.text
        else:
            yield "Session expired. Please start again."

# Gradio app with improved UI
with gr.Blocks(theme=gr.themes.Soft(primary_hue="pink", secondary_hue="violet")) as app:
    with gr.Row():
        gr.Markdown("""
        <div style='text-align: center;'>
            <h1 style='color: #d63384;'> Smart Horoscope Chat</h1>
            <p style='font-size: 16px;'>Let the stars guide you! Start by entering your birth date and the day.</p>
            <p>Example: <code>2005-04-07, today</code></p>
        </div>
        """)

    with gr.Row():
        chatbot = gr.ChatInterface(
            chatbot_fn,
            chatbot=gr.Chatbot(label="Your Horoscope Chat", height=450, show_copy_button=True),
            textbox=gr.Textbox(placeholder="Enter: YYYY-MM-DD, today|yesterday|tomorrow", scale=7),
            title="Horoscope Companion",
            description="Ask anything related to your horoscope after starting!",
        )

app.launch()