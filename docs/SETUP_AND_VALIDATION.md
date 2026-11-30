# GitHub Profile Maintenance, Migration & Validation Guide

Documentation for `arudkumaran19/arudkumaran19`: covering repository structure, semantic colour system, migrated repositories, analytics fallbacks, and validation checks.

---

## 1. Profile Repository Structure

```text
.
├── .github/
│   └── workflows/
│       └── snake.yml                   # Daily GitHub Action generating contribution snake SVGs
├── assets/
│   ├── hero-banner.svg                 # Charcoal & multi-accent hero banner (violet/blue/teal/amber)
│   ├── about-focus-strip.svg           # 4-pillar About Me focus strip
│   ├── what-i-do-cards.svg             # 5 color-coded engineering capability cards
│   ├── analytics-telemetry.svg         # Live public + private KPI & polyglot telemetry Bento card
│   ├── analytics-insights.svg          # Live monthly build momentum & weekday coding rhythm insights card
│   ├── partnership-models.svg          # 3-card Bento collaboration & partnership value strip
│   ├── footer-banner.svg               # Multi-stop closing statement banner
│   ├── arch-aserona-platform.svg       # Aserona Platform healthcare + LangGraph icon & diagram
│   ├── arch-canopiq.svg                # CANOPIQ hybrid Rust/Java/PyTorch icon & diagram
│   ├── arch-urbanflow-ai.svg           # UrbanFlow AI 2-person mobility ML icon & diagram
│   ├── arch-pos-inventory.svg          # POS & Inventory concurrency/audit icon & diagram
│   ├── arch-ecommerce-platform.svg     # E-Commerce Platform storefront/idempotency icon & diagram
│   ├── arch-lifedrop.svg               # LifeDrop MERN + Socket.IO icon & diagram
│   ├── arch-erail-lanka.svg            # E-Rail Lanka Strategy pricing & OpenPDF icon & diagram
│   └── arch-pedalpower.svg             # PedalPower MVC & custom DSA icon & diagram
├── scripts/
│   └── generate_analytics.py           # Zero-dependency Python GraphQL -> SVG telemetry generator
├── docs/
│   ├── workflows/
│   │   └── analytics.yml               # Workflow template to refresh analytics SVGs daily (requires workflow scope)
│   └── SETUP_AND_VALIDATION.md         # Maintenance & fallback reference
└── README.md                           # Unified multi-accent interactive profile README
```

---

## 2. Semantic Colour System

- **Base Surface:** `#090D16` / `#111827` (Charcoal / Near-Black) with `#1E293B` borders
- **AI & Agentic Systems:** Violet (`#8B5CF6`, `#A78BFA`)
- **Core Software Engineering:** Electric Blue (`#3B82F6`, `#2563EB`)
- **Healthcare & Analytics:** Teal & Cyan (`#14B8A6`, `#2DD4BF`, `#38BDF8`)
- **AgriTech, Mobility & Security:** Emerald (`#10B981`, `#34D399`)
- **Commerce, Transport & Innovation:** Amber & Coral (`#F59E0B`, `#FB7185`, `#E11D48`)

---

## 3. Migrated Public Repositories under `arudkumaran19`

| Target Repository | Visibility | Provenance & Sanitization Applied |
| :--- | :--- | :--- |
| `https://github.com/arudkumaran19/lifedrop` | Public | Clean solo-owned repository (`arudkumaran19/lifedrop`) with flattened history and sanitized docs. |
| `https://github.com/arudkumaran19/erail-lanka` | Public | Migrated from scrubbed local `ERailLanka_Payment_Module`: `target/` and `.idea/` removed, hardcoded SQL Server password replaced with `${DB_PASSWORD}`, `.env.example` added. |
| `https://github.com/arudkumaran19/pedalpower` | Public | Migrated from scrubbed local `bikerentalsystem`: `target/`, `.idea/`, stray files, and uploaded JPGs removed; sample `data/*.txt` anonymized; `README.md` added. |

---

## 4. Analytics Endpoints & Fallback Options

| Widget | Primary Endpoint | Fallback / Self-Host Option |
| :--- | :--- | :--- |
| **Typing SVG** | `https://readme-typing-svg.herokuapp.com` | Self-host [`DenverCoder1/readme-typing-svg`](https://github.com/DenverCoder1/readme-typing-svg) |
| **GitHub Stats & Top Langs** | `https://github-readme-stats.vercel.app` | `https://github-readme-stats-fast.vercel.app` or fork [`anuraghazra/github-readme-stats`](https://github.com/anuraghazra/github-readme-stats) |
| **Streak Stats** | `https://streak-stats.demolab.com` | Self-host [`DenverCoder1/github-readme-streak-stats`](https://github.com/DenverCoder1/github-readme-streak-stats) |
| **Activity Graph** | `https://github-readme-activity-graph.ashutosh-dwivedi0710.workers.dev/graph` | Deploy Cloudflare Worker from [`Ashutosh00710/github-readme-activity-graph`](https://github.com/Ashutosh00710/github-readme-activity-graph) |
| **Telemetry & Insights SVGs** | `scripts/generate_analytics.py` | Copy `docs/workflows/analytics.yml` to `.github/workflows/analytics.yml` (needs `workflow` OAuth scope) and optionally set `PROFILE_STATS_TOKEN` secret for daily automated private + public sync |
| **Contribution Snake** | `.github/workflows/snake.yml` (`output` branch) | Trigger manually via **Actions -> Generate Contribution Snake** |

---

## 5. Verification Checklist

- [x] Executive corporate tone, unified monochrome `flat-square` badges, ADR/governance positioning, and enterprise technology matrix applied across `README.md` and `assets/`
- [x] Recent repositories (`CANOPIQ` Phase 6 backend & PostgreSQL 18 RLS, `ecommerce-platform`, `Sheha-75/UrbanFlow_AI`) audited from source and deleted repositories pruned
- [x] All 8 featured projects share one cohesive `900px` dark-charcoal SVG architecture design system with integrated domain-specific project SVG icons
- [x] `arudkumaranv@gmail.com` and `https://www.linkedin.com/in/arudkumaran-vengadeswaran` configured
- [x] Aserona Platform and CANOPIQ showcased cleanly as private architectural case studies without exposing private URLs
- [x] Privacy and scope exclusions verified across README, assets, and migrated repos
- [x] Public profile (`https://github.com/arudkumaran19`) live at HTTP `200`
