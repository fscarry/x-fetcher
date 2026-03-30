import requests, os, re

os.environ["http_proxy"] = "http://127.0.0.1:10808"
os.environ["https_proxy"] = "http://127.0.0.1:10808"

url = "https://x.com/elonmusk/status/1614271553551720449"
headers = {"User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"}
print("Fetching via GoogleBot spoofing...")
r = requests.get(url, headers=headers, timeout=15)
print("Status:", r.status_code)

text = re.search(r'<meta property="og:description" content="([^"]+)">', r.text)
title = re.search(r'<meta property="og:title" content="([^"]+)">', r.text)
img = re.search(r'<meta property="og:image" content="([^"]+)">', r.text)

print("Title:", title.group(1) if title else "N/A")
print("Text:", text.group(1) if text else "N/A")
print("Image:", img.group(1) if img else "N/A")
