<div align="center">

<!-- HERO / INTRODUCTION -->
<img src="./assets/hero-banner.svg" width="100%" alt="Arudkumaran Vengadeswaran | AI Engineer, Software Developer, Intelligent Systems &amp; Technology Innovation" />

<br /><br />

<a href="https://github.com/arudkumaran19">
  <img src="https://readme-typing-svg.herokuapp.com?font=JetBrains+Mono&weight=600&size=20&duration=3100&pause=1000&color=A78BFA&center=true&vCenter=true&width=640&height=40&lines=AI+Engineer+%26+Multi-Agent+Systems+Builder;Full-Stack+%26+Systems+Developer+(Rust+%C2%B7+Java+%C2%B7+Python);Designing+Concurrency-Safe+%26+Intelligent+Products;BSc+IT+(AI)+%2B+Food+Production+%26+Tech+Management" alt="Animated typing introduction of Arudkumaran Vengadeswaran" />
</a>

<p>
  <sub><strong>AI Engineer</strong> · <strong>Software Developer</strong> · <strong>Intelligent Systems &amp; Technology Innovation</strong></sub><br />
  <sub>SLIIT Malabe (BSc Hons IT: Artificial Intelligence) &nbsp;·&nbsp; Wayamba University (BSc Food Production &amp; Technology Management)</sub>
</p>

<!-- INTERACTIVE SECTION NAVIGATION & PRIMARY CTAs -->
<p>
  <a href="mailto:arudkumaranv@gmail.com?subject=Technical%20Partnership%20%2F%20Collaboration%20Inquiry">
    <img src="https://img.shields.io/badge/Partner_With_Me-8B5CF6?style=for-the-badge&logo=gmail&logoColor=white" alt="Partner With Me via Email" height="30" />
  </a>
  <a href="#featured-projects">
    <img src="https://img.shields.io/badge/Featured_Systems-2563EB?style=for-the-badge&logo=rocket&logoColor=white" alt="Jump to Featured Systems" height="30" />
  </a>
  <a href="https://www.linkedin.com/in/arudkumaran-vengadeswaran">
    <img src="https://img.shields.io/badge/LinkedIn-0D9488?style=for-the-badge&logo=linkedin&logoColor=white" alt="Connect on LinkedIn" height="30" />
  </a>
  <a href="https://github.com/arudkumaran19?tab=repositories">
    <img src="https://img.shields.io/badge/Repositories-111827?style=for-the-badge&logo=github&logoColor=white" alt="Browse GitHub Repositories" height="30" />
  </a>
</p>

<p>
  <sub>
    <a href="#about-me">Why Partner With Me</a> &nbsp;·&nbsp;
    <a href="#what-i-do">Capabilities</a> &nbsp;·&nbsp;
    <a href="#featured-projects">Featured Systems</a> &nbsp;·&nbsp;
    <a href="#additional-projects">More Builds</a> &nbsp;·&nbsp;
    <a href="#technical-expertise">Stack</a> &nbsp;·&nbsp;
    <a href="#github-analytics">Live Telemetry</a> &nbsp;·&nbsp;
    <a href="#currently-exploring">Focus</a> &nbsp;·&nbsp;
    <a href="#partner-with-me">Start a Build</a>
  </sub>
</p>

</div>

---

## About Me

> **"Most AI demos break the moment real users, messy data, or concurrent traffic hit them. I engineer complete systems that hold up under all three."**

I partner with founders, product teams, and technical collaborators to turn ambitious AI and domain workflows into **fault-tolerant, audit-grade production software** across multi-agent orchestration, computer vision, distributed backends, and responsive web/mobile clients.

Combining a **BSc (Hons) in IT specializing in Artificial Intelligence** (SLIIT Malabe) with a **BSc in Food Production &amp; Technology Management** (Wayamba University) gives me an uncommon systems edge: I design software around real operational, biological, and regulatory constraints rather than toy assumptions.

<div align="center">
  <img src="./assets/about-focus-strip.svg" width="100%" alt="Core Focus Areas: AI and Agentic Systems, Backend and Full-Stack, Cross-Disciplinary Rigor, Product Execution" />
</div>

<br />

- **Full-Lifecycle Ownership (0 to Production):** I take end-to-end accountability across PostgreSQL schema invariants, Rust/Java/FastAPI service boundaries, React/Flutter UX, automated tests, and CI/CD pipelines.
- **Built for High-Stakes Reliability:** Proven patterns across live projects include pessimistic `SELECT ... FOR UPDATE` inventory locks, SHA-256 tamper-evident audit chains, fail-closed `503` AI safety contracts, and PostgreSQL `FORCE ROW LEVEL SECURITY`.
- **Solo Depth + High-Velocity Team Execution:** Equally comfortable solo-architecting `8`-subsystem platforms (`102+` commit POS systems, hybrid Rust/Java/PyTorch pipelines) or shipping `48.6M`-record datathon ML products inside focused 2-person teams.

---

## What I Do

