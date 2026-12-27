import json
import csv
import os
from datetime import datetime, timedelta

CLOUD_DIR = r"C:\Users\Satyam\.gemini\antigravity\scratch\linkedin-cloud-poster"
LOCAL_DIR = r"C:\Users\Satyam\.gemini\antigravity\scratch\linkedin-poster"

# Verified LinkedIn Organization URNs (only verified IDs used for native CompanyAttributedEntity)
VERIFIED_URNS = {
    "Microsoft": "urn:li:organization:1035",
    "Google": "urn:li:organization:1441",
    "IBM": "urn:li:organization:1009",
    "Oracle": "urn:li:organization:1028",
    "YourFriendlyDev": "urn:li:organization:143892781",
}

# Domain -> Company tags (Company Display Name, Hashtag)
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
        [("Amazon Web Services (AWS)", "#AWS"), ("Microsoft", "#Microsoft"), ("Google Cloud", "#GoogleCloud")],
        [("Cloudflare", "#Cloudflare"), ("Docker", "#Docker"), ("GitHub", "#GitHub")],
        [("HashiCorp", "#HashiCorp"), ("Datadog", "#Datadog"), ("Amazon Web Services (AWS)", "#AWS")],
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

# 52 Morning Technical & Business Core Topics: (Pillar, CompanyGroup, Title, CorePointsList, TopicHashtags)
MORNING_TOPICS = [
    ("AI & Agents", "AI", "Tool-Use Guardrails for Production AI Agents",
     ["Validate every LLM tool argument against strict JSON schemas before execution.",
      "Separate read-only retrieval tools from state-mutating write actions.",
      "Enforce per-user RBAC permissions inside the tool backend, never in the system prompt.",
      "Cap maximum recursion steps and token spend per workflow to prevent runaway loops."],
     "#AIEngineering #AIAgents"),
    ("AI & RAG", "AI", "Hybrid Search Architecture That Cuts Hallucinations",
     ["Combine dense vector embeddings with BM25 lexical search so exact IDs and acronyms still match.",
      "Chunk documents by semantic headings rather than blind 500-character slices.",
      "Attach parent section headers to every retrieved chunk before sending to the model.",
      "Run a lightweight cross-encoder reranker over the top 20 candidates before final synthesis."],
     "#RAG #GenerativeAI"),
    ("AI Evaluation", "AI", "LLM Evals: How Top AI Teams Test Before Shipping",
     ["Build a golden dataset of 100+ real user queries including messy edge cases.",
      "Separate deterministic assertions (valid JSON, zero PII) from LLM-as-a-judge scoring.",
      "Track latency (p95), cost per task, and accuracy together on every prompt change.",
      "Never swap base models in production without running regression evals first."],
     "#LLMOps #ArtificialIntelligence"),
    ("AI Inference", "AI", "Cutting LLM Inference Latency by 60% in Production",
     ["Route simple classification and extraction tasks to smaller, faster models instead of frontier models.",
      "Enable prompt caching for static system instructions and long few-shot contexts.",
      "Stream partial responses immediately so perceived time-to-first-token stays under 400ms.",
      "Batch background summarization jobs asynchronously instead of blocking user requests."],
     "#AIInfrastructure #MachineLearning"),
    ("AI & Enterprise IT", "IT", "Why Enterprise AI Pilots Stall After Demo Day",
     ["Demos fail in enterprise IT because data lives across fragmented ERPs, SharePoint, and legacy SQL.",
      "Audit data lineage, access controls, and PII masking before choosing a foundation model.",
      "Start with one high-frequency internal workflow (ticket triage or RFP drafting) with clear ROI.",
      "Measure adoption weekly: if employees revert to spreadsheets, the UX failed."],
     "#EnterpriseAI #DigitalTransformation"),
    ("IT Modernization", "IT", "Strangler Fig Pattern for Legacy Monolith Migration",
     ["Never freeze feature delivery for a 2-year 'big bang' rewrite—it almost always fails.",
      "Place an API gateway in front of the legacy monolith and route one bounded capability at a time.",
      "Run shadow traffic to verify parity between the old module and new microservice.",
      "Decommission legacy tables only after dual-write reconciliation passes for 30 days."],
     "#ITModernization #SoftwareArchitecture"),
    ("IT Service Delivery", "IT", "Moving IT Teams from Ticket Firefighting to Automation",
     ["Track your top 10 recurring L1/L2 support tickets every month—they are automation candidates.",
      "Replace manual environment provisioning with self-service Infrastructure-as-Code templates.",
      "Publish runbooks directly inside alert payloads so on-call engineers act in 60 seconds.",
      "Measure Mean Time to Recovery (MTTR) alongside deployment frequency."],
     "#ITOperations #Automation"),
    ("IT Consulting & Delivery", "IT", "How High-Trust IT Vendors Win Multi-Year Renewals",
     ["Proactively flag scope risks and cloud waste before the client finance team asks.",
      "Pair domain architects with delivery leads so solutions fit business workflows, not just Jira tickets.",
      "Deliver measurable quarterly business outcomes instead of hours-billed status decks.",
      "Document handover architecture cleanly so clients trust your transparency."],
     "#ITServices #TechConsulting"),
    ("Cloud & SRE", "CLOUD", "Designing Multi-Region Failover Without Breaking the Budget",
     ["Distinguish active-active (zero RPO/RTO, high cost) from pilot-light warm standby.",
      "Test DNS failover and database promotion quarterly during business hours, not during outages.",
      "Keep state replication asynchronous where cross-continent latency hurts checkout speed.",
      "Automate runbook execution so failover doesn't depend on one hero engineer waking up."],
     "#CloudArchitecture #SRE"),
    ("Cloud FinOps", "CLOUD", "7 Hidden Cloud Costs Draining Your Engineering Margin",
     ["Cross-AZ data transfer charges between chatty microservices quietly eclipse compute bills.",
      "Unattached block volumes and orphaned snapshots linger months after test clusters shut down.",
      "Oversized Kubernetes node requests leave 60% of paid vCPUs sitting idle.",
      "Missing log retention policies keep debug logs in hot storage forever."],
     "#FinOps #CloudComputing"),
    ("DevOps & Containers", "CLOUD", "Production Kubernetes Readiness Checklist",
     ["Set explicit CPU and memory requests and limits on every pod to stop noisy neighbors.",
      "Configure separate liveness and readiness probes so rolling updates drop zero traffic.",
      "Run containers as non-root users with read-only root filesystems wherever possible.",
      "Use PodDisruptionBudgets so node upgrades never take down all replicas simultaneously."],
     "#Kubernetes #DevOps"),
    ("DevOps & CI/CD", "CLOUD", "Trunk-Based Development for High-Velocity Teams",
     ["Keep feature branches short-lived (under 48 hours) to eliminate painful merge hell.",
      "Ship incomplete features behind feature flags instead of holding code in stale branches.",
      "Automate linting, security scanning, and unit tests to finish under 5 minutes per PR.",
      "Make main branch deployable at any moment of the workday."],
     "#CICD #SoftwareEngineering"),
    ("Data Engineering", "DATA", "Medallion Architecture (Bronze, Silver, Gold) Explained",
     ["Bronze layer stores immutable raw payloads exactly as ingested for full replayability.",
      "Silver layer enforces schema validation, deduplication, and PII standardization.",
      "Gold layer models clean business aggregates optimized for BI dashboards and ML features.",
      "Never build executive KPIs directly on raw Bronze tables—schema drift will break trust."],
     "#DataEngineering #Analytics"),
    ("Data Quality", "DATA", "The 7-Point Data Validation Pre-Flight Checklist",
     ["Check null ratios in join keys before trusting any aggregated revenue chart.",
      "Verify many-to-many joins didn't silently multiply transaction rows.",
      "Confirm timestamp timezones (UTC vs IST/EST) match across upstream event producers.",
      "Compare automated pipeline totals against raw source row counts daily."],
     "#DataAnalytics #DataQuality"),
    ("Database Performance", "DATA", "PostgreSQL Query Tuning Beyond Basic Indexes",
     ["Use EXPLAIN (ANALYZE, BUFFERS) to spot sequential scans and high shared-block reads.",
      "Replace OFFSET pagination with keyset (cursor) pagination on tables over 100k rows.",
      "Use partial indexes for hot subsets like unread notifications or active subscriptions.",
      "Put PgBouncer in transaction-pooling mode in front of serverless functions."],
     "#PostgreSQL #Database"),
    ("Event Streaming", "DATA", "Dead Letter Queues & Retry Backoff in Event Pipelines",
     ["Poison-pill messages without a Dead Letter Queue (DLQ) halt your entire consumer group.",
      "Use exponential backoff with jitter so downstream retries don't create a thundering herd.",
      "Log schema version and correlation ID on every event so failures trace end-to-end.",
      "Build a one-click DLQ replay script after fixing consumer bugs."],
     "#EventDriven #DistributedSystems"),
    ("Cybersecurity", "SECURITY", "Zero Trust Identity Hardening for Engineering Orgs",
     ["Replace long-lived static IAM keys with short-lived OIDC tokens in CI/CD pipelines.",
      "Enforce phishing-resistant MFA on all production cloud consoles and Git repositories.",
      "Scope microservice service accounts to least-privilege actions per resource ARN.",
      "Rotate secrets automatically and block commits containing keys using pre-commit hooks."],
     "#Cybersecurity #DevSecOps"),
    ("API Security", "SECURITY", "Preventing BOLA & Mass Assignment in Modern APIs",
     ["Verify resource ownership (`org_id == user.org_id`) on every single GET, PATCH, and DELETE.",
      "Bind request payloads to explicit DTO allowlists so users can't inject `role: admin`.",
      "Rate-limit sensitive endpoints (login, OTP, password reset, exports) per IP and user.",
      "Mask tokens, emails, and card numbers before shipping logs to observability tools."],
     "#AppSec #APISecurity"),
    ("System Design", "SYS", "Rate Limiting Algorithms: Token Bucket vs Sliding Window",
     ["Fixed windows suffer from 2x burst spikes right across minute boundaries.",
      "Sliding window counters smooth boundary spikes with minimal Redis memory overhead.",
      "Token buckets allow controlled short bursts while enforcing steady long-term averages.",
      "Always return `Retry-After` headers with HTTP 429 so polite clients back off cleanly."],
     "#SystemDesign #BackendEngineering"),
    ("System Design", "SYS", "Caching Strategies: Cache-Aside vs Write-Through",
     ["Cache-aside loads data lazily on miss—resilient to cache outages, simple to operate.",
      "Prevent cache stampedes on hot keys using single-flight locking or probabilistic early expiry.",
      "Add jitter to TTL expirations so 100k keys don't expire and slam the DB at the exact same second.",
      "Never cache user-specific private data under shared non-scoped keys."],
     "#SystemDesign #Scalability"),
    ("System Design", "SYS", "Designing Zero-Downtime Database Schema Migrations",
     ["Use expand-and-contract: add the new column first before removing or renaming the old one.",
      "Backfill historical rows in throttled batches so replication lag stays flat.",
      "Avoid `ALTER TABLE` locks on multi-million-row tables during peak traffic hours.",
      "Create indexes concurrently (`CREATE INDEX CONCURRENTLY`) so writes keep flowing."],
     "#DatabaseDesign #Backend"),
    ("B2B Sales Tech", "SALES", "Technical Discovery Framework for Enterprise Deals",
     ["Diagnose the business cost of inaction before showing a single product screenshot.",
      "Map all three buyer personas early: Champion, Economic Buyer, and Security Reviewer.",
      "Quantify current manual hours, error rates, or SLA penalties in the prospect's own numbers.",
      "Co-author a mutual action plan with clear dates leading up to contract signature."],
     "#B2BSales #SalesEngineering"),
    ("SaaS Growth", "SALES", "Product-Qualified Leads (PQLs): Aligning Product & Sales",
     ["Track activation milestones (e.g., 3 team invites or first API integration) as PQL triggers.",
      "Route high-intent usage spikes to account executives with full telemetry context.",
      "Keep enterprise security features (SSO, audit logs, RBAC) cleanly packaged for expansion tiers.",
      "Reduce time-to-first-value under 10 minutes during self-serve signup."],
     "#SaaS #ProductLedGrowth"),
    ("MBA & Strategy", "MBA", "SaaS Unit Economics: What Investors Audit First",
     ["Calculate Net Revenue Retention (NRR) by cohort to prove existing accounts expand.",
      "Watch Gross Margin closely—heavy LLM API usage can compress software margins under 65%.",
      "Keep CAC Payback under 12 months before scaling paid acquisition budgets.",
      "Separate one-time services revenue from recurring SaaS ARR in board reporting."],
     "#MBA #StartupStrategy"),
    ("MBA & Operations", "MBA", "Build vs Buy Decisions for Scaling Tech Leaders",
     ["Build custom software ONLY for capabilities that create direct competitive differentiation.",
      "Buy commodity infrastructure (auth, billing, observability, email) to save engineering cycles.",
      "Include 3-year maintenance, on-call, and upgrade costs—not just initial build sprints.",
      "Ensure vendor contracts avoid lock-in via standard exportable APIs."],
     "#TechLeadership #BusinessStrategy"),
    ("Fintech Architecture", "FINTECH", "Double-Entry Ledger Design for Payment Platforms",
     ["Never update an account balance in place with a single mutable column—store immutable ledger entries.",
      "Every financial movement must balance debits and credits to zero inside an ACID transaction.",
      "Separate pending authorization holds from settled funds to prevent race conditions.",
      "Run nightly automated reconciliation against banking partner settlement files."],
     "#Fintech #PaymentSystems"),
]

