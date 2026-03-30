import requests
from bs4 import BeautifulSoup
import os

os.environ["http_proxy"] = "http://127.0.0.1:10808"
os.environ["https_proxy"] = "http://127.0.0.1:10808"

headers = {
    "User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
}
r = requests.get("https://x.com/elonmusk/status/1614271553551720449", headers=headers)
print("Status:", r.status_code)

try:
    soup = BeautifulSoup(r.text, 'html.parser')
    text = soup.find('meta', property='og:description')
    title = soup.find('meta', property='og:title')
    image = soup.find('meta', property='og:image')
    
    print("OG Text:", text['content'] if text else "None")
    print("OG Title:", title['content'] if title else "None")
    print("OG Image:", image['content'] if image else "None")
except Exception as e:
    print("Error parsing:", e)
    print(r.text[:500])
