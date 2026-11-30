# GitHub Profile Architecture, Telemetry & Validation Guide

Documentation for `arudkumaran19/arudkumaran19`: repository structure, self-contained GraphQL analytics architecture, metric definitions, semantic palette, workflow activation, and validation checks.

---

## 1. Profile Repository Structure

```text
.
├── .github/
│   └── workflows/
│       └── snake.yml                   # Daily GitHub Action generating contribution snake SVGs
├── assets/
│   ├── hero-banner.svg                 # Executive hero banner (#090D16 dark surface + accents)
│   ├── about-focus-strip.svg           # 4-pillar architectural summary strip
│   ├── what-i-do-cards.svg             # 5 engineering domain cards
│   ├── analytics-telemetry.svg         # Executive GitHub overview & language byte composition
│   ├── analytics-insights.svg          # Streaks, consistency, monthly trend & weekly rhythm insights
│   ├── analytics-repositories.svg      # Quarterly repo creation growth & public repository activity
│   ├── partnership-models.svg          # 3-column strategic engagement models
│   ├── footer-banner.svg               # Closing architectural statement banner
│   ├── arch-aserona-platform.svg       # Aserona Platform healthcare + LangGraph icon & diagram
│   ├── arch-canopiq.svg                # CANOPIQ hybrid Rust/Java/PyTorch icon & diagram
│   ├── arch-urbanflow-ai.svg           # UrbanFlow AI 2-person mobility ML icon & diagram
│   ├── arch-pos-inventory.svg          # POS & Inventory concurrency/audit icon & diagram
│   ├── arch-ecommerce-platform.svg     # E-Commerce Platform storefront/idempotency icon & diagram
│   ├── arch-lifedrop.svg               # LifeDrop MERN + Socket.IO icon & diagram
│   ├── arch-erail-lanka.svg            # E-Rail Lanka Strategy pricing & OpenPDF icon & diagram
│   └── arch-pedalpower.svg             # PedalPower MVC & custom DSA icon & diagram
├── scripts/
│   └── generate_analytics.py           # Zero-dependency GraphQL -> validated atomic SVG generator
├── tests/
│   └── test_analytics.py               # Unit tests (pagination, filtering, streaks, XML & soft-fail)
├── docs/
│   ├── workflows/
│   │   └── analytics.yml               # Daily GitHub Actions workflow template (requires workflow scope)
│   └── SETUP_AND_VALIDATION.md         # Architecture, metric dictionary & validation reference
└── README.md                           # Executive GitHub profile README
```

---

## 2. Semantic Colour System

- **Base Surface:** `#090D16` / `#111827` (Deep Dark Navy / Charcoal) with `#1E293B` borders
- **AI & Agentic Systems:** Violet (`#8B5CF6`, `#C4B5FD`)
- **Software & Platforms:** Electric Blue (`#3B82F6`, `#93C5FD`)
- **Healthcare & Analytics:** Teal & Cyan (`#14B8A6`, `#2DD4BF`, `#5EEAD4`)
- **Mobility, AgriTech & Security:** Emerald (`#10B981`, `#34D399`)
- **Commerce & Transport Accents:** Amber & Coral (`#F59E0B`, `#FB7185`)

---

## 3. Analytics Architecture & Data Collection (`scripts/generate_analytics.py`)

### Why Self-Contained GraphQL SVGs Replaced Third-Party Cards

Prior external cards (`github-readme-stats`, `streak-stats`, `activity-graph`, `github-profile-trophy`) duplicated KPIs, omitted private repository contributions when served unauthenticated, exposed artificial rank/gamification clutter, and depended on external Vercel/Cloudflare hosts. The upgraded dashboard queries GitHub's GraphQL API directly with zero external runtime dependencies and renders 3 cohesive dark-navy SVGs stored natively in `assets/`, retaining `.github/workflows/snake.yml` inside an optional collapsible `<details>` block.

### Reliability, Security & Filtering Controls

- **GraphQL Pagination:** Fetches `repositories(first: 100, ownerAffiliations: [OWNER, COLLABORATOR])` and iterates `pageInfo.hasNextPage` / `endCursor` via `REPOS_PAGE_QUERY` so accounts exceeding 100 repositories never silently truncate.
- **Rate Limits & Transient Backoff:** Retries `403`, `429`, `500`, `502`, `503`, `504`, and socket/timeout errors up to `3` attempts using `Retry-After` or exponential delay; rejects responses with `X-RateLimit-Remaining: 0`.
- **Credential & Privacy Hygiene:** Never embeds tokens (`gho_`, `ghp_`, `github_pat_`, `Bearer ...`) or private repository names inside generated SVGs (`validate_svg_safe`). Private repositories contribute strictly to aggregate counts and byte composition when an authorized token is present (`auth_scope: PUBLIC + PRIVATE`), and fall back transparently to `PUBLIC ONLY` otherwise.
- **Filtering Criteria:** Language composition and active repository KPIs exclude forks (`isFork`) and archived repositories (`isArchived`). Public portfolio listings additionally filter empty scaffolds and configured portfolio exclusions.
- **Atomic Writes & Soft-Fail Preservation:** Validates XML structure and scans for `<script>` / `<foreignObject>` before writing through a temporary file (`tempfile.mkstemp` + `os.fsync` + `os.replace`). Byte-identical re-runs skip writes cleanly (`atomic_write_text`), avoiding noisy commits. With `--soft-fail`, API failures preserve prior valid SVGs untouched.
- **Timezone Consistency:** Streaks, active-day windows, `updated_utc`, and monthly aggregations normalize strictly to UTC dates from `contributionCalendar`.

