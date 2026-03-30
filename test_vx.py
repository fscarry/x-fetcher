import requests
import json
import os
os.environ["http_proxy"] = "http://127.0.0.1:10808"
os.environ["https_proxy"] = "http://127.0.0.1:10808"
try:
    resp = requests.get("https://api.vxtwitter.com/elonmusk/status/1614271553551720449", timeout=10)
    print("STATUS:", resp.status_code)
    print(json.dumps(resp.json(), indent=2))
except Exception as e:
    print("ERROR:", e)
