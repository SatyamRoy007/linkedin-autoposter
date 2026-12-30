import json
import csv
import os
from datetime import datetime, timedelta

from data_tech_posts import UNIQUE_TECH_POSTS
from data_tech_extra import UNIQUE_TECH_EXTRA
from data_career_posts import UNIQUE_CAREER_POSTS
from data_career_extra import UNIQUE_CAREER_EXTRA

CLOUD_DIR = r"C:\Users\Satyam\.gemini\antigravity\scratch\linkedin-cloud-poster"
LOCAL_DIR = r"C:\Users\Satyam\.gemini\antigravity\scratch\linkedin-poster"

VERIFIED_URNS = {
    "Microsoft": "urn:li:organization:1035",
    "Google": "urn:li:organization:1441",
    "IBM": "urn:li:organization:1009",
    "Oracle": "urn:li:organization:1028",
    "YourFriendlyDev": "urn:li:organization:143892781",
}

COMPANY_GROUPS = {
    "AI": [
        [("OpenAI", "#OpenAI"), ("Anthropic", "#Anthropic"), ("NVIDIA", "#NVIDIA")],
        [("Google DeepMind", "#GoogleDeepMind"), ("Hugging Face", "#HuggingFace"), ("Microsoft", "#Microsoft")],
        [("NVIDIA", "#NVIDIA"), ("Mistral AI", "#MistralAI"), ("Perplexity", "#Perplexity")],
        [("Anthropic", "#Anthropic"), ("Scale AI", "#ScaleAI"), ("OpenAI", "#OpenAI")],
    ],
    "IT": [
        [("Tata Consultancy Services", "#TCS"), ("Infosys", "#Infosys"), ("Accenture", "#Accenture")],
        [("Wipro", "#Wipro"), ("HCLTech", "#HCLTech"), ("IBM", "#IBM")],
        [("Accenture", "#Accenture"), ("Capgemini", "#Capgemini"), ("Microsoft", "#Microsoft")],
        [("Infosys", "#Infosys"), ("Cognizant", "#Cognizant"), ("Tata Consultancy Services", "#TCS")],
    ],
    "CLOUD": [
        [("Amazon Web Services", "#AWS"), ("Microsoft", "#Microsoft"), ("Google Cloud", "#GoogleCloud")],
        [("Cloudflare", "#Cloudflare"), ("Docker", "#Docker"), ("GitHub", "#GitHub")],
        [("HashiCorp", "#HashiCorp"), ("Datadog", "#Datadog"), ("Amazon Web Services", "#AWS")],
        [("Google Cloud", "#GoogleCloud"), ("Cloudflare", "#Cloudflare"), ("Microsoft", "#Microsoft")],
    ],
    "DATA": [
        [("Databricks", "#Databricks"), ("Snowflake", "#Snowflake"), ("Oracle", "#Oracle")],
        [("MongoDB", "#MongoDB"), ("Confluent", "#Confluent"), ("Supabase", "#Supabase")],
        [("Snowflake", "#Snowflake"), ("dbt Labs", "#dbt"), ("Fivetran", "#Fivetran")],
        [("Databricks", "#Databricks"), ("Microsoft", "#Microsoft"), ("Google", "#Google")],
    ],
    "SECURITY": [
        [("CrowdStrike", "#CrowdStrike"), ("Palo Alto Networks", "#PaloAltoNetworks"), ("Okta", "#Okta")],
        [("Zscaler", "#Zscaler"), ("Wiz", "#Wiz"), ("Microsoft", "#Microsoft")],
        [("Cloudflare", "#Cloudflare"), ("Okta", "#Okta"), ("CrowdStrike", "#CrowdStrike")],
    ],
    "SYS": [
        [("Netflix", "#Netflix"), ("Uber", "#Uber"), ("Stripe", "#Stripe")],
        [("Discord", "#Discord"), ("Shopify", "#Shopify"), ("Cloudflare", "#Cloudflare")],
        [("Stripe", "#Stripe"), ("Google", "#Google"), ("Microsoft", "#Microsoft")],
    ],
    "SALES": [
        [("Salesforce", "#Salesforce"), ("HubSpot", "#HubSpot"), ("Gong", "#Gong")],
        [("Atlassian", "#Atlassian"), ("Stripe", "#Stripe"), ("Zoho", "#Zoho")],
        [("HubSpot", "#HubSpot"), ("Salesforce", "#Salesforce"), ("Microsoft", "#Microsoft")],
    ],
    "MBA": [
        [("Y Combinator", "#YCombinator"), ("Sequoia Capital", "#Sequoia"), ("Stripe", "#Stripe")],
        [("McKinsey & Company", "#McKinsey"), ("BCG", "#BCG"), ("Bain & Company", "#Bain")],
        [("Stripe", "#Stripe"), ("Razorpay", "#Razorpay"), ("Zerodha", "#Zerodha")],
    ],
    "CAREER": [
        [("Google", "#Google"), ("Microsoft", "#Microsoft"), ("Atlassian", "#Atlassian")],
        [("Tata Consultancy Services", "#TCS"), ("Infosys", "#Infosys"), ("Accenture", "#Accenture")],
        [("Netflix", "#Netflix"), ("Amazon", "#Amazon"), ("Stripe", "#Stripe")],
    ],
    "FINTECH": [
        [("Stripe", "#Stripe"), ("Razorpay", "#Razorpay"), ("Zerodha", "#Zerodha")],
        [("PhonePe", "#PhonePe"), ("Visa", "#Visa"), ("PayPal", "#PayPal")],
    ],
}