<div align="center">
  <img src="./assets/what-i-do-cards.svg" width="100%" alt="Five Engineering Pillars: AI Engineering, Software Development, Intelligent Systems, Research and Innovation, Technology and Product Development" />
</div>

---

## Featured Projects

> Every featured project below follows a unified architectural blueprint grounded directly in implemented source code. Expand any **Architecture &amp; Engineering Deep-Dive** drawer for database design, concurrency controls, and API internals.

<br />

### 1. Aserona Platform: AI-Powered Healthcare Supply Coordination

<p>
  <img src="https://img.shields.io/badge/Visibility-Private_Repository-1E293B?style=flat-square&logo=github&logoColor=2DD4BF" alt="Private Repository" />
  <img src="https://img.shields.io/badge/Domain-Healthcare_%2B_Agentic_AI-8B5CF6?style=flat-square" alt="Domain: Healthcare and Agentic AI" />
  <img src="https://img.shields.io/badge/Architecture-Multi--Tier_Distributed-0D9488?style=flat-square" alt="Architecture: Multi-Tier Distributed" />
  <img src="https://img.shields.io/badge/Scope-Solo_Engineered-111827?style=flat-square" alt="Scope: Solo Engineered" />
</p>

<img src="./assets/arch-aserona-platform.svg" width="100%" alt="Aserona Platform Multi-Tier Healthcare and Agentic AI Architecture Diagram" />

**Problem &amp; Solution:** Regional hospital networks face unpredicted medicine stockouts, supply-demand imbalances between urban hospitals and rural clinics, cold-chain thermal excursion risks, and manual regulatory audit overhead. **Aserona Platform** is a solo-engineered, distributed supply coordination platform uniting an authoritative **ASP.NET Core 8 + PostgreSQL 17** core with a **Python 3.12 / FastAPI / LangGraph** specialist agent orchestrator, **React 19** portal, and **Flutter** field logistics app.

- **Stack:** `C# (.NET 8)` · `Python 3.12 (FastAPI, LangGraph)` · `RAG` · `PostgreSQL 17` · `React 19` · `TypeScript` · `Flutter` · `SignalR` · `Docker`

<details>
<summary><strong>Expand Architecture &amp; Engineering Deep-Dive:</strong> Multi-Agent Swarm, RAG, Pareto Optimization &amp; Governance</summary>
<br />
<ul>
  <li><strong>Specialist Agent Swarm &amp; Arbitration:</strong> LangGraph <code>CoordinatorAgent</code> orchestrates domain sub-agents (demand foresight, FEFO inventory, cold-chain Arrhenius kinetics, GS1 recall containment, formulary bio-equivalence, and supplier risk) with multi-objective Pareto trade-off evaluation and circuit-breaker resilience.</li>
  <li><strong>Grounded Knowledge &amp; Safety Guardrails:</strong> Formulary &amp; Good Distribution Practice (GDP) RAG engine paired with strict Pydantic structured outputs, cryptographic prompt content hashes, and non-clinical input/output/loop safety guards preventing autonomous clinical actions.</li>
  <li><strong>Deterministic Governance &amp; Interoperability:</strong> Authoritative .NET 8 gateway enforces PostgreSQL engine check invariants, human-in-the-loop sign-off, 21 CFR Part 11 dual-signature workflows with SHA-256 HMAC audit seals, GS1 EPCIS 2.0 / FHIR integration, SignalR real-time dispatch, and OpenRouteService routing with spherical Haversine fallback.</li>
</ul>
</details>

---

### 2. CANOPIQ: Global Agricultural Intelligence Platform

<p>
  <img src="https://img.shields.io/badge/Visibility-Private_Repository-1E293B?style=flat-square&logo=github&logoColor=34D399" alt="Private Repository" />
  <img src="https://img.shields.io/badge/Domain-AgriTech_%2B_Computer_Vision-10B981?style=flat-square" alt="Domain: AgriTech and Computer Vision" />
  <img src="https://img.shields.io/badge/Status-Phase_6_Backend_Complete-059669?style=flat-square" alt="Status: Phase 6 Backend Complete" />
  <img src="https://img.shields.io/badge/Scope-Solo_Engineered-111827?style=flat-square" alt="Scope: Solo Engineered" />
</p>

<img src="./assets/arch-canopiq.svg" width="100%" alt="CANOPIQ Hybrid Rust, Java, Python AI and Supabase Architecture Diagram" />

**Problem &amp; Solution:** Crop disease diagnostics and farmer-advisory workflows require strict binary image validation, leakage-free ML datasets, traceable expert escalation, and fail-closed predictions. **CANOPIQ** completes its **Phase 6** end-to-end backend diagnosis workflow, combining a **Java 21 / Spring Boot 3.5** modular core (`Flyway V1-V12` + **PostgreSQL 18 RLS**), a **Rust (`Axum` + `Tokio`)** media inspector, and a **Python / FastAPI / PyTorch / OpenCV** calibrated AI runtime with **React 19** and **Flutter** client shells (hosted cloud Supabase &amp; Phase 7 UIs next).