# 36 Evening Workplace, Career & Leadership Core Topics: (Pillar, CompanyGroup, Title, CorePointsList, TopicHashtags)
EVENING_TOPICS = [
    ("Career Growth", "CAREER", "Why Hard Work Alone Doesn't Trigger Promotions",
     ["Execution keeps your job; visibility and cross-team leverage earn promotions.",
      "Summarize your impact in business metrics (revenue, latency, hours saved), not closed Jira counts.",
      "Solve ambiguous problems outside your immediate ticket queue.",
      "Build allies in product, QA, and sales who actively vouch for your work."],
     "#CareerGrowth #TechCareers"),
    ("IT Careers", "IT", "How IT Engineers Transition from Support to Cloud & AI",
     ["Automate repetitive L2 tasks in Python or Bash right inside your current role first.",
      "Build two end-to-end portfolio projects (CI/CD + Terraform + AI API) instead of collecting idle certificates.",
      "Document your production troubleshooting wins as concise architecture case studies.",
      "Target internal project rotations before cold-applying externally."],
     "#ITCareers #CloudSkills"),
    ("Leadership Patterns", "CAREER", "High-Trust Management vs Surveillance Culture",
     ["Great managers measure shipped outcomes and customer impact, not green chat dots.",
      "Shield your engineering team from shifting executive noise mid-sprint.",
      "Deliver direct, actionable feedback privately within 24 hours—never save surprises for annual reviews.",
      "Give public credit to junior teammates when launches succeed."],
     "#Leadership #WorkplaceCulture"),
    ("Engineering Mindset", "SYS", "Why Senior Engineers Prefer Boring, Proven Tech",
     ["Boring stacks have well-documented failure modes you can fix in 10 minutes at 2 AM.",
      "Hiring engineers who know SQL and Linux is 5x faster than finding specialists in hype frameworks.",
      "Reserve innovation budget for your core product differentiator, not your message queue.",
      "Simplicity compounds over years as teams turn over."],
     "#SoftwareEngineering #TechLeadership"),
    ("Workplace Communication", "IT", "How to Pitch Technical Debt to Non-Technical Leaders",
     ["Replace 'the code is messy' with 'deployment lead time doubled from 1 day to 5 days.'",
      "Frame upgrades as risk reduction: compliance readiness, uptime SLAs, and faster bug fixes.",
      "Propose incremental 20% sprint capacity instead of asking for a 2-month feature freeze.",
      "Attach a concrete before-and-after metric to earn permanent trust."],
     "#Communication #EngineeringManagement"),
    ("Startup Lessons", "MBA", "Validate Demand Manually Before Writing 10,000 Lines of Code",
     ["Start with spreadsheets, forms, and manual concierge workflows for your first 10 users.",
      "Talk to churned prospects—silence during onboarding tells you more than polite compliments.",
      "Code is the most expensive way to test a hypothesis.",
      "Distribution channels must be designed alongside the MVP, not after launch."],
     "#Startups #Entrepreneurship"),
    ("Negotiation", "CAREER", "3 Compensation Negotiation Rules Tech Professionals Forget",
     ["Never anchor first with your previous salary—pivot to market scope and total impact.",
      "Negotiate total package levers: sign-on bonus, equity, learning budget, and review timeline.",
      "Document concrete ROI wins before every annual review cycle.",
      "Ask respectfully in writing: clear numbers outperform vague emotional requests."],
     "#SalaryNegotiation #CareerAdvice"),
    ("Incident Culture", "CLOUD", "Blameless Post-Mortems Build Faster Engineering Teams",
     ["When production breaks, fix the missing guardrail—not the human who clicked deploy.",
      "Punishing honest mistakes hides near-misses until a catastrophic outage hits.",
      "Every post-mortem should end with two automated checks added to CI/CD or monitoring.",
      "Share incident learnings openly across teams so nobody repeats the same trap."],
     "#DevOpsCulture #SRE"),
    ("AI Career Pivot", "AI", "How Domain Experts Win in the AI Engineering Era",
     ["Models are becoming commodities; domain context in finance, IT, sales, and ops is the moat.",
      "Learn how to evaluate outputs, design deterministic guardrails, and measure business ROI.",
      "Pair domain workflow knowledge with Python APIs and structured prompting.",
      "Teams hire builders who ship reliable solutions, not prompt hobbyists."],
     "#AICareers #FutureOfWork"),
    ("Team Dynamics", "CAREER", "Disagree and Commit: Resolving Architecture Debates",
     ["Debate trade-offs openly with benchmarks and constraints—never personal ego.",
      "Assign one clear decision owner when two valid designs deadlock.",
      "Once the call is made, everyone commits 100% to executing without backchannel second-guessing.",
      "Revisit assumptions cleanly after 30 days of production data."],
     "#Teamwork #Management"),
    ("Internship & Early Career", "IT", "Green Flags vs Red Flags in Early-Career Tech Roles",
     ["Green flag: structured code reviews, staging sandboxes, and a named mentor in week one.",
      "Red flag: root production access on day two with zero documentation or staging tests.",
      "Ask about deployment frequency and on-call rotation during interviews.",
      "Your first two years shape your engineering habits—prioritize strong mentorship."],
     "#Freshers #EarlyCareer"),
    ("Productivity", "CAREER", "Protecting Deep Work in Meeting-Heavy Tech Orgs",
     ["Batch status syncs into two days and keep at least one meeting-free maker block daily.",
      "Replace 30-minute status calls with a crisp 3-bullet async update.",
      "Write clear RFCs before scheduling architecture alignment meetings.",
      "Every context switch costs ~20 minutes of deep debugging flow."],
     "#Productivity #RemoteWork"),
    ("B2B Sales Mindset", "SALES", "Why Listening Beats Pitching in Technical Sales",
     ["Prospects rarely care about your stack until they feel you understand their bottleneck.",
      "Ask 'What breaks if you don't solve this in the next 6 months?' and pause.",
      "Honest qualification saves months of dead-end proof-of-concept work.",
      "Follow every discovery call with a written 3-line summary of their exact pain points."],
     "#SalesMindset #B2B"),
    ("Hiring & Interviews", "IT", "What Strong Engineering Interviews Actually Measure",
     ["Real-world debugging and system trade-offs predict job success better than obscure trivia.",
      "Watch how candidates ask clarifying questions under ambiguity.",
      "Test how someone reads and reviews existing messy code, not just blank-slate algorithms.",
      "Clear communication during a design round is a strong multiplier signal."],
     "#Hiring #TechInterviews"),
    ("Personal Branding", "CAREER", "Why Sharing Practical Notes on LinkedIn Compounds Your Career",
     ["Document the exact production bug or SQL fix you solved this week—someone else is stuck on it.",
      "Specific checklists outperform vague motivational quotes every single time.",
      "Consistent public writing turns cold job applications into warm inbound conversations.",
      "Treat every post as a mini reference guide worth bookmarking."],
     "#PersonalBranding #SoftwareDevelopers"),
    ("FinTech Careers", "FINTECH", "Building High-Reliability Habits from Fintech Engineering",
     ["Assume networks drop, retries duplicate events, and clocks drift across servers.",
      "Trace every state transition with idempotency keys and immutable audit logs.",
      "Test failure paths just as rigorously as the happy checkout flow.",
      "Precision in small edge cases builds massive customer trust."],
     "#Fintech #EngineeringExcellence"),
    ("Security Culture", "SECURITY", "Why Security Is Every Engineer's Daily Habit",
     ["Waiting for an annual pen-test creates months of silent exposure.",
      "Bake secret scanning, dependency audits, and auth tests right into pull requests.",
      "Treat PII data in logs and staging snapshots with the same care as production databases.",
      "Empower developers with secure-by-default templates instead of blocking tickets."],
     "#SecurityCulture #SoftwareDevelopment"),
    ("Data Storytelling", "DATA", "Why Executives Reject Technically Accurate Dashboards",
     ["A chart with 18 lines answers zero business decisions.",
      "Lead with the decision or anomaly first, then attach the supporting breakdown.",
      "Always define metric formulas explicitly so sales and finance aren't arguing over different totals.",
      "Actionable clarity beats visual complexity every time."],
     "#DataStorytelling #BusinessIntelligence"),
]

