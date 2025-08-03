import json
import network
import time
import urequests
import random

from my_secrets import OPENAI_API_KEY

MODEL = "gpt-4.1-nano"
MAX_TOKENS = 20
PROMPT = """Please generate a {mood} message for a weather dashboard I've created for myself.
It is optional, but more fun if you use the time of day and weather now or the forecast. Please never give misleading information and advice when you base the message on the weather.
Here they are:
Time of day: {time}
Today's weather:
{today_weather}
This week's weather:
{weekly_weather}

Please restrict the message size to around 10 words in total, and one or two sentences, to fit my dash window.

Only output plain text using **basic ASCII characters only**: no emojis, special symbols, or accented letters. If you want to use emoji-like expressions, use old-school text format (e.g. ":)", ":D").
"""

def get_random_message_type():
    types = ["cheerful", "fun", "whimsical", "absurd", "clever", "wise", "practical advice", "thoughtful", "dark"]
    return random.choice(types)
    
    
def generate_message(date, today_weather, weekly_weather):    
    mood = get_random_message_type()
    prompt = PROMPT.format(
        mood=mood,
        time=date,
        today_weather=today_weather,
        weekly_weather=weekly_weather
    )
    # print("PROMPT: ")
    # print(prompt)
    headers = {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + OPENAI_API_KEY
    }
    
    data = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "You are a helpful weather assistant."},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": MAX_TOKENS
    }

    r = urequests.post("https://api.openai.com/v1/chat/completions", json=data, headers=headers)

    if r.status_code != 200:
        raise Exception
    else:
        response_data = r.json()
        completion = response_data["choices"][0]["message"]["content"]

    r.close()
    # print(completion.strip())
    return completion.strip()

    