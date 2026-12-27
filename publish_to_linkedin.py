"""
LinkedIn Auto-Poster Script (Cloud & Local)
--------------------------------------------
Publishes 1 high-impact visual post/day to LinkedIn for Akhil Roy.
- Automatically generates & attaches a 1080x1350 (4:5) infographic PNG for EVERY upcoming post.
- Enforces a 16-hour anti-cannibalization cooldown & peak IST hours guard (07:00-22:59 IST).
- Attaches native CompanyAttributedEntity mentions for verified organization URNs
  with automatic fallback to clean text + company hashtags.
"""

import os
import sys
import json
import tempfile
import urllib.request
import urllib.error
from datetime import datetime, timedelta, timezone

from generate_card_image import generate_card_png

DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_FILE = os.path.join(DIR, "posts_database.json")
CREDS_FILE = os.path.join(DIR, "credentials.json")
HISTORY_FILE = os.path.join(DIR, "published_history.json")
LOG_FILE = os.path.join(DIR, "posting_log.txt")

DEFAULT_PERSON_URN = "urn:li:person:uqUMMW_vWb"
IST = timezone(timedelta(hours=5, minutes=30))
COOLDOWN_HOURS = 16


def log(msg):
    timestamp = datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST")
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
        json.dump(history, f, indent=2, ensure_ascii=False)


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


def parse_iso_dt(ts_str):
    if not ts_str:
        return None
    try:
        dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=IST)
        return dt.astimezone(IST)
    except Exception:
        return None


def check_guards(force=False):
    if force:
        return True

    now_ist = datetime.now(IST)
    if now_ist.hour < 7 or now_ist.hour >= 23:
        log(f"Skipping run: current time {now_ist.strftime('%H:%M IST')} is outside peak window (07:00-22:59 IST).")
        return False

    history = load_history()
    latest_dt = None
    for h in history:
        dt = parse_iso_dt(h.get("published_at"))
        if dt and (latest_dt is None or dt > latest_dt):
            latest_dt = dt

    if latest_dt is not None:
        hours_since = (now_ist - latest_dt).total_seconds() / 3600.0
        if hours_since < COOLDOWN_HOURS:
            log(
                f"Skipping run: last post was {hours_since:.1f}h ago ({latest_dt.strftime('%Y-%m-%d %H:%M IST')}). "
                f"Cooldown is {COOLDOWN_HOURS}h to prevent self-cannibalization."
            )
            return False

    return True


def utf16_len(s):
    return len(s.encode("utf-16-le")) // 2


def build_mention_attributes(text, company_mentions):
    attributes = []
    for mention in company_mentions or []:
        name = mention.get("name", "")
        urn = mention.get("urn", "")
        if not name or not urn:
            continue
        idx = text.find(name)
        if idx == -1:
            continue
        attributes.append({
            "start": utf16_len(text[:idx]),
            "length": utf16_len(name),
            "value": {
                "com.linkedin.common.CompanyAttributedEntity": {
                    "company": urn
                }
            }
        })
    return attributes


def upload_image_asset(image_path, access_token, person_urn):
    reg_url = "https://api.linkedin.com/v2/assets?action=registerUpload"
    reg_payload = {
        "registerUploadRequest": {
            "owner": person_urn,
            "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
            "serviceRelationships": [{
                "identifier": "urn:li:userGeneratedContent",
                "relationshipType": "OWNER"
            }],
            "supportedUploadMechanism": ["SYNCHRONOUS_UPLOAD"]
        }
    }
    req = urllib.request.Request(
        reg_url,
        data=json.dumps(reg_payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0"
        },
        method="POST"
    )
    with urllib.request.urlopen(req) as resp:
        reg_data = json.loads(resp.read().decode("utf-8"))

    value = reg_data["value"]
    asset_urn = value["asset"]
    upload_url = value["uploadMechanism"]["com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest"]["uploadUrl"]

    with open(image_path, "rb") as f:
        img_bytes = f.read()

    for include_auth in (True, False):
        headers = {"Content-Type": "image/png"}
        if include_auth:
            headers["Authorization"] = f"Bearer {access_token}"
        put_req = urllib.request.Request(upload_url, data=img_bytes, headers=headers, method="PUT")
        try:
            with urllib.request.urlopen(put_req) as put_resp:
                if 200 <= put_resp.status < 300:
                    return asset_urn
        except urllib.error.HTTPError as e:
            if include_auth and e.code in (400, 403):
                continue
            raise
    return None


