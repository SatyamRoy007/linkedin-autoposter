"""
LinkedIn Auto-Poster Script (Cloud & Local)
--------------------------------------------
Publishes scheduled posts to LinkedIn for Akhil Roy.
"""

import os
import sys
import json
import urllib.request
import urllib.error
from datetime import datetime

DIR = os.path.dirname(__file__)
DATABASE_FILE = os.path.join(DIR, "posts_database.json")
CREDS_FILE = os.path.join(DIR, "credentials.json")
HISTORY_FILE = os.path.join(DIR, "published_history.json")
LOG_FILE = os.path.join(DIR, "posting_log.txt")

DEFAULT_PERSON_URN = "urn:li:person:uqUMMW_vWb"

def log(msg):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    formatted = f"[{timestamp}] {msg}"
    print(formatted)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(formatted + "\n")
    except Exception:
        pass

def load_credentials():
    env_token = (os.environ.get("LINKEDIN_ACCESS_TOKEN") or "").strip()
    person_urn = (os.environ.get("LINKEDIN_PERSON_URN") or "").strip() or DEFAULT_PERSON_URN
    access_token = env_token or None

    if not access_token and os.path.exists(CREDS_FILE):
        try:
            with open(CREDS_FILE, "r", encoding="utf-8") as f:
                creds = json.load(f)
                access_token = creds.get("access_token")
                person_urn = creds.get("person_urn") or DEFAULT_PERSON_URN
        except Exception as e:
            log(f"Warning reading credentials.json: {e}")
            
    return access_token, person_urn

def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_history(record):
    history = load_history()
    history.append(record)
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)

def load_posts():
    with open(DATABASE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def get_next_scheduled_post():
    posts = load_posts()
    history = load_history()
    published_ids = {h["id"] for h in history}
    
    for p in posts:
        if p["id"] not in published_ids:
            return p
            
    return None

def publish_via_linkedin_api(text, access_token, person_urn):
    url = "https://api.linkedin.com/v2/ugcPosts"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0"
    }
    
    payload = {
        "author": person_urn,
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {
                    "text": text
                },
                "shareMediaCategory": "NONE"
            }
        },
        "visibility": {
            "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
        }
    }
    
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req) as resp:
            resp_body = resp.read().decode("utf-8")
            return True, resp_body
    except urllib.error.HTTPError as e:
        error_msg = e.read().decode("utf-8")
        return False, error_msg

def main():
    dry_run = "--dry-run" in sys.argv
    access_token, person_urn = load_credentials()

    post = get_next_scheduled_post()
    if not post:
        log("All scheduled posts have been published!")
        return

    log("=" * 60)
    log(f"Target Post ID: {post['id']} | Day {post.get('day_number', 1)} | {post['slot']}")
    log(f"Author Profile: {person_urn} (Akhil Roy)")
    log(f"Topic: {post['topic']}")
    log("-" * 50)
    log(post["full_text"])
    log("-" * 50)

    if dry_run:
        log("[DRY RUN] Completed without publishing.")
        return

    if not access_token:
        log("[ERROR] Missing LINKEDIN_ACCESS_TOKEN or credentials.json.")
        sys.exit(1)

    log(f"Publishing to LinkedIn as {person_urn}...")
    success, res = publish_via_linkedin_api(post["full_text"], access_token, person_urn)
    if success:
        log("✅ Post successfully published live on LinkedIn!")
        save_history({
            "id": post["id"],
            "published_at": datetime.now().isoformat(),
            "target": person_urn,
            "topic": post["topic"],
            "slot": post["slot"],
            "response": res
        })
    else:
        log(f"❌ Post failed to publish: {res}")
        sys.exit(1)

if __name__ == "__main__":
    main()
