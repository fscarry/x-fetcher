import requests
import os
os.environ["http_proxy"] = "http://127.0.0.1:10808"
os.environ["https_proxy"] = "http://127.0.0.1:10808"
tweet_id = "1614271553551720449"
username = "elonmusk"
endpoints = [
    f"https://api.vxtwitter.com/Twitter/status/{tweet_id}",
    f"https://api.vxtwitter.com/{username}/status/{tweet_id}",
    f"https://api.fxtwitter.com/{username}/status/{tweet_id}",
    f"https://react-tweet.vercel.app/api/tweet/{tweet_id}"
]
for x in endpoints:
    try:
        r = requests.get(x, timeout=10)
        print(f"\n[Test] {x} => {r.status_code}")
        if r.status_code == 200:
             try:
                 print("Keys:", r.json().keys())
             except:
                 print("Raw:", r.text[:100])
    except Exception as e:
        print(f"\n[Test] {x} => ERROR: {e}")