- **Stack:** `Java 21 (Spring Boot 3.5)` · `Rust (Axum, Tokio)` · `Python (FastAPI, PyTorch, OpenCV)` · `PostgreSQL 18 (RLS)` · `Flyway (V1-V12)` · `Pandas / NumPy` · `Scikit-learn` · `React 19` · `Flutter` · `Docker`

<details>
<summary><strong>Expand Architecture &amp; Engineering Deep-Dive:</strong> Phase 6 State Machine, PostgreSQL RLS, Rust Media &amp; Calibrated PyTorch</summary>
<br />
<ul>
  <li><strong>Phase 6 Diagnosis &amp; Expert Core:</strong> Java 21 backend (<code>mvn test</code>: 14 passed) enforces explicit <code>DiagnosisStateMachine</code> transitions, idempotent case submission, DB-backed AI orchestration, immutable versioned <code>ai_assessments</code> and <code>expert_diagnoses</code>, expert review queues, dosage-guarded recommendations, outbox notifications, and Flyway <code>V1-V12</code> <code>FORCE ROW LEVEL SECURITY</code> verified under non-owner PostgreSQL 18.4 roles.</li>
  <li><strong>Rust Media Inspector:</strong> Selective <code>Axum + Tokio</code> service (<code>canopiq-media-inspector</code> HTTP API &amp; <code>canopiq-media-batch</code> CLI; <code>cargo test</code>: 3 passed, clippy/fmt clean) verifying magic bytes, image dimensions, pixel bounds, and SHA-256 checksums.</li>
  <li><strong>Calibrated PyTorch Runtime &amp; Leakage-Free R&amp;D:</strong> FastAPI runtime (<code>pytest</code>: 22 passed) serves SHA-256 verified Phase 4 checkpoints with temperature scaling, crop-scope enforcement, and default fail-closed <code>503 model_unavailable</code> experimental gating over leakage-audited splits from 196,206 raw images.</li>
</ul>
</details>

---

### 3. UrbanFlow AI: Urban Mobility Analytics &amp; Predictive Operations

<p>
  <a href="https://github.com/Sheha-75/UrbanFlow_AI">
    <img src="https://img.shields.io/badge/Repository-Sheha--75%2FUrbanFlow__AI-0891B2?style=flat-square&logo=github&logoColor=white" alt="Repository: Sheha-75/UrbanFlow_AI" />
  </a>
  <img src="https://img.shields.io/badge/Domain-Urban_Mobility_%26_ML_Analytics-8B5CF6?style=flat-square" alt="Domain: Urban Mobility and ML Analytics" />
  <img src="https://img.shields.io/badge/Event-SLIIT_Codefest_Datathon_2026-F59E0B?style=flat-square" alt="SLIIT Codefest Datathon 2026" />
  <img src="https://img.shields.io/badge/Team-2--Person_Collaboration_(Team_Noesis)-1E293B?style=flat-square" alt="2-Person Team Collaboration: Team Noesis" />
</p>

<img src="./assets/arch-urbanflow-ai.svg" width="100%" alt="UrbanFlow AI Mobility Analytics and Predictive Operations Platform Architecture Diagram" />

**Problem &amp; Solution:** City transport operators need reliable fare estimation, trip duration forecasting, and zone-level demand insights across millions of noisy trip records. Co-engineered in a **2-person team (`Team Noesis`)** for the **SLIIT Codefest Datathon 2026**, **UrbanFlow AI** pairs a chunked `48.6M`-trip data quality and `HistGradientBoostingRegressor` ML pipeline across `265` taxi zones with a **FastAPI** operational API and an interactive **React + TypeScript + Leaflet** dashboard.

- **Stack:** `Python` · `Scikit-learn 1.5` · `Pandas` · `NumPy` · `PyArrow` · `FastAPI` · `React` · `TypeScript` · `Leaflet` · `Recharts` · `Pytest`

<details>
<summary><strong>Expand ML Pipeline &amp; Full-Stack Deep-Dive:</strong> 48.6M-Record Audit, Gradient Boosting &amp; Operations UI</summary>
<br />
<ul>
  <li><strong>Chunked Data Quality &amp; Zone Joins:</strong> Processed <code>~4.9 GB</code> across 12 monthly files (<code>48.6M</code> records) joined with <code>265</code> zones (<code>src/data_quality.py</code>, <code>src/taxi_zone.py</code>), auditing negative/zero durations, Provider 7 anomalies, and <code>&gt;100 mph</code> outliers without destroying valid financial/zone rows.</li>
  <li><strong>Leakage-Safe Predictive Models:</strong> Trained three <code>HistGradientBoostingRegressor</code> models excluding post-trip targets: Base Fare (Test <code>MAE 3.9314</code>, <code>R&sup2; 0.7944</code>), <code>log1p</code>-transformed ETA (Test <code>MAE 4.1480 min</code>), and chronological lagged <code>24-72h</code> Zone Demand (Test <code>MAE 22.5144 trips/hr</code>, <code>R&sup2; 0.9394</code>).</li>
  <li><strong>API &amp; Interactive Console:</strong> Exposed 7 FastAPI routers (<code>dashboard</code>, <code>zones</code>, <code>flows</code>, <code>demand</code>, <code>prediction</code>, <code>allocation</code>, <code>models</code>) with <code>pytest</code>/<code>httpx</code> tests, driving a 7-page React + Leaflet + Recharts operations console.</li>