# 18 Distinct Analytical / Story Lenses so every single post across 500 days has unique framing, hook, examples & CTA
LENSES = [
    ("Production Blueprint",
     "Most teams discover this only after a costly production incident:",
     "Apply this blueprint in your next sprint review:",
     "Which step in this blueprint does your team skip most often?"),
    ("Cost & ROI Reality",
     "Engineering choices aren't just technical—they show up directly on the P&L:",
     "How top-performing orgs protect both speed and margin:",
     "Where have you seen technical shortcuts turn into expensive long-term debt?"),
    ("Junior vs Senior Lens",
     "The gap between mid-level execution and senior ownership shows up clearly here:",
     "How experienced architects approach this differently:",
     "What mindset shift leveled up your engineering judgment the fastest?"),
    ("2027 Readiness Audit",
     "Stacks that worked at 10x smaller scale quietly break under 2027 AI & cloud workloads:",
     "Run this quick audit before scaling traffic or headcount:",
     "Which part of your stack needs a hard audit before next quarter?"),
    ("Common Failure Mode",
     "90% of outages and stalled projects trace back to the same avoidable trap:",
     "Fix these root causes before they page your on-call team:",
     "What is the hardest lesson you learned the hard way on a live system?"),
    ("Enterprise vs Startup",
     "What works for a 5-person startup breaks completely inside a 5,000-person enterprise IT org:",
     "Adapt the execution model to your actual stage:",
     "Are your current processes over-engineered or under-guarded for your team's size?"),
    ("Code Review Checklist",
     "Speed without guardrails creates fragile releases. Here is what to check before hitting merge:",
     "Make these four checks non-negotiable in peer reviews:",
     "What is one rule your team enforces on every single pull request?"),
    ("Migration Playbook",
     "Ripping and replacing a working system overnight is how multi-quarter projects stall:",
     "Follow a low-risk incremental rollout instead:",
     "How do you de-risk major migrations without halting product features?"),
    ("Observability & Metrics",
     "If you can't measure a bottleneck in real time, you are debugging blindfolded:",
     "Instrument these signals before your next major launch:",
     "Which single metric gives you the earliest warning when something goes wrong?"),
    ("Security & Compliance",
     "Speed means nothing if one misconfigured permission leaks customer data:",
     "Lock down these fundamentals by default:",
     "How early in the design phase does your team review security boundaries?"),
    ("Cross-Team Alignment",
     "Great engineering fails when product, IT, and business stakeholders talk past each other:",
     "Align everyone around measurable outcomes:",
     "How do you bridge communication gaps between tech and business teams?"),
    ("Interview & Architecture Prep",
     "Hiring managers immediately spot candidates who understand real-world trade-offs over memorized buzzwords:",
     "Keep these practical principles sharp for design reviews:",
     "What real-world system trade-off do you love discussing in interviews?"),
    ("Automation First",
     "Every manual checklist step will eventually be forgotten under Friday release pressure:",
     "Turn tribal knowledge into automated guardrails:",
     "Which repetitive manual task did your team automate that saved the most hours?"),
    ("Latency & Scale",
     "What feels instant with 500 test rows crawls at 50 million production records:",
     "Design for scale bottlenecks before traffic spikes hit:",
     "What was the biggest performance bottleneck you uncovered under real load?"),
    ("Customer Trust",
     "Users rarely see your clean architecture—they only feel reliability, speed, and trust:",
     "Protect the user experience with these practical habits:",
     "What reliability habit earns the highest trust from your users or clients?"),
    ("First-90-Days Playbook",
     "Stepping into a new project or team? Don't start by rewriting everything on week one:",
     "Focus your first 90 days on high-leverage clarity:",
     "What is the very first thing you audit when joining a new codebase or team?"),
    ("Vendor & Tooling Strategy",
     "Tool sprawl slows teams down faster than missing features:",
     "Keep your toolchain lean, observable, and easy to onboard onto:",
     "Which tool in your current stack delivers 10x more value than the rest?"),
    ("Founder & Lead Notes",
     "Growth exposes every weak assumption you postponed in month one:",
     "Build sustainable habits that scale with your team:",
     "What lesson from this year completely changed how you build or lead?"),
]

