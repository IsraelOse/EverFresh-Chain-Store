# ADR-004: Local SQL Server first, Azure SQL Database as target

- **Status:** Provisional, pending GRC-7 (ADR-003, transformation compute engine)
- **Date:** 2026-12-31
- **Number:** to be confirmed with the head analyst before merging

## Context

This project's cloud work depends on an Azure for Students subscription in which activation is delayed by an account issue which is being worked on with Microsoft support. Delaying would put the first database work behind schedule, so i improvised by building a local database store now without loosing work when Azure becomes available. Our intended platform is the Microsoft ecosystem stack: Azure SQL Database for storage and Power BI for reporting.

## Decision

We will build locally on **SQL Server 2025 Developer edition**, managed with SQL Server Management Studio 22, and treat **Azure SQL Database** as the target.

- The database is built only from version-controlled scripts in `db/`.
- Store data is loaded from the seed CSV in `Data/seeds/` into the dimension tables by script, and each load ends with checks (row counts, duplicate keys, category counts).
- When the Azure subscription is active, the same scripts create the schema in Azure SQL Database, and only the load step changes.

## Alternatives considered

Several alternatives were considered and my thought process and prices are below while some offers are pay-as-you-go excluding tax and price changes over time (29 - Dec - 2026).

| Option | Free terms | Cost after the free terms | Why not chosen |
|---|---|---|---|
| **SQL Server 2025 Developer (local), chosen for now** | Free; licensed for development and testing only, not production | None while local | Chosen. Same engine family and T-SQL as Azure SQL Database, so the move is mostly a rerun |
| **Azure SQL Database free offer, chosen as target** | Per database each month: 100,000 vCore-seconds, 32 GB data, 32 GB backup. Up to 10 free databases per subscription. No end date while the subscription is active | Only if "continue using for additional charges" is selected: serverless General Purpose at $0.0001740 per vCore-second ($0.6262 per vCore-hour), storage $0.127 per GB-month | Chosen as target. Needs an active Azure subscription, which is the current blocker |
| MySQL Community (local) | Free, open source | None while local | Different SQL dialect from the Azure SQL target, so scripts would need rewriting later. Weaker fit with Power BI and the Microsoft stack we want experience in |
| Azure Database for MySQL Flexible Server | Free for 12 months with a free account: 750 hours a month of Burstable B1MS, 32 GB storage, 32 GB backup | B1ms compute $13.505 per month, storage $0.127 per GB-month | Has a 12-month clock, then a monthly charge. Still needs an Azure subscription, so it does not solve the blocker. Different dialect from the target |
| dbt Core with DuckDB (local) | Free, open source | None while local | A strong free option for local analytics, but DuckDB is an embedded file database, not a server the Azure-hosted Power BI service can refresh from. dbt itself stays in the plan as the transformation tool; this decision is about the database engine |
| Databricks Free Edition | Free; serverless compute only; daily usage quotas that stop compute for the rest of the day when exceeded; no commercial use | Free Edition itself has no charges; paid use means a full Databricks account on a cloud such as Azure (see Azure Databricks) | Separate platform outside Azure, with quota stops that interrupt work. Lakehouse engines are being compared in GRC-7 |
| Azure Synapse serverless SQL pool | No free amount | $5.50 per TB of data processed (minimum 10 MB per query), plus data lake storage | Queries files in the data lake, so it needs the Azure subscription and the lake first. Does not solve the blocker |
| Azure Databricks | No ongoing free tier | Premium tier only: Jobs Compute $0.30 per DBU-hour plus virtual machine costs; Automated Serverless $0.47 per DBU-hour; Serverless SQL $0.79 per DBU-hour | Needs the Azure subscription, and costs more for a small dataset. A candidate for GRC-7, not for this stopgap |

### Two separate 12-month ideas

- **Azure Database for MySQL** is free for the first **12 months** of a free account, then charged at the rates above.
- The **Azure for Students** credit is US$100, to be used within **12 months**, renewable each year while a student.
- The **Azure SQL Database free offer has no 12-month clock.** Its monthly allowance renews every month for as long as the subscription stays active.

## Consequences

**Easier**

- Work continues now. Anyone can rebuild the database from a clone by running the scripts in `db/` in order against an empty SQL Server instance; the checks at the end of each load confirm the result.
- The move to Azure reruns the same schema scripts. Azure SQL Database uses the same engine and T-SQL as SQL Server, so tables, keys and constraints carry over.
- Power BI connects natively to Azure SQL Database, which is why staying on the Microsoft stack matters for the reporting layer.

**Harder or risky**

- **Two script changes are needed before the Azure move, and the scripts should be written for them now:**
  - Azure SQL Database does not support `USE` to switch between databases, and `CREATE DATABASE` has to run from the server's `master` database (or the database is created in the portal or with the Azure CLI). Scripts then connect to the target database directly. Keep `CREATE DATABASE` and `USE` out of the schema scripts, in a separate setup script.
  - `BULK INSERT` from a local path such as `C:\Users\...` does not work in Azure SQL Database. The cloud load reads from Azure Blob Storage through an external data source instead. Keep the load step in its own script so only that file differs between local and Azure.
- **The free tier still needs an Azure subscription.** If activation fails, the target is unavailable (see reversal triggers).
- **Developer edition is for non-production use only.** That fits a portfolio project; nothing built here serves real users.
- **Free allowance can be used up by idle connections.** An open SSMS connection keeps the database awake, which spends free vCore-seconds. The free database pauses after 15 minutes of inactivity, so the first query after a pause is slow. Disconnect SSMS when not in use.

## Cost control

- **Monthly cap: CAD $15.** If forecast spend would pass this, stop and update this ADR before continuing.
- Budget alerts at 25%, 50% and 80% are set **before** any resource is created (GRC-3).
- The free database is created with **"Auto-pause the database until next month"** when the free limit is reached. Switching to "continue using for additional charges" can't be undone for that database, so it requires an update to this ADR first.

## Reversal triggers

We will revisit this decision if any of the following happens:

1. **GRC-7 (ADR-003) chooses a different main engine**, for example a Databricks lakehouse. This ADR is then superseded, and Azure SQL Database is kept only if it is still needed as the serving layer for Power BI.
2. **The Azure subscription is not active by 2027-01-16.** We then choose a target that does not depend on Azure (Databricks Free Edition or a local DuckDB build) and record that in a new ADR.
3. **The free limits are exceeded in two consecutive months, or the data grows past 32 GB.** We then decide between a paid tier within the cost cap and a different engine.
4. **Forecast monthly spend exceeds the CAD $15 cap.**

## Sources

- Azure SQL Database free offer and FAQ: https://learn.microsoft.com/azure/azure-sql/database/free-offer
- Azure SQL Database pricing (single database, vCore, serverless): https://azure.microsoft.com/pricing/details/azure-sql-database/single/
- Azure Database for MySQL free account: https://learn.microsoft.com/azure/mysql/flexible-server/how-to-deploy-on-azure-free-account
- Azure Database for MySQL pricing: https://azure.microsoft.com/pricing/details/mysql/flexible-server/
- Azure Synapse Analytics pricing: https://azure.microsoft.com/pricing/details/synapse-analytics/
- Azure Databricks pricing: https://azure.microsoft.com/pricing/details/databricks/
- Databricks Free Edition limitations: https://docs.databricks.com/aws/en/getting-started/free-edition-limitations
- Azure for Students: https://azure.microsoft.com/free/students
- SQL Server 2025 downloads (Developer edition): https://www.microsoft.com/sql-server/sql-server-downloads