COMPANY_BRIDGES = [
    "Relevant across ecosystems like {c}.",
    "Worth bookmarking if you build with or follow teams at {c}.",
    "Solid playbook for engineers and leads at orgs like {c}.",
    "Useful benchmark if you're interviewing or shipping with stacks like {c}.",
    "Keep this checklist handy across teams working with {c}.",
]

CAROUSEL_TEASES = [
    "Swipe through the 6-slide blueprint below — Slide 5 covers the mistake most teams catch too late.",
    "I broke down all 4 steps in this 6-slide guide — save Slide 6 for your next sprint review.",
    "Swipe right for the 6-slide breakdown (Slide 4 alone saves hours of debugging).",
    "Walk through the 6-slide playbook below — Slide 3 is where most production setups fail.",
]

with open(os.path.join(CLOUD_DIR, "posts_database.json"), "r", encoding="utf-8") as f:
    old_db = json.load(f)
with open(os.path.join(CLOUD_DIR, "published_history.json"), "r", encoding="utf-8") as f:
    cloud_hist = json.load(f)
with open(os.path.join(LOCAL_DIR, "published_history.json"), "r", encoding="utf-8") as f:
    local_hist = json.load(f)

merged_by_id = {}
for rec in cloud_hist + local_hist:
    rid = rec.get("id")
    if rid and rid not in merged_by_id:
        merged_by_id[rid] = rec
published_ids = set(merged_by_id.keys())

final_posts = []
published_texts = set()
published_titles = set()
max_published_day = 0

for p in old_db:
    if p["id"] in published_ids:
        final_posts.append(p)
        published_texts.add(p["full_text"])
        published_titles.add(p.get("base_title") or p.get("topic") or "")
        if p.get("day_number", 0) > max_published_day:
            max_published_day = p["day_number"]

# Combine and deduplicate TECH and CAREER banks
all_tech = []
seen_titles = set(published_titles)
for row in UNIQUE_TECH_POSTS + UNIQUE_TECH_EXTRA:
    if row[2] not in seen_titles:
        seen_titles.add(row[2])
        all_tech.append(row)

all_career = []
for row in UNIQUE_CAREER_POSTS + UNIQUE_CAREER_EXTRA:
    if row[2] not in seen_titles:
        seen_titles.add(row[2])
        all_career.append(row)

print(f"Available unique TECH: {len(all_tech)} | CAREER: {len(all_career)}")
assert len(all_tech) >= 365 and len(all_career) >= 365, "Need at least 365 unique posts per slot!"

