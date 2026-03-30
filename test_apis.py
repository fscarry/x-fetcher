import requests
import json
import os
os.environ["http_proxy"] = "http://127.0.0.1:10808"
os.environ["https_proxy"] = "http://127.0.0.1:10808"

# Test syndication
url = "https://cdn.syndication.twimg.com/tweet-result?id=1614271553551720449&token=0"
headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
r = requests.get(url, headers=headers)
print("Syndication:", r.status_code)
if r.status_code == 200:
    print(r.text[:200])

# Test vxtwitter
r2 = requests.get("https://api.vxtwitter.com/elonmusk/status/1614271553551720449")
print("vxtwitter:", r2.status_code)
if r2.status_code == 200:
    print(r2.text[:200])

# Test react-tweet api
r3 = requests.get("https://react-tweet.vercel.app/api/tweet/1614271553551720449")
print("react-tweet:", r3.status_code)
if r3.status_code == 200:
    print(r3.text[:200])
