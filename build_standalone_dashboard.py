import json
import os
from datetime import datetime

DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(DIR, "posts_database.json")
HISTORY_FILE = os.path.join(DIR, "published_history.json")
DASHBOARD_FILE = os.path.join(DIR, "dashboard.html")

with open(DB_FILE, "r", encoding="utf-8") as f:
    posts = json.load(f)

history = []
if os.path.exists(HISTORY_FILE):
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            history = json.load(f)
    except Exception:
        history = []

published_ids = {h.get("id") for h in history if h.get("id")}
live_count = sum(1 for p in posts if p["id"] in published_ids)
remaining_count = len(posts) - live_count
total_days = max((p.get("day_number", 1) for p in posts), default=1)
next_post = next((p for p in posts if p["id"] not in published_ids), None)

next_run_label = f"Day {next_post['day_number']} ({next_post['time']})" if next_post else "Campaign Complete"
next_topic_label = next_post["topic"] if next_post else f"All {len(posts)} posts published"
updated_at = datetime.now().strftime("%Y-%m-%d %H:%M")

# Escape '</' so embedded JSON can never prematurely close <script>
posts_json_str = json.dumps(posts, ensure_ascii=False).replace("</", "<\\/")
history_json_str = json.dumps(history, ensure_ascii=False).replace("</", "<\\/")

