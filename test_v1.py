import requests
import os

os.environ["http_proxy"] = "http://127.0.0.1:10808"
os.environ["https_proxy"] = "http://127.0.0.1:10808"

url = "https://api.vxtwitter.com/v1/tweet/elonmusk/status/1614271553551720449"
r = requests.get(url, timeout=10)
print("KEYS:", r.json().keys())
if 'text' in r.json():
    print("TEXT:", r.json()['text'][:100])