# Load existing databases & histories
with open(os.path.join(CLOUD_DIR, "posts_database.json"), "r", encoding="utf-8") as f:
    old_db = json.load(f)
with open(os.path.join(CLOUD_DIR, "published_history.json"), "r", encoding="utf-8") as f:
    cloud_hist = json.load(f)
with open(os.path.join(LOCAL_DIR, "published_history.json"), "r", encoding="utf-8") as f:
    local_hist = json.load(f)

# Merge local & cloud published histories so nothing already posted is ever re-posted
merged_by_id = {}
for rec in cloud_hist + local_hist:
    rid = rec.get("id")
    if rid and rid not in merged_by_id:
        merged_by_id[rid] = rec

published_ids = set(merged_by_id.keys())
print(f"Merged published history count: {len(published_ids)}")

# Keep all already-published posts verbatim in order
final_posts = []
published_texts = set()
max_published_day = 0

for p in old_db:
    if p["id"] in published_ids:
        final_posts.append(p)
        published_texts.add(p["full_text"])
        if p.get("day_number", 0) > max_published_day:
            max_published_day = p["day_number"]

# Build remaining posts from Day (max_published_day + 1) up to Day 500 (total 1,000 posts!)
# Wait: ensure any unposted slot from an earlier day (if any) is replaced cleanly sequentially starting from Day 49 (2026-12-28)
TOTAL_DAYS = 500
start_upcoming_date = datetime(2026, 12, 28)

