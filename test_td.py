import requests, json, sys, os
from bookmarks import get_browser_cookies, TWITTER_BEARER_TOKEN

os.environ["http_proxy"] = "http://127.0.0.1:10808"
os.environ["https_proxy"] = "http://127.0.0.1:10808"

def test_tweet_detail():
    cookies = get_browser_cookies()
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "authorization": TWITTER_BEARER_TOKEN,
        "x-csrf-token": cookies.get("ct0", ""),
        "x-twitter-active-user": "yes"
    }

    variables = {"focalTweetId":"1614271553551720449","with_rux_injections":False,"includePromotedContent":True,"withCommunity":True,"withQuickPromoteEligibilityTweetFields":True,"withBirdwatchNotes":True,"withVoice":True,"withV2Timeline":True}
    
    features = {"rweb_lists_timeline_redesign_enabled":True,"responsive_web_graphql_exclude_directive_enabled":True,"verified_phone_label_enabled":False,"creator_subscriptions_tweet_preview_api_enabled":True,"responsive_web_graphql_timeline_navigation_enabled":True,"responsive_web_graphql_skip_user_profile_image_extensions_enabled":False,"tweetypie_unmention_optimization_enabled":True,"responsive_web_edit_tweet_api_enabled":True,"graphql_is_translatable_rweb_tweet_is_translatable_enabled":True,"view_counts_everywhere_api_enabled":True,"longform_notetweets_consumption_enabled":True,"responsive_web_twitter_article_tweet_consumption_enabled":False,"tweet_awards_web_tipping_enabled":False,"freedom_of_speech_not_reach_fetch_enabled":True,"standardized_nudges_misinfo":True,"tweet_with_visibility_results_prefer_gql_limited_actions_policy_enabled":True,"longform_notetweets_rich_text_read_enabled":True,"longform_notetweets_inline_media_enabled":True,"responsive_web_enhance_cards_enabled":False}
    
    field_toggles = {"withArticleRichContentState":False}
    
    url = "https://x.com/i/api/graphql/ruqaHJl-H1K8vR1a7tJ5nQ/TweetDetail"
    
    params = {
        "variables": json.dumps(variables),
        "features": json.dumps(features),
        "fieldToggles": json.dumps(field_toggles)
    }
    
    r = requests.get(url, headers=headers, cookies=cookies, params=params, timeout=10)
    print("TweetDetail status:", r.status_code)
    try:
        entries = r.json()["data"]["threaded_conversation_with_injections_v2"]["instructions"]
        for entry in entries:
            if entry["type"] == "TimelineAddEntries":
                for item in entry["entries"]:
                    if "tweet" in item["entryId"]:
                        print("SUCCESS!! Text:", item["content"]["itemContent"]["tweet_results"]["result"]["legacy"]["full_text"][:50])
                        return
    except Exception as e:
        print("Error parsing:", e)
        print("Raw:", json.dumps(r.json(), indent=2)[:500])

test_tweet_detail()