</ul>
</details>

---

### 4. Unified Multi-Outlet POS &amp; Inventory Platform

<p>
  <a href="https://artisan-cafe-pos.vercel.app">
    <img src="https://img.shields.io/badge/Live_Demo-artisan--cafe--pos.vercel.app-2563EB?style=flat-square&logo=vercel&logoColor=white" alt="Live Demo: Artisan Café POS" />
  </a>
  <a href="https://github.com/arudkumaran19/inventory-management-system">
    <img src="https://img.shields.io/badge/Repository-inventory--management--system-111827?style=flat-square&logo=github&logoColor=60A5FA" alt="Repository: inventory-management-system" />
  </a>
  <img src="https://img.shields.io/badge/Domain-Enterprise_POS_%26_Concurrency-0891B2?style=flat-square" alt="Domain: Enterprise POS and Concurrency" />
  <img src="https://img.shields.io/badge/Scope-Solo_Engineered_(102_Commits)-1E293B?style=flat-square" alt="Solo Engineered: 102 Commits" />
</p>

<img src="./assets/arch-pos-inventory.svg" width="100%" alt="Unified Multi-Outlet POS Concurrency and SHA-256 Audit Architecture Diagram" />

**Problem &amp; Solution:** High-volume retail and hospitality registers suffer from race-condition overselling on last units, orphaned holds from abandoned checkouts, and cash-drawer discrepancies across outlets. Solo-engineered (`102` commits) a full-stack POS and inventory system with pessimistic row locking, automated hold expiration, strict organization-vs-outlet RBAC, and 58mm/80mm thermal printing.

- **Stack:** `Python 3.12` · `FastAPI` · `PostgreSQL 16` · `SQLAlchemy 2.0` · `Alembic (16 migrations)` · `React 19` · `TypeScript` · `Tailwind CSS v4` · `Docker` · `GitHub Actions`

<details>
<summary><strong>Expand Technical &amp; Database Deep-Dive:</strong> Row Locking, Cryptographic Audit Chain &amp; Security</summary>
<br />
<ul>
  <li><strong>Zero Overselling &amp; Hold Recovery:</strong> <code>CheckoutService</code> acquires <code>SELECT ... FOR UPDATE</code> locks on carts and stock rows, paired with an asyncio sweeper releasing expired 5-minute holds every 5 seconds via <code>FOR UPDATE SKIP LOCKED</code>.</li>
  <li><strong>SHA-256 Forward-Chained Ledger:</strong> Sensitive operations append to an immutable <code>audit_logs</code> chain serialized by PostgreSQL advisory locks (<code>pg_advisory_xact_lock</code>) with automatic scrubbing of PINs, passwords, and session keys.</li>
  <li><strong>Multi-Outlet Isolation &amp; Hardware UX:</strong> Separates HQ admin scope from branch tills (<code>X-Selected-Outlet-Id</code>), hashes staff PINs with bcrypt, supports USB/Bluetooth/camera barcode scanning, and enforces formula-injection-safe CSV exports.</li>
</ul>
</details>

---

### 5. E-Commerce Platform: Hardened Storefront &amp; Admin Console

<p>
  <a href="https://github.com/arudkumaran19/ecommerce-platform">
    <img src="https://img.shields.io/badge/Repository-ecommerce--platform-D97706?style=flat-square&logo=github&logoColor=white" alt="Repository: arudkumaran19/ecommerce-platform" />
  </a>
  <img src="https://img.shields.io/badge/Domain-Full--Stack_Commerce_%26_Security-E11D48?style=flat-square" alt="Domain: Full-Stack Commerce and Security" />
  <img src="https://img.shields.io/badge/Testing-Pytest_Unit_%2B_Integration-10B981?style=flat-square" alt="Pytest Unit and Integration Suites" />
  <img src="https://img.shields.io/badge/Scope-Solo_Engineered-1E293B?style=flat-square" alt="Scope: Solo Engineered" />
</p>

<img src="./assets/arch-ecommerce-platform.svg" width="100%" alt="E-Commerce Platform Layered Architecture and Idempotency Flow Diagram" />

**Problem &amp; Solution:** Public internet storefronts face duplicate payment retries, CSRF attacks, concurrent stock exhaustion, and complex post-purchase refunds. Solo-engineered a standalone, layered **FastAPI + PostgreSQL + React 19** platform featuring UUIDv4 primary keys, 300-second inventory reservations, idempotent payment processing, and a role-protected administrative console.

- **Stack:** `Python` · `FastAPI 0.141` · `SQLAlchemy 2.0` · `Alembic` · `PostgreSQL` · `Argon2id` · `Pillow (WebP)` · `Resend` · `React 19` · `React Router v7` · `TypeScript` · `Pytest`