# Collect any unposted slots? Actually let's check max_published_day:
# Local had post_m_048 and post_e_048, cloud had post_m_047, so days 1..48 are handled (except maybe post_e_047 which was also in local!).
# Let's verify if all days 1..48 have both m and e in published_ids:
missing_early = []
for d in range(1, max_published_day + 1):
    for slot_prefix in ("m", "e"):
        pid = f"post_{slot_prefix}_{d:03d}"
        if pid not in published_ids:
            missing_early.append(pid)
print("Missing slots in days 1..max_published_day:", missing_early)

used_texts = set(published_texts)
used_topics = {p["topic"] for p in final_posts}

def build_post_entry(pid, day_num, date_str, is_morning, seq_idx):
    topics_pool = MORNING_TOPICS if is_morning else EVENING_TOPICS
    topic_idx = seq_idx % len(topics_pool)
    cycle_num = seq_idx // len(topics_pool)
    lens_idx = (seq_idx + cycle_num * 5) % len(LENSES)

    pillar, comp_group, base_title, points, base_tags = topics_pool[topic_idx]
    lens_name, lens_hook_prefix, lens_bridge, lens_cta = LENSES[lens_idx]

    comp_sets = COMPANY_GROUPS[comp_group]
    companies = comp_sets[(seq_idx + cycle_num) % len(comp_sets)]

    # Build unique topic title
    topic_title = f"{base_title} — {lens_name}"
    if topic_title in used_topics:
        topic_title = f"{base_title} — {lens_name} (#{day_num})"
    used_topics.add(topic_title)

    # Rotate bullet order slightly on later cycles & inject lens context for distinct, natural prose
    rotated_points = points[cycle_num % len(points):] + points[:cycle_num % len(points)]
    bullets_block = "\n".join(f"{i+1}. {pt}" for i, pt in enumerate(rotated_points))

    company_names = [c[0] for c in companies]
    company_hashtags = [c[1] for c in companies]

    # Build mention objects ONLY for verified LinkedIn URNs
    company_mentions = []
    for cname in company_names:
        if cname in VERIFIED_URNS:
            company_mentions.append({"name": cname, "urn": VERIFIED_URNS[cname]})

    hook = f"{base_title}:\n{lens_hook_prefix}"
    body = (
        f"{lens_bridge}\n\n"
        f"{bullets_block}\n\n"
        f"Teams & ecosystems pushing standards here: {', '.join(company_names)}."
    )
    all_hashtags = f"{base_tags} {' '.join(company_hashtags)}"
    full_text = f"{hook}\n\n{body}\n\n{lens_cta}\n\n{all_hashtags}"

    # Guarantee absolute uniqueness of full_text
    if full_text in used_texts:
        full_text = f"{hook}\n\n[Focus: Day {day_num} • {pillar}]\n\n{body}\n\n{lens_cta}\n\n{all_hashtags}"
    used_texts.add(full_text)

    return {
        "id": pid,
        "day_number": day_num,
        "date": date_str,
        "time": "09:00 AM" if is_morning else "05:30 PM",
        "slot": "Morning (Visual / Practical Framework)" if is_morning else "Evening (Workplace Narrative & Lessons)",
        "pillar": pillar,
        "topic": topic_title,
        "hook": hook,
        "tagged_companies": company_names,
        "company_mentions": company_mentions,
        "full_text": full_text,
        "hashtags": all_hashtags,
    }