---

## 4. Metric Dictionary & Sources

| Panel | Metric | Source / Computation | Scope & Distinction |
| :--- | :--- | :--- | :--- |
| **Overview** | Total Contributions | `contributionsCollection.contributionCalendar.totalContributions` | Splits public commit contributions vs `restrictedContributionsCount` (private) |
| **Overview** | Active Repositories | Paginated `repositories` (`!isFork && !isArchived`) | Separates Public vs Private non-fork totals |
| **Overview** | Stars & Forks Received | Sum of `stargazerCount` and `forkCount` across non-fork active repos | Actual GitHub counts (zero inflation) |
| **Overview** | PRs, Issues & Reviews | `totalPullRequestContributions`, `totalIssueContributions`, `totalPullRequestReviewContributions`, `totalRepositoryContributions` | Actual GraphQL collection counts |
| **Overview** | Language Composition | Sum of `languages.edges[].size` across non-fork, non-archived repos | Measures repository codebase byte share, **not** developer proficiency |
| **Insights** | Streaks & Consistency | Chronological `contributionCalendar.weeks` (`createdAt[:10]..now_utc`) | Consistency computes active days divided by days since `createdAt` (`%`); UTC today=0 allowed until midnight rollover |
| **Insights** | Monthly & Mon-Sun Cadence | Actual calendar sums grouped by `YYYY-MM` and `weekday` | Raw calendar sums across active months and days of week |
| **Insights** | Derived Insights Bar | Peak weekday %, Mo/Mo velocity delta, private %, weekend % | Explicitly labeled `DERIVED INSIGHTS:` to distinguish calculations from raw counts |
| **Portfolio** | Repository Growth (`2026`) | Non-fork active repo `createdAt` grouped by `Q1..Q4` | Creation timeline only; private names withheld |
| **Portfolio** | Active Public Repositories | Public non-excluded repos sorted by `defaultBranchRef.target.history.totalCount` and `pushedAt` | Explicitly separates commit depth from `pushedAt` (migrations vs ongoing commits) |

---

## 5. GitHub Actions Automation & Secret Setup

The scheduled workflow template is stored at [`docs/workflows/analytics.yml`](workflows/analytics.yml). Creating `.github/workflows/analytics.yml` over GitHub requires the OAuth `workflow` scope (the local CLI token currently holds `gist`, `read:org`, `repo`). To activate automated daily `00:15 UTC` refreshes:

1. Grant workflow scope locally with `gh auth refresh -h github.com -s workflow`, copy `docs/workflows/analytics.yml` to `.github/workflows/analytics.yml`, and push to `main` (or add `.github/workflows/analytics.yml` directly via GitHub's web UI).
2. *(Optional for private-inclusive automated updates)* Create a fine-grained read-only Personal Access Token with read access to your repositories/user metrics and add it as repository secret **`PROFILE_STATS_TOKEN`** under **Settings -> Secrets and variables -> Actions**.
3. Without `PROFILE_STATS_TOKEN`, `analytics.yml` preserves existing private-inclusive SVGs cleanly rather than overwriting them with public-only counts; run `python scripts/generate_analytics.py` locally anytime to sync immediately.

---

## 6. Migrated Public Repositories under `arudkumaran19`

| Target Repository | Visibility | Provenance & Sanitization Applied |
| :--- | :--- | :--- |
| `https://github.com/arudkumaran19/lifedrop` | Public | Clean solo-owned repository (`arudkumaran19/lifedrop`) with flattened history and sanitized docs. |
| `https://github.com/arudkumaran19/erail-lanka` | Public | Migrated from scrubbed local module: `target/` and `.idea/` removed, hardcoded SQL Server password replaced with `${DB_PASSWORD}`, `.env.example` added. |
| `https://github.com/arudkumaran19/pedalpower` | Public | Migrated from scrubbed local module: `target/`, `.idea/`, stray files, and uploaded JPGs removed; sample `data/*.txt` anonymized; `README.md` added. |

---

## 7. Validation Checklist

- [x] `python -m unittest discover -s tests -v` (`7` unit tests covering pagination, exclusions, streaks, XML/secret guards, atomic preservation, and rate-limit retries)
- [x] Live GraphQL SVG generation (`analytics-telemetry.svg`, `analytics-insights.svg`, `analytics-repositories.svg`) validated as well-formed XML without `<script>` or `<foreignObject>`
- [x] Redundant third-party stats cards removed from `README.md` while keeping Hero, Executive Summary, Featured Projects, Technology Matrix, and Hire Me / Partnership sections intact
- [x] Recent repositories (`CANOPIQ` Phase 6 backend & PostgreSQL 18 RLS, `ecommerce-platform`, `Sheha-75/UrbanFlow_AI`) audited from source and deleted entries removed
- [x] Public profile (`https://github.com/arudkumaran19`) live at HTTP `200` and `.github/workflows/snake.yml` scheduled runs green
