import requests
import json
import os

os.environ["http_proxy"] = "http://127.0.0.1:10808"
os.environ["https_proxy"] = "http://127.0.0.1:10808"

headers = {
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

# The endpoint api.vxtwitter.com requires specifically an API route if we want JSON maybe?
r = requests.get("https://api.vxtwitter.com/v1/tweet/elonmusk/status/1614271553551720449", headers=headers, timeout=10)
print("api.vxtwitter.com/v1/tweet:", r.status_code)
try:
    print(r.json().get("text"))
except:
    pass

# Try fxTwitter api
r2 = requests.get("https://api.fxtwitter.com/elonmusk/status/1614271553551720449", headers=headers, timeout=10)
print("\napi.fxtwitter.com:", r2.status_code)
try:
    print(r2.json().get("tweet", {}).get("text"))
except:
    pass

