# GitHub Profile Maintenance, Migration & Validation Guide

Documentation for `arudkumaran19/arudkumaran19` — covering repository structure, migrated repositories, external analytics fallbacks, and validation checks.

---

## 1. Profile Repository Structure

```text
.
├── .github/
│   └── workflows/
│       └── snake.yml                   # Daily GitHub Action generating contribution snake SVGs
├── assets/
│   ├── hero-banner.svg                 # Dark-navy architectural hero banner
│   ├── section-divider.svg             # Minimalist cyan/navy section divider
│   ├── footer-banner.svg               # Closing statement card
│   ├── arch-medistock-aserona.svg      # MediStock / Aserona architecture diagram
│   ├── arch-pos-inventory.svg          # POS & Inventory concurrency/audit flow diagram
│   ├── arch-techloom.svg               # TechLoom dual-architecture comparison diagram
│   ├── icon-lifedrop.svg               # LifeDrop emblem
│   ├── icon-erail-lanka.svg            # E-Rail Lanka emblem
│   └── icon-pedalpower.svg             # PedalPower emblem
├── docs/
│   └── SETUP_AND_VALIDATION.md         # Maintenance & fallback reference
└── README.md                           # Project-centric GitHub profile README
```

---

## 2. Migrated Public Repositories under `arudkumaran19`

| Target Repository | Visibility | Provenance & Sanitization Applied |
| :--- | :--- | :--- |
| `https://github.com/arudkumaran19/lifedrop` | Public | Clean history-flattened migration from `IT24103530/Lifedrop`, preserving team attribution (Members A–D) and removing team push guide. |
| `https://github.com/arudkumaran19/erail-lanka` | Public | Migrated from scrubbed local `ERailLanka_Payment_Module`: `target/` and `.idea/` removed, hardcoded SQL Server password replaced with `${DB_PASSWORD}`, `.env.example` added. |
| `https://github.com/arudkumaran19/pedalpower` | Public | Migrated from scrubbed local `bikerentalsystem` (`IT24103011/BikeRentalAndRideSharing`): `target/`, `.idea/`, stray files, and uploaded JPGs removed; sample `data/*.txt` anonymized; `README.md` added. |

---

## 3. Analytics Endpoints & Fallback Options

| Widget | Primary Endpoint | Fallback / Self-Host Option |
| :--- | :--- | :--- |
| **Typing SVG** | `https://readme-typing-svg.herokuapp.com` | Self-host [`DenverCoder1/readme-typing-svg`](https://github.com/DenverCoder1/readme-typing-svg) |
| **GitHub Stats & Top Langs** | `https://github-readme-stats.vercel.app` | `https://github-readme-stats-fast.vercel.app` or fork [`anuraghazra/github-readme-stats`](https://github.com/anuraghazra/github-readme-stats) |
| **Streak Stats** | `https://streak-stats.demolab.com` | Self-host [`DenverCoder1/github-readme-streak-stats`](https://github.com/DenverCoder1/github-readme-streak-stats) |
| **Activity Graph** | `https://github-readme-activity-graph.ashutosh-dwivedi0710.workers.dev/graph` | Deploy Cloudflare Worker from [`Ashutosh00710/github-readme-activity-graph`](https://github.com/Ashutosh00710/github-readme-activity-graph) |
| **Profile Trophies** | `https://github-profile-trophy-eight.vercel.app` | Community mirrors in [`ryo-ma/github-profile-trophy`](https://github.com/ryo-ma/github-profile-trophy) |
| **Contribution Snake** | `.github/workflows/snake.yml` (`output` branch) | Trigger manually via **Actions → Generate Contribution Snake** |

---

## 4. Verification Checklist

- [x] `arudkumaranv@gmail.com` and `https://www.linkedin.com/in/arudkumaran-vengadeswaran` configured
- [x] Medistock and Aserona merged into a single showcase entry
- [x] Zero Duinophile or Zentaro references across README, assets, and migrated repos
- [x] All public repo URLs (`medistock`, `inventory-management-system`, `pos-ecommerce-systems`, `lifedrop`, `erail-lanka`, `pedalpower`, `biochem-metabolic-atlas`, `IT3012-Pacman-Search-Algorithms`) verified
- [x] All custom SVGs validated as clean XML with zero `<script>` or `<foreignObject>` tags
- [x] Contribution snake `output` branch live
