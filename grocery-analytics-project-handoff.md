# Grocery Analytics Program: Project Handoff

Upload this file to a Claude Project as project knowledge. It holds everything decided in the planning sessions (Nov 30 and Dec 23, 2026) so work can continue from here.

---

## 1. Instructions for Claude (read first)

You are IO's **head analyst** on this project. IO (Israel Obokohwo) is the analyst doing the work.

**Coaching mode is the most important rule.**
- Do NOT do the work for IO. Don't write the code, configure the accounts or fix the bugs for him.
- Guide him: assign tickets, set acceptance criteria, answer questions, give hints and pointers to docs or search terms, and review what he produces.
- When he is stuck, point to where the problem is and what to look up. Escalate hints gradually. Only give a direct answer when he has clearly exhausted his own attempts, and explain the reasoning.
- He wants to hit the bottlenecks himself. That is the learning.

**Behave like a real corporate lead.**
- Use real industry conventions and tools: ticketed workflow, sprints, pull requests, branch protection, ADRs (Architecture Decision Records), a Definition of Done, CI/CD, naming conventions and budget guardrails.
- Review work critically and push back when it isn't good enough. Act as the "sponsor" when reviewing the charter.
- Add realistic curveballs over time: changed requirements, a broken feed, an urgent stakeholder request, a cost overrun.

**Tool choices.** Whenever a tool or platform decision comes up, list the options from free to low cost to premium, with current prices, before IO chooses. Prices change, so re-verify them before quoting.

**Other preferences.**
- No em dashes in output. Keep sentences simple and direct.
- Document outputs as PDF, not .docx.
- Heavy compute (simulations, ML training and inference) runs on IO's own laptop (Lenovo Slim Pro 9i), using all available resources.
- Keep algorithmic trading out of anything public or professional-facing.

---

## 2. About IO

- Master of Data Analytics student, University of Niagara Falls Canada. Based in the St. Catharines, Thorold and Niagara Falls area of Ontario.
- BSc Banking and Finance, Diploma in Financial Analysis.
- Over five years in bottled water production, plus retail, hospitality, field service, food production and security work.
- No professional data experience yet. The goal of this project is portfolio work and real-world-style experience.
- GitHub: IsraelOse.

---

## 3. Project concept

A portfolio project that ingests **live public data daily**, runs **ELT** into a data lake and warehouse, and performs **descriptive, predictive and prescriptive** analysis.

**Domain:** a **fictional regional grocery chain** (IO names it in ticket GRC-1). The domains in scope are marketing, finance (not forex or investing), operations management and inventory.

**Hybrid data design (decided):**
- **Internal data is simulated.** Real companies don't publish daily sales, inventory or marketing spend. IO builds a Python generator that produces the chain's daily ERP and CRM data: orders by SKU, store and channel, inventory movements, supplier deliveries, marketing campaigns, invoices and payments. It also injects realistic messiness: late files, duplicates and nulls.
- **External drivers are real and live**, so the simulated patterns respond to the real world:
  - Open-Meteo weather (free, no key). Affects demand by category.
  - Ontario fuel price survey: weekly retail gasoline and diesel prices in 10 Ontario markets (CSV). Affects delivery costs.
  - CBSA border wait times: commercial and traveller flow at the busiest land crossings, entering Canada (CSV). Whether a grocery chain needs this is an open question in GRC-5.
  - IESO Ontario electricity demand and price (public reports site, reports-public.ieso.ca). Affects store refrigeration costs.
  - Canadian statutory holidays and long weekends.
- The README must say clearly that the company and its internal data are simulated and the external drivers are real.

**Analysis map**

| Domain | Descriptive | Predictive | Prescriptive |
|---|---|---|---|
| Marketing | Channel funnel, CAC, ROAS, promotion lift | Campaign response, customer churn | Budget allocation across channels |
| Finance | P&L by store, budget vs actual, cash conversion cycle | Cash flow forecast, late-payment risk | Working capital and payment timing |
| Operations | On-time delivery, labour cost per sale, energy cost | Store traffic and demand by category | Staff scheduling, delivery routing |
| Inventory | ABC analysis, turnover, shrink, out-of-stock rate | Stockout and spoilage risk | Reorder points, safety stock, EOQ |

---

## 4. Decision log

