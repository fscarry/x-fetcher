import re, requests, json
session = requests.Session()
r = session.get("https://x.com/", headers={"User-Agent":"Mozilla/5.0"})
urls = re.findall(r'(https://abs\.twimg\.com/responsive-web/client-web/[^"]+\.js)', r.text)
for u in urls:
    res = session.get(u).text
    match = re.search(r'queryId:"([^"]+)",operationName:"TweetResultByRestId",operationType:"query",metadata:\{featureSwitches:\[(.*?)\]', res)
    if match:
        query_id = match.group(1)
        features_str = match.group(2)
        features_list = re.findall(r'"([^"]+)"', features_str)
        features = {f: True for f in features_list}
        print("QID:", query_id)
        print("Features:", json.dumps(features, indent=2))
        break