TARGET_DAYS = min(len(all_tech) // 2, len(all_career) // 2)
start_upcoming_date = datetime(2026, 12, 30)
used_texts = set(published_texts)
used_bullets = set()


def make_entry(pid, day_num, date_str, time_label, slot_desc, card_style, row, idx):
    pillar, cg, title, hook, pts, cta, base_tags = row
    comp_sets = COMPANY_GROUPS[cg]
    companies = comp_sets[idx % len(comp_sets)]
    company_names = [c[0] for c in companies]
    company_hashtags = [c[1] for c in companies[:2]]
    primary_topic_tag = base_tags.split()[0] if base_tags.split() else "#Tech"
    company_mentions = [
        {"name": cname, "urn": VERIFIED_URNS[cname]}
        for cname in company_names
        if cname in VERIFIED_URNS
    ]

    bridge = COMPANY_BRIDGES[idx % len(COMPANY_BRIDGES)].format(c=", ".join(company_names))
    all_hashtags = f"{primary_topic_tag} {' '.join(company_hashtags)}"

    if card_style == "blueprint":
        tease = CAROUSEL_TEASES[idx % len(CAROUSEL_TEASES)]
        full_text = f"{hook}\n\n{tease}\n\n{bridge}\n\n{cta}\n\n{all_hashtags}"
    else:
        bullets_block = "\n".join(f"→ {pt}" for pt in pts)
        full_text = f"{hook}\n\n{bullets_block}\n\n{bridge}\n\n{cta}\n\n{all_hashtags}"

    assert full_text not in used_texts, f"Duplicate full_text at {title}"
    used_texts.add(full_text)
    for pt in pts:
        assert pt not in used_bullets, f"Duplicate bullet at {title}: {pt}"
        used_bullets.add(pt)

    return {
        "id": pid,
        "day_number": day_num,
        "date": date_str,
        "time": time_label,
        "slot": slot_desc,
        "card_style": card_style,
        "attach_image": True,
        "pillar": pillar,
        "topic": title,
        "base_title": title,
        "hook": hook,
        "card_points": pts,
        "tagged_companies": company_names,
        "company_mentions": company_mentions,
        "full_text": full_text,
        "hashtags": all_hashtags,
    }


for idx in range(TARGET_DAYS):
    day_num = max_published_day + 1 + idx
    date_str = (start_upcoming_date + timedelta(days=idx)).strftime("%Y-%m-%d")
    tech_a = all_tech[idx * 2]
    tech_b = all_tech[idx * 2 + 1]
    career_a = all_career[idx * 2]
    career_b = all_career[idx * 2 + 1]

    # Slot 1 (03:31 UTC = 09:01 AM IST - Old AM): 6-Slide PDF Carousel (Tech/AI/Cloud/IT)
    final_posts.append(
        make_entry(
            f"post_s1_{day_num:03d}", day_num, date_str, "09:01 AM IST",
            "Slot 1: 6-Slide PDF Carousel (09:01 AM IST - Old Slot)",
            "blueprint", tech_a, idx * 2,
        )
    )
    # Slot 2 (10:37 UTC = 04:07 PM IST - New Peak Afternoon): 4:5 Story Playbook (Career/Leadership/MBA)
    final_posts.append(
        make_entry(
            f"post_s2_{day_num:03d}", day_num, date_str, "04:07 PM IST",
            "Slot 2: 4:5 Story Playbook (04:07 PM IST - Peak Slot)",
            "editorial", career_a, idx * 2,
        )
    )
    # Slot 3 (12:03 UTC = 05:33 PM IST - Old PM): 6-Slide PDF Carousel (Tech/System/Security/Sales)
    final_posts.append(
        make_entry(
            f"post_s3_{day_num:03d}", day_num, date_str, "05:33 PM IST",
            "Slot 3: 6-Slide PDF Carousel (05:33 PM IST - Old Slot)",
            "blueprint", tech_b, idx * 2 + 1,
        )
    )
    # Slot 4 (18:07 UTC = 11:37 PM IST - New Peak Night): 4:5 Story Playbook (Career/Culture/Startups)
    final_posts.append(
        make_entry(
            f"post_s4_{day_num:03d}", day_num, date_str, "11:37 PM IST",
            "Slot 4: 4:5 Story Playbook (11:37 PM IST - Peak Slot)",
            "editorial", career_b, idx * 2 + 1,
        )
    )

upcoming = [p for p in final_posts if p["id"] not in published_ids]
assert len(upcoming) == TARGET_DAYS * 4
assert len({p["full_text"] for p in upcoming}) == len(upcoming)

merged_history_list = sorted(merged_by_id.values(), key=lambda x: x.get("published_at", ""))

for target_dir in (CLOUD_DIR, LOCAL_DIR):
    with open(os.path.join(target_dir, "posts_database.json"), "w", encoding="utf-8") as f:
        json.dump(final_posts, f, indent=2, ensure_ascii=False)
    with open(os.path.join(target_dir, "published_history.json"), "w", encoding="utf-8") as f:
        json.dump(merged_history_list, f, indent=2, ensure_ascii=False)
    with open(os.path.join(target_dir, "schedule_ready.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["ID", "Day", "Date", "Time", "Slot", "Pillar", "Topic", "TaggedCompanies", "ImageOrCarousel", "FullText", "Hashtags"])
        for p in final_posts:
            fmt = "6-Slide PDF" if p.get("card_style") == "blueprint" else ("4:5 PNG" if p.get("attach_image") else "Text")
            writer.writerow([
                p["id"], p["day_number"], p["date"], p["time"], p["slot"],
                p["pillar"], p["topic"], ", ".join(p.get("tagged_companies", [])),
                fmt, p["full_text"], p["hashtags"]
            ])

print(f"SUCCESS: {TARGET_DAYS} days x 4/day = {len(upcoming)} unique visual posts queued! Total DB: {len(final_posts)}")