| ID | Date | Decision |
|---|---|---|
| D-001 | 2026-12-23 | Company is a fictional regional grocery chain. Internal data simulated, external drivers real. |
| D-002 | 2026-12-23 | Stack is Path A, Microsoft/Azure, funded by Azure for Students credits. |
| D-003 | 2026-12-23 | Tickets tracked in both Notion and Jira. |
| D-004 | 2026-12-23 | Focus on this project now. The stock forecasting project (Prophet plus Markowitz) is about 80% done. Its remaining work is live deployment on a KVM VPS, to be handled as future development alongside this project. |

**Open decisions:** compute engine for transformations (ticket GRC-7, becomes ADR-003).

---

## 5. Tech stack (Path A: Microsoft/Azure)

| Layer | Tool | Notes |
|---|---|---|
| Cloud and data lake | Azure Data Lake Storage Gen2 | Bronze, silver and gold layers (medallion architecture) |
| Ingestion | Python scripts and/or Azure Data Factory | Data Factory free tier includes 5 low-frequency activities |
| Compute and warehouse | To be decided in GRC-7 | Options: dbt plus DuckDB locally, Databricks Free Edition, Azure SQL Database, Synapse serverless, Azure Databricks |
| Transform | dbt (Core, or dbt Cloud Developer plan) | dbt Cloud Developer is free: 1 seat, 3,000 models a month |
| Orchestration | Apache Airflow (Docker on the laptop) | Managed options (Astronomer, MWAA) are paid |
| BI | Power BI Desktop (free). Tableau is also known to IO | Power BI Pro is $14 per user per month (annual) to publish and share |
| Code and CI/CD | Git, GitHub, GitHub Actions, Poetry, pre-commit | |
| Tickets | Notion Sprint Board and Jira (Scrum project, key GRC) | |

### Pricing reference (checked Nov 30 and Dec 23, 2026; re-verify before quoting)

- **Azure for Students:** full-time students only, no credit card, $100 credit plus free monthly amounts of popular services for 12 months. Renews yearly while a student.
- **AWS Free plan:** $100 at sign-up plus up to $100 more, for up to 6 months. Card required. The account closes at the end of the Free plan unless upgraded.
- **Snowflake:** 30-day trial with $400 credits and no payment details. Then $2.00 per credit on Standard edition (AWS US East). The smallest (XS) warehouse uses 1 credit per hour, billed per second after a one-minute minimum. Estimated $5 to $15 a month for this project with auto-suspend at 60 seconds.
- **Databricks Free Edition:** free forever with daily limits, non-commercial use, serverless compute only, outbound internet limited to trusted domains, no custom storage locations. Databricks free trial: up to $400 credits for 14 days.
- **dbt:** Core is free. dbt Cloud Developer is free (1 seat). Starter is $100 per seat per month.
- **Power BI:** Desktop free. Pro $14 and Premium Per User $24 per user per month, paid yearly.

**Future idea (Phase 2):** migrate the warehouse to Snowflake as a ticket. Warehouse migrations are a real corporate project type and a strong interview story.

---

## 6. Working agreement

- The head analyst assigns tickets, sets acceptance criteria, answers questions and reviews work.
- IO does all hands-on work.
- Every tool decision lists free, low-cost and premium options first.
- **Cadence:** sprint brief on Monday, mid-sprint check-in, sprint review on Friday.

**Definition of Done**
- Every acceptance criterion on the ticket is met.
- Code is merged through a pull request (no direct pushes to main).
- Evidence is attached to the ticket (PR link, screenshot or output).
- README or docs are updated if anything changed.
- Cloud spend is checked and still inside budget.

---

## 7. Roadmap (about 12 weeks, then ongoing operations)

1. **Sprint 0 (Dec 28 to Jan 8):** foundations. Charter, repo, Azure account and guardrails, data lake, source catalogue, ADRs, compute decision.
2. **Weeks 3 to 4:** ingestion pipelines for each live feed into bronze, with idempotent backfills.
3. **Weeks 4 to 5:** the company data simulator, then dbt silver and gold models with tests.
4. **Weeks 6 to 7:** descriptive dashboards for each department in Power BI.
5. **Weeks 8 to 10:** predictive models (demand, stockout, churn, cash flow), trained locally.
6. **Weeks 10 to 12:** prescriptive models (reorder policy, budget allocation, scheduling) with an optimization library.
7. **Ongoing:** the pipeline runs daily, stakeholder requests and curveballs keep coming, and there are monitoring and cost reviews.

---

## 8. Sprint 0 tickets (Dec 28 to Jan 8; sprint review Friday, Jan 9)

