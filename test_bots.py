import requests
import os
import json

os.environ["http_proxy"] = "http://127.0.0.1:10808"
os.environ["https_proxy"] = "http://127.0.0.1:10808"

bot_headers = {"User-Agent": "Mozilla/5.0 (compatible; Discordbot/2.0; +https://discordapp.com)"}
r = requests.get("https://api.vxtwitter.com/elonmusk/status/1614271553551720449", headers=bot_headers)
print("api.vxtwitter DiscordBot:")
print(r.status_code)
try:
    print(r.json().keys())
except:
    print(r.text[:200])

r2 = requests.get("https://api.fxtwitter.com/elonmusk/status/1614271553551720449", headers=bot_headers)
print("\napi.fxtwitter DiscordBot:")
print(r2.status_code)
try:
    print(r2.json().keys())
except:
    print(r2.text[:200])