html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Akhil Roy | {total_days}-Day LinkedIn Automation Hub ({len(posts)} Posts)</title>
  <style>
    :root {{
      --primary: #0a66c2;
      --bg: #f3f2ef;
      --card-bg: #ffffff;
      --text: #191919;
      --subtext: #5e5e5e;
      --border: #e0e0e0;
      --success: #057642;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
    body {{ background: var(--bg); color: var(--text); padding: 24px; }}
    header {{ background: var(--card-bg); padding: 24px; border-radius: 12px; border: 1px solid var(--border); margin-bottom: 24px; box-shadow: 0 2px 4px rgba(0,0,0,0.04); position: sticky; top: 12px; z-index: 100; }}
    h1 {{ color: var(--primary); font-size: 24px; margin-bottom: 8px; display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
    .status-badge {{ display: inline-block; background: #e8f5e9; color: var(--success); font-weight: 600; padding: 4px 12px; border-radius: 16px; font-size: 13px; }}
    .updated-badge {{ display: inline-block; background: #eef3f8; color: var(--subtext); font-weight: 500; padding: 4px 10px; border-radius: 16px; font-size: 12px; margin-left: auto; }}
    .profile-link {{ font-size: 14px; color: var(--primary); font-weight: 600; text-decoration: none; display: inline-flex; align-items: center; gap: 4px; }}
    .profile-link:hover {{ text-decoration: underline; }}
    .stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 16px; margin-top: 16px; }}
    .stat-card {{ background: #f8fafc; border: 1px solid var(--border); padding: 14px; border-radius: 8px; }}
    .stat-card .num {{ font-size: 20px; font-weight: bold; color: var(--primary); }}
    .stat-card .lbl {{ font-size: 13px; color: var(--subtext); margin-top: 2px; }}
    .controls {{ display: flex; gap: 8px; margin: 18px 0 0 0; flex-wrap: wrap; align-items: center; }}
    .btn {{ background: var(--primary); color: white; border: none; padding: 8px 16px; border-radius: 20px; font-weight: 600; cursor: pointer; text-decoration: none; font-size: 13px; display: inline-flex; align-items: center; gap: 6px; }}
    .btn:hover {{ background: #004182; }}
    .btn-secondary {{ background: white; color: var(--primary); border: 1px solid var(--primary); }}
    .btn-secondary:hover {{ background: #f0f7ff; }}
    .btn-live {{ background: var(--success); color: white; }}
    .btn-live:hover {{ background: #045b32; }}
    .filter-btn {{ background: white; border: 1px solid var(--border); padding: 6px 14px; border-radius: 20px; font-size: 13px; cursor: pointer; }}
    .filter-btn.active {{ background: var(--primary); color: white; border-color: var(--primary); font-weight: bold; }}
    .search-input {{ padding: 6px 14px; border-radius: 20px; border: 1px solid var(--border); font-size: 13px; width: 220px; outline: none; }}
    .day-selector {{ padding: 6px 12px; border-radius: 20px; border: 1px solid var(--border); font-size: 13px; outline: none; background: white; }}
    .counter-info {{ font-size: 13px; font-weight: bold; color: var(--subtext); margin-left: auto; }}
    .posts-container {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(440px, 1fr)); gap: 20px; }}
    .post-card {{ background: var(--card-bg); border-radius: 10px; border: 1px solid var(--border); padding: 20px; display: flex; flex-direction: column; justify-content: space-between; box-shadow: 0 1px 3px rgba(0,0,0,0.05); }}
    .post-card.published {{ border-left: 6px solid var(--success); }}
    .post-card.queued {{ border-left: 6px solid var(--primary); }}
    .card-header {{ display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 10px; gap: 8px; }}
    .slot-pill {{ font-size: 12px; font-weight: bold; padding: 4px 10px; border-radius: 12px; display: inline-block; }}
    .slot-morning {{ background: #fff3e0; color: #e65100; }}
    .slot-evening {{ background: #e8eaf6; color: #283593; }}
    .pillar-tag {{ font-size: 11px; background: #eef3f8; color: var(--primary); padding: 2px 8px; border-radius: 6px; font-weight: 600; margin-top: 6px; display: inline-block; }}
    .state-tag {{ font-size: 11px; font-weight: bold; padding: 3px 8px; border-radius: 8px; margin-top: 6px; display: inline-block; }}
    .state-live {{ background: #e8f5e9; color: var(--success); }}
    .state-queue {{ background: #e0f2fe; color: #0369a1; }}
    .company-row {{ display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 10px; }}
    .company-pill {{ font-size: 11px; background: #f1f5f9; color: #334155; border: 1px solid #cbd5e1; padding: 2px 8px; border-radius: 10px; font-weight: 600; }}
    .published-meta {{ font-size: 11px; color: var(--subtext); margin-top: 4px; }}
    .post-body {{ font-size: 14px; line-height: 1.5; white-space: pre-wrap; background: #fafafa; border: 1px solid #f0f0f0; border-radius: 8px; padding: 14px; max-height: 280px; overflow-y: auto; margin-bottom: 14px; color: #333; }}
    .card-footer {{ display: flex; gap: 8px; justify-content: flex-end; align-items: center; flex-wrap: wrap; }}
    .btn-sm {{ font-size: 12px; padding: 6px 12px; border-radius: 14px; }}
  </style>
</head>
<body>

  <header>
    <h1>
      <svg width="24" height="24" viewBox="0 0 24 24" fill="#0a66c2"><path d="M19 3a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h14m-.5 15.5v-5.3a3.26 3.26 0 0 0-3.26-3.26c-.85 0-1.84.52-2.28 1.3v-1.11h-2.79v8.37h2.79v-4.93c0-.77.62-1.4 1.39-1.4a1.4 1.4 0 0 1 1.4 1.4v4.93h2.75M6.46 10.9h2.8v8.37h-2.8v-8.37M7.86 6.55a1.63 1.63 0 1 0 0 3.26 1.63 1.63 0 0 0 0-3.26Z"/></svg>
      Akhil Roy | {total_days}-Day LinkedIn Automation Hub ({len(posts)} Posts)
      <span class="status-badge">⚡ Cloud Auto-Posting Active</span>
      <span class="updated-badge">Updated: {updated_at}</span>
    </h1>
    <p style="color: var(--subtext); margin-top: 4px;">
      Publishing 4 visual posts daily via GitHub Actions to <a class="profile-link" href="https://www.linkedin.com/in/akhil-roy-bb0908234/" target="_blank">linkedin.com/in/akhil-roy-bb0908234 ↗</a> (09:01 AM, 04:07 PM, 05:33 PM &amp; 11:37 PM IST) — 2x 6-Slide PDF Carousels + 2x 4:5 Story Playbooks, 0% repetition, domain-matched company tags.
    </p>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="num" id="totalPostsCount">{len(posts)}</div>
        <div class="lbl">Total Posts ({total_days} Days)</div>
      </div>
      <div class="stat-card">
        <div class="num" id="livePostsCount" style="color: var(--success);">{live_count}</div>
        <div class="lbl">Live on Your Profile</div>
      </div>
      <div class="stat-card">
        <div class="num" id="remainingPostsCount">{remaining_count}</div>
        <div class="lbl">Unique 4:5 Visual Queue</div>
      </div>
      <div class="stat-card">
        <div class="num" style="color: #0369a1; font-size: 16px;">{next_run_label}</div>
        <div class="lbl" title="{next_topic_label}">Next Queued: {next_topic_label[:42]}{"..." if len(next_topic_label) > 42 else ""}</div>
      </div>
    </div>

    <div class="controls">
      <span style="font-size: 13px; font-weight: bold; color: var(--subtext);">Filter:</span>
      <button class="filter-btn active" data-filter="All" onclick="filterPosts('All')">All {total_days} Days ({len(posts)} Posts)</button>
      <button class="filter-btn" data-filter="LIVE" onclick="filterPosts('LIVE')">✅ Live ({live_count})</button>
      <button class="filter-btn" data-filter="QUEUED" onclick="filterPosts('QUEUED')">⏳ Queued ({remaining_count})</button>
      <button class="filter-btn" data-filter="Carousel" onclick="filterPosts('Carousel')">📑 6-Slide Carousels</button>
      <button class="filter-btn" data-filter="Playbook" onclick="filterPosts('Playbook')">🖼️ 4:5 Visual Playbooks</button>
      <button class="filter-btn" data-filter="AI" onclick="filterPosts('AI')">AI &amp; Agents</button>
      <button class="filter-btn" data-filter="IT" onclick="filterPosts('IT')">IT &amp; Enterprise</button>
      <button class="filter-btn" data-filter="Cloud" onclick="filterPosts('Cloud')">Cloud &amp; DevOps</button>
      <button class="filter-btn" data-filter="Data" onclick="filterPosts('Data')">Data</button>
      <button class="filter-btn" data-filter="Security" onclick="filterPosts('Security')">Cybersecurity</button>
      <button class="filter-btn" data-filter="Sales" onclick="filterPosts('Sales')">Sales &amp; SaaS</button>

      <input type="text" id="searchInput" class="search-input" placeholder="Search topic, company, date..." oninput="searchPosts()" />

      <select class="day-selector" id="dayJump" onchange="jumpToDay(this.value)">
        <option value="">Jump to Day...</option>
      </select>

      <button class="btn btn-secondary btn-sm" onclick="jumpToNextQueued()">⏭ Next Queued</button>

      <span class="counter-info" id="showingCount">Showing all {len(posts)} posts</span>
    </div>
  </header>

  <div class="posts-container" id="postsContainer"></div>

  <script>
    const allPosts = {posts_json_str};
    const historyList = {history_json_str};
    const historyById = new Map();
    historyList.forEach(h => {{
      if (h && h.id) historyById.set(h.id, h);
    }});
    let currentFilter = 'All';

    document.addEventListener("DOMContentLoaded", () => {{
      const daySelect = document.getElementById('dayJump');
      const totalDays = {total_days};
      const dayDateMap = new Map();
      allPosts.forEach(p => {{
        if (!dayDateMap.has(p.day_number)) dayDateMap.set(p.day_number, p.date);
      }});
      for (let i = 1; i <= totalDays; i++) {{
        const opt = document.createElement('option');
        opt.value = i;
        opt.textContent = `Day ${{i}} (${{dayDateMap.get(i) || ''}})`;
        daySelect.appendChild(opt);
      }}

      renderPosts(allPosts);
    }});

    function extractShareUrn(record) {{
      if (!record || !record.response) return null;
      try {{
        const parsed = typeof record.response === 'string' ? JSON.parse(record.response) : record.response;
        return parsed && parsed.id ? parsed.id : null;
      }} catch (e) {{
        return null;
      }}
    }}

    function formatPublishedAt(isoStr) {{
      if (!isoStr) return '';
      return isoStr.replace('T', ' ').slice(0, 16);
    }}

    function renderPosts(posts) {{
      const container = document.getElementById('postsContainer');
      document.getElementById('showingCount').textContent = `Showing ${{posts.length}} of ${{allPosts.length}} posts`;

      if (posts.length === 0) {{
        container.innerHTML = "<p style='padding: 20px; color: var(--subtext);'>No posts found matching filter.</p>";
        return;
      }}

      container.innerHTML = posts.map(p => {{
        const record = historyById.get(p.id);
        const isLive = Boolean(record);
        const isMorning = p.slot.includes('Morning') || p.slot.includes('Blueprint') || p.slot.includes('09:0') || p.slot.includes('Carousel');
        const pillClass = isMorning ? 'slot-morning' : 'slot-evening';
        const cardClass = isLive ? 'published' : 'queued';
        const timeIcon = p.attach_image ? '🖼️' : (isMorning ? '🌅' : '🌇');
        const encodedText = encodeURIComponent(p.full_text);
        const shareUrn = extractShareUrn(record);
        const publishedTime = record ? formatPublishedAt(record.published_at) : '';
        const companies = Array.isArray(p.tagged_companies) ? p.tagged_companies : [];
        const visualBadge = p.attach_image ? '<span class="pillar-tag" style="background:#f3e8ff;color:#6b21a8;">🖼️ 4:5 Card</span>' : '';
        const companyPills = companies.length
          ? `<div class="company-row">${{companies.map(c => `<span class="company-pill">🏢 ${{escapeHtml(c)}}</span>`).join('')}}</div>`
          : '';
        const actionButton = shareUrn
          ? `<a class="btn btn-live btn-sm" href="https://www.linkedin.com/feed/update/${{encodeURIComponent(shareUrn)}}/" target="_blank">🔗 View Live Post</a>`
          : `<a class="btn btn-sm" href="https://www.linkedin.com/feed/?shareActive=true&text=${{encodedText}}" target="_blank">${{isLive ? '👀 Composer' : '🚀 Post Now'}}</a>`;

        return `
          <div class="post-card ${{cardClass}}" id="card_${{p.id}}" data-day="${{p.day_number}}">
            <div>
              <div class="card-header">
                <div>
                  <span class="slot-pill ${{pillClass}}">${{timeIcon}} ${{escapeHtml(p.date)}} • ${{escapeHtml(p.time)}}</span>
                  <div class="pillar-tag">${{escapeHtml(p.pillar || 'Tech')}}</div>
                  ${{visualBadge}}
                  ${{isLive
                    ? '<span class="state-tag state-live">✅ LIVE ON LINKEDIN</span>'
                    : '<span class="state-tag state-queue">⏳ QUEUED</span>'}}
                  ${{publishedTime ? `<div class="published-meta">Published: ${{escapeHtml(publishedTime)}}</div>` : ''}}
                </div>
                <strong style="font-size: 13px; color: var(--primary); background: #eef3f8; padding: 2px 8px; border-radius: 6px; white-space: nowrap;">Day ${{p.day_number}}</strong>
              </div>
              <h3 style="font-size: 16px; margin: 8px 0 8px 0;">${{escapeHtml(p.topic)}}</h3>
              ${{companyPills}}
              <div class="post-body">${{escapeHtml(p.full_text)}}</div>
            </div>
            <div class="card-footer">
              <button class="btn btn-secondary btn-sm" onclick="copyPost('${{p.id}}', this)">📋 Copy</button>
              ${{actionButton}}
            </div>
          </div>
        `;
      }}).join('');
    }}

    function filterPosts(type) {{
      currentFilter = type;
      document.querySelectorAll('.filter-btn').forEach(b => {{
        b.classList.toggle('active', b.getAttribute('data-filter') === type);
      }});
      applyFilterAndSearch();
    }}

    function searchPosts() {{
      applyFilterAndSearch();
    }}

    function jumpToDay(dayNum) {{
      if (!dayNum) return;
      document.getElementById('searchInput').value = '';
      filterPosts('All');
      setTimeout(() => {{
        const card = document.querySelector(`[data-day="${{dayNum}}"]`);
        if (card) {{
          card.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
          card.style.outline = "3px solid #0a66c2";
          setTimeout(() => card.style.outline = "none", 2500);
        }}
      }}, 50);
    }}

    function jumpToNextQueued() {{
      document.getElementById('searchInput').value = '';
      filterPosts('All');
      const nextPost = allPosts.find(p => !historyById.has(p.id));
      if (!nextPost) return;
      setTimeout(() => {{
        const card = document.getElementById(`card_${{nextPost.id}}`);
        if (card) {{
          card.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
          card.style.outline = "3px solid #0a66c2";
          setTimeout(() => card.style.outline = "none", 2500);
        }}
      }}, 50);
    }}

    function applyFilterAndSearch() {{
      const q = document.getElementById('searchInput').value.toLowerCase();
      let filtered = allPosts;

      if (currentFilter === 'LIVE') {{
        filtered = filtered.filter(p => historyById.has(p.id));
      }} else if (currentFilter === 'QUEUED') {{
        filtered = filtered.filter(p => !historyById.has(p.id));
      }} else if (currentFilter === 'Carousel' || currentFilter === 'Playbook') {{
        filtered = filtered.filter(p => p.slot.includes(currentFilter));
      }} else if (currentFilter !== 'All') {{
        const cf = currentFilter.toLowerCase();
        filtered = filtered.filter(p =>
          (p.pillar || '').toLowerCase().includes(cf) ||
          (p.hashtags || '').toLowerCase().includes(cf) ||
          (p.tagged_companies || []).some(c => c.toLowerCase().includes(cf))
        );
      }}

      if (q) {{
        filtered = filtered.filter(p =>
          p.topic.toLowerCase().includes(q) ||
          p.full_text.toLowerCase().includes(q) ||
          p.date.includes(q) ||
          (p.pillar || '').toLowerCase().includes(q) ||
          (p.tagged_companies || []).some(c => c.toLowerCase().includes(q))
        );
      }}

      renderPosts(filtered);
    }}

    function copyPost(id, btn) {{
      const post = allPosts.find(p => p.id === id);
      if (post) {{
        navigator.clipboard.writeText(post.full_text).then(() => {{
          if (btn) {{
            const original = btn.textContent;
            btn.textContent = '✅ Copied!';
            setTimeout(() => btn.textContent = original, 1500);
          }}
        }});
      }}
    }}

    function escapeHtml(text) {{
      return String(text)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
    }}
  </script>
</body>
</html>
"""

with open(DASHBOARD_FILE, "w", encoding="utf-8") as f:
    f.write(html_content)

print(f"Dashboard updated: {live_count} live, {remaining_count} queued ({total_days} days / {len(posts)} total) -> {DASHBOARD_FILE}")
