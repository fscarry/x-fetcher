import requests
import json
import re
import os
import sys

from bookmarks import get_browser_cookies, TWITTER_BEARER_TOKEN

os.environ["http_proxy"] = "http://127.0.0.1:10808"
os.environ["https_proxy"] = "http://127.0.0.1:10808"

def diagnostic_test():
    cookies = get_browser_cookies()
    if not cookies:
        print("Cookies missing!")
        return
    
    clean_session = requests.Session()
    clean_session.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"})
    r = clean_session.get("https://x.com/", timeout=15)
    js_urls = re.findall(r'(https://abs\.twimg\.com/responsive-web/client-web/[^"]+\.js)', r.text)
    
    query_id = None
    features = {}
    for u in js_urls:
         res = clean_session.get(u, timeout=10).text
         match = re.search(r'queryId:"([^"]+)",operationName:"TweetResultByRestId",operationType:"query",metadata:\{featureSwitches:\[(.*?)\]', res)
         if match:
             query_id = match.group(1)
             features_list = re.findall(r'"([^"]+)"', match.group(2))
             features = {f: True for f in features_list}
             break
             
    if not query_id:
        print("Failed to find query ID")
        return
        
    print(f"Query ID: {query_id}")
    
    # Try calling the API
    url = f"https://x.com/i/api/graphql/{query_id}/TweetResultByRestId"
    variables = {
        "tweetId": "1614271553551720449",
        "withCommunity": True,        # Testing True
        "includePromotedContent": True, # Testing True
        "withVoice": True             # Testing True
    }
    
    # Wait, some features MUST be false or missing?
    # Let's see what happens if we use exactly the features we scraped, all True
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "authorization": TWITTER_BEARER_TOKEN,
        "x-csrf-token": cookies.get("ct0", ""),
        "x-twitter-active-user": "yes",
        # "x-twitter-client-language": "en" # Try adding this?
    }
    
    params = {
        "variables": json.dumps(variables),
        "features": json.dumps(features)
    }
    
    resp = requests.get(url, headers=headers, cookies=cookies, params=params, timeout=15)
    print("Status:", resp.status_code)
    try:
        print("JSON length:", len(resp.text))
        print("Full response:", json.dumps(resp.json(), indent=2)[:2000])
    except:
        print("Raw text:", resp.text[:2000])

if __name__ == "__main__":
    diagnostic_test()
