import os
from tweety import Twitter
from bookmarks import get_browser_cookies

os.environ["http_proxy"] = "http://127.0.0.1:10808"
os.environ["https_proxy"] = "http://127.0.0.1:10808"

def test():
    cookies = get_browser_cookies()
    if not cookies:
        print("No cookies")
        return
        
    app = Twitter("session")
    
    # tweety expects list of dicts or a specific format?
    # Actually wait, app.load_cookies can accept a dict or string?
    # Let's check its docs by just passing dict.
    # Usually it's load_cookies({"auth_token": "...", "ct0": "..."})
    try:
        app.load_cookies(cookies)
    except Exception as e:
        print("Load cookies error:", e)
        # Maybe it takes kwargs?
        
    try:
        tweet = app.tweet_detail("1614271553551720449")
        print("Success!")
        print(tweet.text)
    except Exception as e:
        print("Fetch error:", e)

if __name__ == "__main__":
    test()
