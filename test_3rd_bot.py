import requests
import os
os.environ["http_proxy"] = "http://127.0.0.1:10808"
os.environ["https_proxy"] = "http://127.0.0.1:10808"
tweet_id = "1614271553551720449"
username = "elonmusk"
bot_headers = {"User-Agent": "Mozilla/5.0 (compatible; Discordbot/2.0; +https://discordapp.com)"}
endpoints = [
    f"https://api.vxtwitter.com/{username}/status/{tweet_id}",
    f"https://api.fxtwitter.com/{username}/status/{tweet_id}"
]
for x in endpoints:
    try:
        r = requests.get(x, headers=bot_headers, timeout=10)
        print(f"\n[Test] {x} => {r.status_code}")
        if r.status_code == 200:
             try:
                 print("Keys:", r.json().keys())
                 print("Text:", r.json().get("text", "N/A"))
             except:
                 print("Raw:", r.text[:100])
    except Exception as e:
        print(f"\n[Test] {x} => ERROR: {e}")
