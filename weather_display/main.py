from epd_drivers import EPD_Landscape
from utils import fetch_weather, parse_weather, draw_weather_display, connect_wifi, display_error
import ntptime, utime

connect_wifi()
epd = EPD_Landscape()
ntptime.settime()

def try_error_handle():
    try:
        result = 1 / 0
    except Exception as e:
        display_error(epd, e)

def main():
    error_count = 0
    while error_count < 200:
        try:
            weather_data = fetch_weather()
            current, hourly, daily = parse_weather(weather_data)
            draw_weather_display(epd, current, hourly, daily)
            utime.sleep(7200)  # Sleep 2 hours
        except Exception as e:
            display_error(e)
            error_count += 1
            utime.sleep(60)  # Sleep 1 minute before retry
main()
