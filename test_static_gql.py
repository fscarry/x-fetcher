import requests
import json
import os
import sys

from bookmarks import get_browser_cookies, TWITTER_BEARER_TOKEN

os.environ["http_proxy"] = "http://127.0.0.1:10808"
os.environ["https_proxy"] = "http://127.0.0.1:10808"

cookies = get_browser_cookies()

query_id = "VWFGPVvvwBukoHBwe1ZrcA" # We will use the dynamically scraped one
# Wait, let's use the one we scraped locally!
# We know the latest is sBoAB5nqJTOOyR9sZ5qVLsw or similar.
# Let's scrape it again just to be safe.
import re
clean_session = requests.Session()
clean_session.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
r = clean_session.get("https://x.com/", timeout=15)
js_urls = re.findall(r'(https://abs\.twimg\.com/responsive-web/client-web/[^"]+\.js)', r.text)
for u in js_urls:
    res = clean_session.get(u, timeout=10).text
    match = re.search(r'queryId:"([^"]+)",operationName:"TweetResultByRestId"', res)
    if match:
        query_id = match.group(1)
        break

url = f"https://x.com/i/api/graphql/{query_id}/TweetResultByRestId"
variables = {
    "tweetId": "1614271553551720449",
    "withCommunity": False,
    "includePromotedContent": False,
    "withVoice": False
}

features = {
  "responsive_web_graphql_exclude_directive_enabled": True,
  "verified_phone_label_enabled": False,
  "creator_subscriptions_tweet_preview_api_enabled": True,
  "responsive_web_graphql_timeline_navigation_enabled": True,
  "responsive_web_graphql_skip_user_profile_image_extensions_enabled": False,
  "c9s_tweet_anatomy_moderator_badge_enabled": True,
  "tweetypie_unmention_optimization_enabled": True,
  "responsive_web_edit_tweet_api_enabled": True,
  "graphql_is_translatable_rweb_tweet_is_translatable_enabled": True,
  "view_counts_everywhere_api_enabled": True,
  "longform_notetweets_consumption_enabled": True,
  "responsive_web_twitter_article_tweet_consumption_enabled": False,
  "tweet_awards_web_tipping_enabled": False,
  "freedom_of_speech_not_reach_fetch_enabled": True,
  "standardized_nudges_misinfo": True,
  "tweet_with_visibility_results_prefer_gql_limited_actions_policy_enabled": True,
  "longform_notetweets_rich_text_read_enabled": True,
  "longform_notetweets_inline_media_enabled": True,
  "responsive_web_enhance_cards_enabled": False
}

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "authorization": TWITTER_BEARER_TOKEN,
    "x-csrf-token": cookies.get("ct0", ""),
    "x-twitter-active-user": "yes",
}

params = {
    "variables": json.dumps(variables),
    "features": json.dumps(features)
}

resp = requests.get(url, headers=headers, cookies=cookies, params=params, timeout=15)
print("Status:", resp.status_code)
try:
    print("Keys:", resp.json()["data"]["tweetResult"].keys())
    print("Tweet text:", resp.json()["data"]["tweetResult"]["result"]["legacy"]["full_text"])
except Exception as e:
    print("Error:", e)
    print("JSON:", json.dumps(resp.json(), indent=2)[:500])