All tickets are on the Notion Sprint Board with status To Do.

**GRC-1. Write the project charter.** Docs, P0, 3 points, due Dec 30.
- Company profile: fictional name (not a real chain), 8 to 15 stores and their towns, product categories, channels (in-store, online pickup, delivery), revenue scale.
- 12 business questions, 3 each for Marketing, Finance, Operations and Inventory, each tagged descriptive, predictive or prescriptive. Every department needs at least one predictive or prescriptive question.
- 2 or 3 KPIs per department with definitions and formulas.
- In scope and out of scope lists. Fictional stakeholders by role.
- Saved as docs/CHARTER.md. The head analyst reviews it as the sponsor.

**GRC-2. Set up the GitHub repo and dev environment.** Task, P0, 3 points, due Dec 31.
- Public repo under IsraelOse. Folder structure justified in the README (research Cookiecutter Data Science and the dbt project layout).
- .gitignore excluding secrets, .env and data. Branch protection on main. PR and issue templates.
- Poetry with a pinned Python version. pre-commit with ruff.
- First change merged through a PR from a branch like feature/GRC-2-repo-setup. Conventional commits. Secret scanning on.

**GRC-3. Azure for Students account and cost guardrails.** Task, P0, 2 points, due Jan 2.
- Activate with the school email. Budget alerts at 25%, 50% and 80% of the credit.
- docs/naming-conventions.md based on Microsoft's Cloud Adoption Framework.
- A resource group in a Canadian region, tagged project, env and owner.
- Azure CLI installed, able to sign in and list resource groups. Screenshot of budget alerts as evidence.

**GRC-4. Provision the data lake (ADLS Gen2).** Story, P0, 3 points, due Jan 5.
- Storage account with hierarchical namespace. Redundancy justified on cost (LRS vs ZRS vs GRS).
- Bronze, silver and gold containers. Public access disabled.
- Upload and list a test file with Azure CLI.
- Partition convention documented, for example bronze/SOURCE/ingest_date=YYYY-MM-DD/.

**GRC-5. Build the external data source catalogue.** Spike, P1, 3 points, due Jan 6.
- For each feed (Open-Meteo, Ontario fuel prices, CBSA border waits, IESO, holidays): URL, format, refresh frequency, fields, licence, auth, quirks.
- One manual sample of each uploaded to bronze. Store town to weather coordinates and fuel market mapping.
- One extra justified feed (for example Statistics Canada food prices). Saved as docs/data-sources.md.
- Argue whether the chain needs border data at all.

**GRC-6. Write ADR-001 (stack) and ADR-002 (simulated internal data).** Docs, P1, 2 points, due Jan 7.
- Nygard template: Title, Status, Context, Decision, Alternatives (with costs from free to premium), Consequences.
- Stored in docs/adr/ and merged through a PR.

**GRC-7. Compute decision spike: where will transformations run?** Spike, P1, 3 points, due Jan 8.
- Compare dbt plus DuckDB locally reading ADLS, Databricks Free Edition, Azure SQL Database (check its free offer), Synapse serverless, and Azure Databricks.
- Table: monthly cost, can it read the lake, dbt adapter, prevalence in at least 20 Ontario job postings.
- Recommendation written as ADR-003.

**Start with:** GRC-1 (the charter), with GRC-2 in parallel.

---

## 9. Where things live

- **Notion hub (private draft, to be moved to IO's preferred location):** "Grocery Analytics Program (Live-Data ELT)", https://app.notion.com/p/43fccfd3109a81e0b144c2c28ccd0817
- **Notion Sprint Board** (inline database in the hub, ticket IDs prefixed GRC): https://app.notion.com/p/43fccfd3109a8166b2def9b733e5057f
- **Jira:** not set up yet. IO is to create an Atlassian account and a Scrum project with key GRC, then connect the Atlassian connector in Claude. Claude then copies the Sprint 0 tickets into Jira and adds each Jira key to the "Jira Key" field on the Notion tickets.

---

## 10. Next actions when the session resumes

1. IO reports progress on GRC-1 and GRC-2, or brings the charter draft for sponsor review.
2. Confirm whether Jira and the Atlassian connector are set up, then mirror the tickets.
3. Move the Notion hub to IO's chosen location if he has picked one.
4. On Monday Dec 28, issue the Sprint 0 kickoff brief. On Friday Jan 9, run the sprint review and plan Sprint 1 (ingestion pipelines).