<details>
<summary><strong>Expand API, Security &amp; Database Deep-Dive:</strong> Argon2id, Idempotency-Key &amp; Sweeper Lifecycle</summary>
<br />
<ul>
  <li><strong>Auth &amp; Account Lifecycle:</strong> Argon2id password hashing, SHA-256 hashed <code>HttpOnly</code> session tokens, synchronizer <code>X-CSRF-Token</code> validation, Resend single-use password reset tokens (15-minute expiry), Pillow WebP avatar processing, and GDPR-friendly account deletion with audit-preserving anonymization.</li>
  <li><strong>Idempotency &amp; Reservations:</strong> Payment endpoints enforce <code>Idempotency-Key</code> deduplication across simulated outcomes (<code>MOCK_SUCCESS</code>, <code>MOCK_FAILURE</code>, <code>MOCK_TIMEOUT</code>), paired with <code>SELECT ... FOR UPDATE</code> locks, an async reservation sweeper, and lazy expiry checks.</li>
  <li><strong>Admin Governance &amp; Tests:</strong> Protects against self-demotion/last-admin deactivation, restores stock cleanly on refunds/cancellations, logs <code>before_data</code>/<code>after_data</code> JSONB audit snapshots, and ships with unit + multi-threaded concurrency integration <code>pytest</code> suites.</li>
</ul>
</details>

---

### 6. LifeDrop: Voluntary Blood Donor &amp; Urgent Request Platform

<p>
  <a href="https://github.com/arudkumaran19/lifedrop">
    <img src="https://img.shields.io/badge/Repository-arudkumaran19%2Flifedrop-E11D48?style=flat-square&logo=github&logoColor=white" alt="Repository: arudkumaran19/lifedrop" />
  </a>
  <img src="https://img.shields.io/badge/Domain-Civic_Healthcare_%26_Real--Time-0D9488?style=flat-square" alt="Domain: Civic Healthcare and Real-Time" />
  <img src="https://img.shields.io/badge/Scope-Solo_Engineered-1E293B?style=flat-square" alt="Scope: Solo Engineered" />
</p>

<img src="./assets/arch-lifedrop.svg" width="100%" alt="LifeDrop MERN and Socket.IO Real-Time Blood Donor Architecture Diagram" />

**Problem &amp; Solution:** Regional and seasonal blood shortages across Sri Lankan districts (such as Jaffna and Kilinochchi) often force families to rely on fragmented social media posts. I solo-engineered **LifeDrop** end-to-end on **MERN + Socket.IO** as a unified donor-matching and urgent blood request platform spanning all 25 Sri Lankan districts, complete with JWT authentication, real-time notifications, and automated donor eligibility checks.

- **Stack:** `MongoDB` · `Express.js` · `React 18` · `Node.js` · `Socket.IO` · `JWT` · `Vite`

<details>
<summary><strong>Expand Architecture &amp; Full-Stack Deep-Dive:</strong> Real-Time Alerts, Eligibility &amp; District Matching</summary>
<br />
<ul>
  <li><strong>End-to-End Platform Modules:</strong> Engineered donor registration with Sri Lankan phone validation, blood-group &times; district donor discovery, urgency-ranked hospital request feeds (<code>Critical &gt; Urgent &gt; Normal</code>), and profile/auth flows.</li>
  <li><strong>Real-Time Alerting &amp; Eligibility:</strong> Socket.IO broadcasts live urgent blood requests and notifications to connected clients, paired with an indicative 4-month donor eligibility engine and inline form validation.</li>
</ul>
</details>

---

### 7. E-Rail Lanka: Railway Payment, Strategy Pricing &amp; PDF Receipt Engine

<p>
  <a href="https://github.com/arudkumaran19/erail-lanka">
    <img src="https://img.shields.io/badge/Repository-arudkumaran19%2Ferail--lanka-D97706?style=flat-square&logo=github&logoColor=white" alt="Repository: arudkumaran19/erail-lanka" />
  </a>
  <img src="https://img.shields.io/badge/Domain-Transport_%26_Design_Patterns-0284C7?style=flat-square" alt="Domain: Transport and Design Patterns" />
  <img src="https://img.shields.io/badge/Stack-Java_21_%2B_Spring_Boot_3.2.5-1E293B?style=flat-square" alt="Java 21 and Spring Boot 3.2.5" />
  <img src="https://img.shields.io/badge/Scope-Solo_Engineered-111827?style=flat-square" alt="Scope: Solo Engineered" />
</p>

<img src="./assets/arch-erail-lanka.svg" width="100%" alt="E-Rail Lanka Spring Boot Strategy Pricing and OpenPDF Architecture Diagram" />

**Problem &amp; Solution:** Railway ticketing requires extensible fare calculation across classes and seasonal rules, auditable payment lifecycles, and customer PDF receipts. Solo-engineered on **Spring Boot 3.2.5 (Java 21)** and **Microsoft SQL Server**, implementing the **Strategy Design Pattern** (`PricingStrategy` with Standard, Discount, Holiday, and Premium strategies orchestrated by `PricingContext`), **OpenPDF** receipt generation (`ReceiptPdfService`), sales/refund reporting DTOs, and role-based user management.

