import network, urequests, ujson, utime, framebuf
import ntptime

from my_secrets import WIFI_SSID, WIFI_KEY, WEATHER_API_KEY
from gpt import generate_message



API_URL = f"https://api.openweathermap.org/data/3.0/onecall?lat=42.68&lon=23.37&units=metric&appid={WEATHER_API_KEY}"
ICON_SIZE = (16, 16)

ntptime.host = "1.bg.pool.ntp.org"


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(WIFI_SSID, WIFI_KEY)
    # print("Connecting to WiFi...")
    while not wlan.isconnected():
        utime.sleep(0.5)
    # print("Connected:", wlan.ifconfig())
   
   
def fetch_weather():
    resp = urequests.get(API_URL)
    data = resp.json()
    resp.close()
    return data


def parse_weather(data):
    now = data["current"]
    # print(f"Weather for {data['timezone']}")
    current = {
        "temp": round(now["temp"]),
        "feels": round(now["feels_like"]),
        "humidity": now["humidity"],
        "wind": round(now["wind_speed"]),
        "uvi": now["uvi"],
        "desc": now["weather"][0]["main"]  # or ["description"] for more detail
    }

    # Next 8 hours (timestamp, temp, icon code)
    hourly = [(h["dt"], round(h["temp"]), h["weather"][0]["icon"]) 
              for h in data["hourly"][:8]]

    # Next 4 days (timestamp, min temp, max temp, icon code)
    daily = [(d["dt"], round(d["temp"]["min"]), round(d["temp"]["max"]), d["weather"][0]["icon"])
             for d in data["daily"][1:5]]

    return current, hourly, daily



def draw_icon(epd, icon_code, x, y):
    icon_map = {
        "01": "Clear.pbm",
        "02": "Clouds.pbm",
        "03": "Clouds.pbm",
        "04": "Clouds.pbm",
        "09": "Drizzle.pbm",
        "10": "Rain.pbm",
        "11": "Thunderstorm.pbm",
        "13": "Snow.pbm",
        "50": "Fog.pbm"
    }
    code = icon_code[:2]
    filename = icon_map.get(code, "Undefined.pbm")
    try:
        with open(filename, "rb") as f:
            pbm_draw(epd, x, y, f)
    except Exception as e:
        # print(e)
        epd.text("?", x, y, 0)
        
        
def pbm_draw(epd, x_pos, y_pos, f):
    f.readline()
    size = f.readline().decode('utf-8')
    (x,y)=size.split("\n")[0].split(" ")
    data = bytearray(f.read())
    fbuf = framebuf.FrameBuffer(data, int(x), int(y), framebuf.MONO_HLSB)
    epd.blit(fbuf, x_pos, y_pos, 0xFF)
        

def get_bulgaria_offset(ts=None):
    # Returns offset in seconds (+2h or +3h) for given struct_time or current time
    # Bulgaria uses DST from last Sunday of March to last Sunday of October
    if ts is None:
        ts = utime.localtime()

    year = ts[0]

    # Find last Sunday of March
    for day in range(31, 24, -1):
        t = utime.mktime((year, 3, day, 0, 0, 0, 0, 0))
        if utime.localtime(t)[6] == 6:  # Sunday (Mon=0, Sun=6)
            last_sun_march = t
            break

    # Find last Sunday of October
    for day in range(31, 24, -1):
        t = utime.mktime((year, 10, day, 0, 0, 0, 0, 0))
        if utime.localtime(t)[6] == 6:
            last_sun_oct = t
            break

    now = utime.mktime(ts)
    if last_sun_march <= now < last_sun_oct:
        return 3 * 3600  # DST: UTC+3
    else:
        return 2 * 3600  # Standard: UTC+2


def get_current_time():
    ts_utc = utime.time()
    time_zone_offset = get_bulgaria_offset(utime.localtime(ts_utc))
    ts = utime.localtime(ts_utc + time_zone_offset)
    return ts


def format_time_day_time(ts):
    return f"{ts[2]:02}/{ts[1]:02} {ts[3]:02}:{ts[4]:02}"


