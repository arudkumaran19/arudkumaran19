# GitHub Profile Maintenance, Migration & Validation Guide

Documentation for `arudkumaran19/arudkumaran19` — covering repository structure, semantic colour system, migrated repositories, analytics fallbacks, and validation checks.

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
│   ├── footer-banner.svg               # Multi-stop closing statement banner
│   ├── arch-aserona-platform.svg       # Aserona Platform healthcare + LangGraph diagram
│   ├── arch-pos-inventory.svg          # POS & Inventory concurrency/audit flow diagram
│   ├── arch-ecommerce-platform.svg     # E-Commerce Platform storefront/admin/idempotency flow
│   ├── card-lifedrop.svg               # LifeDrop coral/teal header card
│   ├── card-erail-lanka.svg            # E-Rail Lanka amber/cyan header card
│   └── card-pedalpower.svg             # PedalPower emerald/blue header card
├── docs/
│   └── SETUP_AND_VALIDATION.md         # Maintenance & fallback reference
└── README.md                           # Refined multi-accent interactive profile README
```

---

## 2. Semantic Colour System

- **Base Surface:** `#090D16` / `#111827` (Charcoal / Near-Black) with `#1E293B` borders
- **AI & Agentic Systems:** Violet (`#8B5CF6`, `#A78BFA`)
- **Core Software Engineering:** Electric Blue (`#3B82F6`, `#2563EB`)
- **Healthcare & Analytics:** Teal & Cyan (`#14B8A6`, `#2DD4BF`, `#38BDF8`)
- **Achievements, Mobility & Security:** Emerald (`#10B981`, `#34D399`)
- **Commerce, Research & Innovation:** Amber & Coral (`#F59E0B`, `#FB7185`, `#E11D48`)

---

## 3. Migrated Public Repositories under `arudkumaran19`

| Target Repository | Visibility | Provenance & Sanitization Applied |
| :--- | :--- | :--- |
| `https://github.com/arudkumaran19/lifedrop` | Public | Clean history-flattened migration from `IT24103530/Lifedrop`, preserving team attribution (Members A–D) and removing team push guide. |
| `https://github.com/arudkumaran19/erail-lanka` | Public | Migrated from scrubbed local `ERailLanka_Payment_Module`: `target/` and `.idea/` removed, hardcoded SQL Server password replaced with `${DB_PASSWORD}`, `.env.example` added. |
| `https://github.com/arudkumaran19/pedalpower` | Public | Migrated from scrubbed local `bikerentalsystem` (`IT24103011/BikeRentalAndRideSharing`): `target/`, `.idea/`, stray files, and uploaded JPGs removed; sample `data/*.txt` anonymized; `README.md` added. |

---

## 4. Analytics Endpoints & Fallback Options

| Widget | Primary Endpoint | Fallback / Self-Host Option |
| :--- | :--- | :--- |
| **Typing SVG** | `https://readme-typing-svg.herokuapp.com` | Self-host [`DenverCoder1/readme-typing-svg`](https://github.com/DenverCoder1/readme-typing-svg) |
| **GitHub Stats & Top Langs** | `https://github-readme-stats.vercel.app` | `https://github-readme-stats-fast.vercel.app` or fork [`anuraghazra/github-readme-stats`](https://github.com/anuraghazra/github-readme-stats) |
| **Streak Stats** | `https://streak-stats.demolab.com` | Self-host [`DenverCoder1/github-readme-streak-stats`](https://github.com/DenverCoder1/github-readme-streak-stats) |
| **Activity Graph** | `https://github-readme-activity-graph.ashutosh-dwivedi0710.workers.dev/graph` | Deploy Cloudflare Worker from [`Ashutosh00710/github-readme-activity-graph`](https://github.com/Ashutosh00710/github-readme-activity-graph) |
| **Profile Trophies** | `https://github-profile-trophy-eight.vercel.app` | Community mirrors in [`ryo-ma/github-profile-trophy`](https://github.com/ryo-ma/github-profile-trophy) |
| **Contribution Snake** | `.github/workflows/snake.yml` (`output` branch) | Trigger manually via **Actions → Generate Contribution Snake** |

---

## 5. Verification Checklist

- [x] Newly pushed `arudkumaran19/ecommerce-platform` audited from source and featured with custom architecture diagram
- [x] `arudkumaranv@gmail.com` and `https://www.linkedin.com/in/arudkumaran-vengadeswaran` configured
- [x] Aserona Platform showcased cleanly under its own name as a private architectural case study
- [x] Privacy and scope exclusions verified across README, assets, and migrated repos
- [x] All public repo URLs (`inventory-management-system`, `ecommerce-platform`, `lifedrop`, `erail-lanka`, `pedalpower`, `pos-ecommerce-systems`, `biochem-metabolic-atlas`, `IT3012-Pacman-Search-Algorithms`) verified
- [x] Multi-accent analytics cards, trophies, and contribution snake verified