- **Stack:** `Java 21` · `Spring Boot 3.2.5` · `Spring Data JPA` · `Microsoft SQL Server` · `OpenPDF` · `HTML5 / CSS3 / JS`

<details>
<summary><strong>Expand Module Architecture &amp; Pricing Design:</strong> Strategy Pattern, PDF Receipts &amp; Analytics</summary>
<br />
<ul>
  <li><strong>Strategy Pattern Pricing:</strong> Decouples fare rules behind <code>PricingStrategy</code> and <code>TicketPricingService</code> so seasonal, concession, and class multipliers stay extensible without modifying payment controllers.</li>
  <li><strong>Analytics &amp; Receipts:</strong> <code>ReportController</code> exposes structured sales and refund summaries (<code>SalesReportDTO</code>, <code>RefundReportDTO</code>), while <code>ReceiptPdfService</code> renders downloadable ticket confirmations.</li>
</ul>
</details>

---

### 8. PedalPower: Bike Rental &amp; Ride-Sharing Platform

<p>
  <a href="https://github.com/arudkumaran19/pedalpower">
    <img src="https://img.shields.io/badge/Repository-arudkumaran19%2Fpedalpower-059669?style=flat-square&logo=github&logoColor=white" alt="Repository: arudkumaran19/pedalpower" />
  </a>
  <img src="https://img.shields.io/badge/Domain-Mobility_%26_Custom_DSA-2563EB?style=flat-square" alt="Domain: Mobility and Custom DSA" />
  <img src="https://img.shields.io/badge/Stack-Java_17_%2B_Spring_Boot_3.4.5-1E293B?style=flat-square" alt="Java 17 and Spring Boot 3.4.5" />
  <img src="https://img.shields.io/badge/Scope-Solo_Engineered-111827?style=flat-square" alt="Scope: Solo Engineered" />
</p>

<img src="./assets/arch-pedalpower.svg" width="100%" alt="PedalPower Spring Boot MVC and Custom DSA Architecture Diagram" />

**Problem &amp; Solution:** Coordinates fleet availability, rider tiers, driver dispatch, and booking priorities in a self-contained Spring Boot MVC application. Features polymorphic OOP models (`Bike` → `ElectricBike` / `ManualBike`; `User` → `NormalUser` / `PremiumUser`) paired with custom from-scratch data structures (`CustomQueue<T>`, `CustomSorter`, `RequestSorter`) for FIFO and priority-ordered request handling.

- **Stack:** `Java 17` · `Spring Boot 3.4.5` · `Spring Web MVC` · `Thymeleaf` · `Custom DSA` · `Maven`

<details>
<summary><strong>Expand Domain &amp; DSA Implementation Details:</strong> Custom Queue, Sorters &amp; Polymorphic Models</summary>
<br />
<ul>
  <li><strong>From-Scratch Data Structures (<code>dsa/</code>):</strong> Implements an array-backed circular <code>CustomQueue&lt;T&gt;</code> and custom sorting routines (<code>CustomSorter</code>, <code>RequestSorter</code>) rather than delegating scheduling to standard library queues.</li>
  <li><strong>Modular MVC Views:</strong> Server-rendered Thymeleaf portals across user booking, driver profiles, ride tracking, feedback, and admin management.</li>
</ul>
</details>

---

## Additional Projects

