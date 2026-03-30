import requests
import re
session = requests.Session()
r = session.get("https://x.com/", headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
js_files = re.findall(r'(https://abs\.twimg\.com/responsive-web/client-web/[^"]+\.js)', r.text)
print("Found JS files:", len(js_files))

found = False
for url in js_files:
    if "api" in url or "endpoints" in url or "main" in url:
        pass
    # Actually just search all of them if not too many
    res = session.get(url)
    match = re.search(r'queryId:"([^"]+)",operationName:"TweetResultByRestId"', res.text)
    if match:
        print("BINGO! TweetResultByRestId =", match.group(1))
        # Let's also extract the features!
        # The structure is usually: operationName:"TweetResultByRestId",operationType:"query",metadata:{featureSwitches:[...
        found = True
        break
if not found:
    print("Not found")