def format_time_hourly(ts, offset = 0):
    hour = (ts[3] + offset) % 24
    return f"{hour:02d}h"


def wrap_text(text, max_chars=35, max_lines=2):
    lines = []
    i = 0
    while i < len(text) and len(lines) < max_lines:
        segment = text[i:i + max_chars]
        if i + max_chars < len(text):
            segment = segment[:-1] + "-"
        lines.append(segment)
        i += max_chars
    return lines


def draw_weather_display(epd, current, hourly, daily):
    # Display dimensions: (296 x 128)
    quote="The wind is whispering, go outside."
    epd.Clear(0xFF)
    epd.fill(0xFF)
    time_now = get_current_time()
    last_update = format_time_day_time(time_now)
    # Top: Current info
    epd.text(f"Upd {last_update}", 0, 0, 0)
    epd.text(f"{current['desc']}", 200, 0, 0)
    for dy in (0,1):
        as_text = f"Now: {current['temp']}C Feels:{current['feels']}C H:{current['humidity']}% W:{current['wind']}m/s UVI:{current['uvi']}"
        today_weather_context = f"{current['desc']} "
        today_weather_context += as_text
        today_weather_context += "\n"
        epd.text(as_text, 0, 12+dy, 0)

    # Line
    epd.hline(0, 24, 296, 0)

    # Hourly Forecast
    for i, (ts, temp, icon) in enumerate(hourly):
        x = i * 36
        hour_text = format_time_hourly(time_now, offset=i+1)
        epd.text(hour_text, x, 28, 0)
        draw_icon(epd, icon, x + 4, 36)
        temp_text = f"{temp}C"
        epd.text(temp_text, x, 52, 0)
        today_weather_context += f"{hour_text} {temp_text}\n"
    
    # Line
    epd.hline(0, 62, 296, 0)

    # Daily Forecast (2 rows × 2 columns, landscape)
    start_y     = 68
    row_height  = 13                     
    col_width   = 148
    text_size = 72
    weekly_weather_context = ""
    for i, (ts, tmin, tmax, icon) in enumerate(daily):
        row = i % 2
        col = i // 2
        # compute left‑edge of this cell
        x = col * (col_width)
        y = start_y + row * row_height

        # draw the text
        day = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"][(time_now[6] + i + 1) % 7]
        text = f"{day} {tmin}/{tmax}C"
        weekly_weather_context += text
        weekly_weather_context += "\n"
        epd.text(text, x + 5, y, 0)

        # compute icon position: right‑aligned within the cell, plus offset
        ix = x + text_size + ICON_SIZE[0]
        iy = y - 4
        draw_icon(epd, icon, ix, iy)

    # draw a horizontal line between the two rows
    vertical_x = 120
    vertical_y_start = start_y
    vertical_y_end = start_y + row_height * 2
    epd.vline(vertical_x, vertical_y_start, vertical_y_end - vertical_y_start, 0)
    # Line
    epd.hline(0, 94, 296, 0)

    # Quote
    quote = generate_message(last_update, today_weather_context, weekly_weather_context)
    wrapped_quote = wrap_text(quote)
    bottom_bar_height = 30  # Adjust as needed
    bottom_bar_y = 96     # Y position where the quote is drawn
    epd.fill_rect(0, bottom_bar_y, 296, bottom_bar_height, 0x00)  # Black rectangle
    epd.text(wrapped_quote[0], 5, bottom_bar_y + 4, 0xFF)         # White text
    if len(wrapped_quote) > 1:
        epd.text(wrapped_quote[1], 5, bottom_bar_y + 14, 0xFF)
    epd.display(epd.buffer)
    

def display_error(epd, e):
    epd.Clear(0xFF)
    epd.fill(0xFF)
    epd.text("Error occurred:", 0, 0, 0)
    epd.text(str(type(e).__name__), 0, 12, 0)
    epd.text(str(e)[:296], 0, 24, 0)  # truncate long message
    epd.display(epd.buffer)
