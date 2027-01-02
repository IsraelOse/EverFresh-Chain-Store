-- 003: dim_subcategory
-- One row per product subcategory (50 rows). Source: Data/seeds/everfresh_category_schema.csv.
-- Parent of dim_product. Safe to rerun: creates the table only if it is missing.

USE everfresh;
GO

IF OBJECT_ID(N'dbo.dim_subcategory', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.dim_subcategory (
        subcategory_id          SMALLINT        NOT NULL,
        department              VARCHAR(40)     NOT NULL,
        subcategory             VARCHAR(50)     NOT NULL,
        perishability_tier      VARCHAR(20)     NOT NULL,
        taxability_canada       VARCHAR(60)     NOT NULL,
        seasonality             VARCHAR(50)     NOT NULL,
        typical_sku_type        VARCHAR(30)     NOT NULL,
        CONSTRAINT PK_dim_subcategory
            PRIMARY KEY (subcategory_id),
        CONSTRAINT UQ_dim_subcategory_department_subcategory
            UNIQUE (department, subcategory),
        CONSTRAINT CK_dim_subcategory_perishability_tier
            CHECK (perishability_tier IN ('High', 'Medium-High', 'Medium', 'Frozen', 'Non-Perishable'))
    );
END;
GO
