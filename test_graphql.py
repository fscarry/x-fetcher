import os
import sys
import json
import requests
sys.path.insert(0, r"c:\aicode\x-fetcher")
from bookmarks import get_browser_cookies, TWITTER_BEARER_TOKEN

os.environ["http_proxy"] = "http://127.0.0.1:10808"
os.environ["https_proxy"] = "http://127.0.0.1:10808"

def test_graphql_tweet(tweet_id):
    cookies = get_browser_cookies()
    if not cookies: return
    
    # 常用 Query ID
    query_id = "VWFGPVvvwBukoHBwe1ZrcA"
    url = f"https://x.com/i/api/graphql/{query_id}/TweetResultByRestId"
    
    variables = {
        "tweetId": tweet_id,
        "withCommunity": False,
        "includePromotedContent": False,
        "withVoice": False
    }
    
    features = {
        "creator_subscriptions_tweet_preview_api_enabled": True,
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
        "responsive_web_graphql_exclude_directive_enabled": True,
        "verified_phone_label_enabled": False,
        "responsive_web_graphql_skip_user_profile_image_extensions_enabled": False,
        "responsive_web_graphql_timeline_navigation_enabled": True,
        "responsive_web_enhance_cards_enabled": False
    }

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "authorization": TWITTER_BEARER_TOKEN,
        "x-csrf-token": cookies.get("ct0", ""),
        "x-twitter-active-user": "yes",
    }
    
    params = {
        "variables": json.dumps(variables),
        "features": json.dumps(features)
    }
    
    resp = requests.get(url, headers=headers, cookies=cookies, params=params)
    print("GraphQL Status:", resp.status_code)
    try:
        print(json.dumps(resp.json(), indent=2)[:500])
    except:
        print(resp.text[:500])

test_graphql_tweet("1614271553551720449")