| Project | Domain &amp; Engineering Summary | Link / Status |
| :--- | :--- | :--- |
| **Biochem Metabolic Atlas** | Solo-engineered zero-build Vanilla JS SPA (`121.8 KB` JS) featuring an SM-2 spaced-repetition scheduler, compartment explorer, clinical cases, and offline `file://` persistence. | [arudkumaran19/biochem-metabolic-atlas](https://github.com/arudkumaran19/biochem-metabolic-atlas) |
| **REVALORIS Starter Scaffold** | Contract-first MVP engineering scaffold aligning an AI B2B circular-materials marketplace around canonical JSON Schemas, FastAPI + Vite + Supabase boundaries, and AI safety specs. | `Private Repository` |
| **IT3012 Pacman Search Algorithms** | Python AI graph search implementations (DFS and BFS solutions). | [IT24103156/IT3012-Pacman-Search-Algorithms](https://github.com/IT24103156/IT3012-Pacman-Search-Algorithms) |

---

## Technical Expertise

> Click any icon strip or badge group to explore technologies verified directly across my repositories.

<table>
  <tbody>
    <tr>
      <td width="24%"><strong>Languages</strong></td>
      <td>
        <a href="https://skillicons.dev">
          <img src="https://skillicons.dev/icons?i=py,java,rust,ts,cs,js,dart&theme=dark" alt="Python, Java, Rust, TypeScript, C#, JavaScript, Dart" height="30" />
        </a>
        <img src="https://img.shields.io/badge/SQL-0D9488?style=for-the-badge&logo=postgresql&logoColor=white" alt="SQL" height="30" />
      </td>
    </tr>
    <tr>
      <td><strong>AI, ML &amp; Vision</strong></td>
      <td>
        <a href="https://skillicons.dev">
          <img src="https://skillicons.dev/icons?i=pytorch,opencv,sklearn&theme=dark" alt="PyTorch, OpenCV, Scikit-learn" height="30" />
        </a>
        <img src="https://img.shields.io/badge/LangGraph-6D28D9?style=for-the-badge&logo=langchain&logoColor=white" alt="LangGraph" height="30" />
        <img src="https://img.shields.io/badge/RAG_Pipelines-0F766E?style=for-the-badge&logo=databricks&logoColor=white" alt="RAG Pipelines" height="30" />
        <img src="https://img.shields.io/badge/Pandas_%2F_NumPy-2563EB?style=for-the-badge&logo=pandas&logoColor=white" alt="Pandas and NumPy" height="30" />
        <img src="https://img.shields.io/badge/Pydantic_v2-0891B2?style=for-the-badge&logo=pydantic&logoColor=white" alt="Pydantic v2" height="30" />
      </td>
    </tr>
    <tr>
      <td><strong>Backend &amp; Real-Time</strong></td>
      <td>
        <a href="https://skillicons.dev">
          <img src="https://skillicons.dev/icons?i=fastapi,spring,dotnet,express&theme=dark" alt="FastAPI, Spring Boot, .NET 8, Express.js" height="30" />
        </a>
        <img src="https://img.shields.io/badge/Axum_%2F_Tokio-B45309?style=for-the-badge&logo=rust&logoColor=white" alt="Rust Axum and Tokio" height="30" />
        <img src="https://img.shields.io/badge/SQLAlchemy_%2F_Flyway-D97706?style=for-the-badge&logo=sqlalchemy&logoColor=white" alt="SQLAlchemy and Flyway" height="30" />
        <img src="https://img.shields.io/badge/Socket.IO_%2F_SignalR-0284C7?style=for-the-badge&logo=socketdotio&logoColor=white" alt="Socket.IO and SignalR" height="30" />
      </td>
    </tr>
    <tr>
      <td><strong>Frontend &amp; Mobile</strong></td>
      <td>
        <a href="https://skillicons.dev">
          <img src="https://skillicons.dev/icons?i=react,vite,tailwind,flutter,html,css&theme=dark" alt="React, Vite, Tailwind CSS, Flutter, HTML5, CSS3" height="30" />
        </a>
        <img src="https://img.shields.io/badge/Thymeleaf-059669?style=for-the-badge&logo=thymeleaf&logoColor=white" alt="Thymeleaf" height="30" />
      </td>
    </tr>
    <tr>
      <td><strong>Databases &amp; Security</strong></td>
      <td>
        <a href="https://skillicons.dev">
          <img src="https://skillicons.dev/icons?i=postgres,mongodb,supabase&theme=dark" alt="PostgreSQL, MongoDB, Supabase" height="30" />
        </a>
        <img src="https://img.shields.io/badge/MS_SQL_Server-B45309?style=for-the-badge&logo=microsoftsqlserver&logoColor=white" alt="Microsoft SQL Server" height="30" />
        <img src="https://img.shields.io/badge/Argon2id_%2F_bcrypt_%2F_SHA--256-047857?style=for-the-badge&logo=letsencrypt&logoColor=white" alt="Argon2id, bcrypt, and SHA-256" height="30" />
      </td>
    </tr>
    <tr>
      <td><strong>DevOps &amp; Testing</strong></td>
      <td>
        <a href="https://skillicons.dev">
          <img src="https://skillicons.dev/icons?i=docker,githubactions,git,github,vercel&theme=dark" alt="Docker, GitHub Actions, Git, GitHub, Vercel" height="30" />
        </a>
        <img src="https://img.shields.io/badge/Pytest_%2F_Cargo_Test-0369A1?style=for-the-badge&logo=pytest&logoColor=white" alt="Pytest and Cargo Test" height="30" />
      </td>
    </tr>
  </tbody>
</table>

---

## GitHub Analytics

> Engineering telemetry &amp; coding-rhythm insights spanning all public and private repositories, paired with live streaks, 30-day velocity, and daily contribution snake.

<div align="center">

<p>
  <a href="https://github.com/arudkumaran19">
    <img width="100%" src="./assets/analytics-telemetry.svg" alt="Live GitHub Engineering Telemetry across 18 Public and Private Repositories" />
  </a>
</p>

<p>
  <a href="https://github.com/arudkumaran19">
    <img width="100%" src="./assets/analytics-insights.svg" alt="Engineering Insights: Monthly Build Momentum and Weekly Coding Rhythm" />
  </a>
</p>

<p>
  <a href="https://github.com/arudkumaran19">
    <img width="48%" src="https://github-readme-stats.vercel.app/api?username=arudkumaran19&show_icons=true&hide_rank=true&hide=stars,issues&custom_title=Public%20Activity%20Snapshot&line_height=38&card_width=445&border_radius=12&bg_color=090D16&title_color=A78BFA&text_color=E2E8F0&icon_color=14B8A6&border_color=1E293B" alt="Public GitHub Activity Snapshot for arudkumaran19" />
  </a>
  &nbsp;
  <a href="https://github.com/arudkumaran19">
    <img width="48%" src="https://streak-stats.demolab.com?user=arudkumaran19&background=090D16&border=1E293B&stroke=1E293B&ring=10B981&fire=F59E0B&currStreakNum=F8FAFC&sideNums=F8FAFC&currStreakLabel=34D399&sideLabels=94A3B8&dates=64748B&border_radius=12&card_width=445" alt="GitHub contribution streak statistics for arudkumaran19" />
  </a>
</p>

<p>
  <a href="https://github.com/arudkumaran19">
    <img width="100%" src="https://github-readme-activity-graph.ashutosh-dwivedi0710.workers.dev/graph?username=arudkumaran19&bg_color=090D16&color=94A3B8&title_color=2DD4BF&line=14B8A6&point=F59E0B&area=true&area_color=134E4A&border_color=1E293B&radius=12&height=280&custom_title=30-Day%20Contribution%20Velocity" alt="30-Day Contribution Velocity graph for arudkumaran19" />
  </a>
</p>

<p>
  <sub><strong>CONTRIBUTION GRID VISUALIZATION</strong> &nbsp;·&nbsp; Automated Daily via GitHub Actions</sub><br />
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/arudkumaran19/arudkumaran19/output/github-contribution-grid-snake-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/arudkumaran19/arudkumaran19/output/github-contribution-grid-snake.svg" />
    <img width="100%" src="https://raw.githubusercontent.com/arudkumaran19/arudkumaran19/output/github-contribution-grid-snake-dark.svg" alt="Animated contribution graph snake" />
  </picture>
</p>

</div>

---

## Currently Exploring

<p>
  <img src="https://img.shields.io/badge/Agentic_AI-6D28D9?style=flat-square" alt="Agentic AI" />
  <img src="https://img.shields.io/badge/LLM_Applications-2563EB?style=flat-square" alt="LLM Applications" />
  <img src="https://img.shields.io/badge/RAG_Evaluation-0D9488?style=flat-square" alt="RAG Evaluation" />
  <img src="https://img.shields.io/badge/Computer_Vision_%26_PyTorch-10B981?style=flat-square" alt="Computer Vision and PyTorch" />
  <img src="https://img.shields.io/badge/MLOps_%26_Observability-D97706?style=flat-square" alt="MLOps and Observability" />
  <img src="https://img.shields.io/badge/Production_AI_Systems-E11D48?style=flat-square" alt="Production AI Systems" />
</p>

- **Agentic AI &amp; Guardrails:** Multi-agent routing policies, tool-permission boundaries, circuit breakers, and human-in-the-loop sign-off.
- **Computer Vision &amp; Dataset Provenance:** SHA-256 deduplication, leakage-safe splitting, calibration, and PyTorch evaluation pipelines.
- **MLOps &amp; Hybrid Systems:** Containerized inference, Rust/Java/Python service boundaries, multi-provider failover, and fail-closed API contracts.

---

## Partner With Me

> Looking for a technical co-builder, AI &amp; systems architect, or full-stack founding engineer who ships reliable end-to-end products? Let's build something measurable.

<div align="center">

<p>
  <img src="./assets/partnership-models.svg" width="100%" alt="Ways to Partner: Zero-to-One Full-Stack Builds, Guarded AI and ML Engineering, Backend and Security Hardening" />
</p>

<p>
  <strong>Open for:</strong> Founding / Full-Stack Engineering Roles &nbsp;·&nbsp; AI &amp; Agentic Product Builds &nbsp;·&nbsp; High-Impact Startup &amp; R&amp;D Collaborations
</p>

<p>
  <a href="mailto:arudkumaranv@gmail.com?subject=Technical%20Partnership%20%2F%20Collaboration%20Inquiry">
    <img src="https://img.shields.io/badge/Start_a_Conversation-8B5CF6?style=for-the-badge&logo=gmail&logoColor=white" alt="Email arudkumaranv@gmail.com to start a partnership" height="32" />
  </a>
  <a href="https://www.linkedin.com/in/arudkumaran-vengadeswaran">
    <img src="https://img.shields.io/badge/Connect_on_LinkedIn-0D9488?style=for-the-badge&logo=linkedin&logoColor=white" alt="Connect on LinkedIn" height="32" />
  </a>
  <a href="https://github.com/arudkumaran19?tab=repositories">
    <img src="https://img.shields.io/badge/Inspect_Codebases-1D4ED8?style=for-the-badge&logo=github&logoColor=white" alt="Browse arudkumaran19 repositories" height="32" />
  </a>
</p>

<br />

<img src="./assets/footer-banner.svg" width="100%" alt="Great systems turn complex intelligence into quiet reliability | Arudkumaran Vengadeswaran" />

<br /><br />

<img src="https://komarev.com/ghpvc/?username=arudkumaran19&label=PROFILE+VIEWS&color=10B981&style=flat-square" alt="GitHub profile visitor counter for arudkumaran19" />

</div>