def send_ugc_post(text, access_token, person_urn, attributes=None, asset_urn=None, media_title=""):
    url = "https://api.linkedin.com/v2/ugcPosts"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0"
    }

    share_commentary = {"text": text}
    if attributes:
        share_commentary["attributes"] = attributes

    share_content = {
        "shareCommentary": share_commentary,
        "shareMediaCategory": "IMAGE" if asset_urn else "NONE"
    }
    if asset_urn:
        share_content["media"] = [{
            "status": "READY",
            "description": {"text": media_title[:200] if media_title else "Engineering Visual"},
            "media": asset_urn,
            "title": {"text": media_title[:200] if media_title else "Engineering Visual"}
        }]

    payload = {
        "author": person_urn,
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": share_content
        },
        "visibility": {
            "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
        }
    }

    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST"
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return True, resp.status, resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return False, e.code, e.read().decode("utf-8")


def publish_via_linkedin_api(post, access_token, person_urn):
    text = post["full_text"]
    should_attach_image = post.get("attach_image", True)
    asset_urn = None

    if should_attach_image:
        tmp_path = os.path.join(tempfile.gettempdir(), f"{post['id']}.png")
        try:
            generate_card_png(post, tmp_path)
            asset_urn = upload_image_asset(tmp_path, access_token, person_urn)
            if asset_urn:
                log(f"Uploaded 4:5 infographic image asset: {asset_urn}")
        except Exception as e:
            log(f"Warning: image upload failed ({e}); continuing with text post.")
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass

    attributes = build_mention_attributes(text, post.get("company_mentions"))
    media_title = post.get("base_title") or post.get("topic") or ""

    if attributes:
        ok, code, body = send_ugc_post(
            text, access_token, person_urn,
            attributes=attributes, asset_urn=asset_urn, media_title=media_title
        )
        if ok:
            return True, body, bool(asset_urn)
        if code in (400, 403):
            log(f"Company mention attribute returned HTTP {code}; retrying cleanly without attributes...")
            ok2, _, body2 = send_ugc_post(
                text, access_token, person_urn,
                attributes=None, asset_urn=asset_urn, media_title=media_title
            )
            return ok2, body2, bool(asset_urn)
        return False, body, bool(asset_urn)

    ok, _, body = send_ugc_post(
        text, access_token, person_urn,
        attributes=None, asset_urn=asset_urn, media_title=media_title
    )
    return ok, body, bool(asset_urn)


def main():
    dry_run = "--dry-run" in sys.argv
    force = "--force" in sys.argv or os.environ.get("FORCE_POST", "").lower() == "true"
    access_token, person_urn = load_credentials()

    post = get_next_scheduled_post()
    if not post:
        log("All scheduled posts have been published!")
        return

    log("=" * 60)
    log(f"Target Post ID: {post['id']} | Day {post.get('day_number', 1)} | {post['slot']}")
    log(f"Author Profile: {person_urn} (Akhil Roy)")
    log(f"Topic: {post['topic']}")
    if post.get("tagged_companies"):
        log(f"Tagged Companies: {', '.join(post['tagged_companies'])}")
    log("-" * 50)
    log(post["full_text"])
    log("-" * 50)

    if dry_run:
        attrs = build_mention_attributes(post["full_text"], post.get("company_mentions"))
        if post.get("attach_image", True):
            tmp_path = os.path.join(tempfile.gettempdir(), f"{post['id']}_dryrun.png")
            generate_card_png(post, tmp_path)
            log(f"[DRY RUN] Generated 4:5 {post.get('card_style', 'blueprint')} card ({os.path.getsize(tmp_path)} bytes): {tmp_path}")
        log(f"[DRY RUN] Verified URN attributes count: {len(attrs)}")
        log("[DRY RUN] Completed without publishing.")
        return

    if not check_guards(force=force):
        return

    if not access_token:
        log("[ERROR] Missing LINKEDIN_ACCESS_TOKEN or credentials.json.")
        sys.exit(1)

    log(f"Publishing to LinkedIn as {person_urn}...")
    success, res, has_image = publish_via_linkedin_api(post, access_token, person_urn)
    if success:
        log(f"✅ Post successfully published live on LinkedIn! (4:5 Visual attached: {has_image})")
        save_history({
            "id": post["id"],
            "published_at": datetime.now(IST).isoformat(),
            "target": person_urn,
            "topic": post["topic"],
            "slot": post["slot"],
            "tagged_companies": post.get("tagged_companies", []),
            "has_image": has_image,
            "response": res
        })
    else:
        log(f"❌ Post failed to publish: {res}")
        sys.exit(1)


if __name__ == "__main__":
    main()