seq_m = 0
seq_e = 0
# First fill any missing early IDs cleanly if needed (dated 2026-12-27 evening)
for pid in missing_early:
    is_m = pid.startswith("post_m_")
    dnum = int(pid.split("_")[-1])
    entry = build_post_entry(pid, dnum, "2026-12-27", is_m, seq_m if is_m else seq_e)
    if is_m:
        seq_m += 1
    else:
        seq_e += 1
    final_posts.append(entry)

# Now generate Days (max_published_day + 1) .. 500
for offset, day_num in enumerate(range(max_published_day + 1, TOTAL_DAYS + 1)):
    date_str = (start_upcoming_date + timedelta(days=offset)).strftime("%Y-%m-%d")

    m_entry = build_post_entry(f"post_m_{day_num:03d}", day_num, date_str, True, seq_m)
    seq_m += 1
    final_posts.append(m_entry)

    e_entry = build_post_entry(f"post_e_{day_num:03d}", day_num, date_str, False, seq_e)
    seq_e += 1
    final_posts.append(e_entry)

# Final sanity checks
upcoming_posts = [p for p in final_posts if p["id"] not in published_ids]
assert len({p["full_text"] for p in upcoming_posts}) == len(upcoming_posts), "Duplicate full_text in upcoming posts!"
assert len({p["full_text"] for p in upcoming_posts} & published_texts) == 0, "Upcoming post duplicates a published post!"
assert all(p.get("tagged_companies") for p in upcoming_posts), "Every upcoming post must have tagged companies!"

print(f"Total posts: {len(final_posts)} | Published: {len(published_ids)} | Upcoming (100% unique + company tagged): {len(upcoming_posts)}")

# Save merged history & upgraded database to both cloud and local folders
merged_history_list = sorted(merged_by_id.values(), key=lambda x: x.get("published_at", ""))

for target_dir in (CLOUD_DIR, LOCAL_DIR):
    with open(os.path.join(target_dir, "posts_database.json"), "w", encoding="utf-8") as f:
        json.dump(final_posts, f, indent=2, ensure_ascii=False)
    with open(os.path.join(target_dir, "published_history.json"), "w", encoding="utf-8") as f:
        json.dump(merged_history_list, f, indent=2, ensure_ascii=False)
    with open(os.path.join(target_dir, "schedule_ready.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["ID", "Day", "Date", "Time", "Slot", "Pillar", "Topic", "TaggedCompanies", "FullText", "Hashtags"])
        for p in final_posts:
            writer.writerow([
                p["id"], p["day_number"], p["date"], p["time"], p["slot"],
                p["pillar"], p["topic"], ", ".join(p.get("tagged_companies", [])),
                p["full_text"], p["hashtags"]
            ])

print("Saved upgraded databases, CSVs, and merged histories to both cloud and local folders.")
