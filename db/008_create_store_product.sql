-- 008: store_product
-- One row per product a store sells (bridge between dim_store and dim_product).
-- Source: store_product.csv (built by scripts/build_store_product.py, not stored in the repo).
-- Full stores carry 100%, Compact 65%, Express 40% (ADR-005).
-- listed_to is the first day the product is no longer sold (exclusive). NULL = still sold.
-- Child of dim_store and dim_product. Safe to rerun.

USE everfresh;
GO

IF OBJECT_ID(N'dbo.store_product', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.store_product (
        store_id        VARCHAR(10)     NOT NULL,
        product_id      INT             NOT NULL,
        listed_from     DATE            NOT NULL,
        listed_to       DATE            NULL,
        CONSTRAINT PK_store_product
            PRIMARY KEY (store_id, product_id),
        CONSTRAINT FK_store_product_dim_store
            FOREIGN KEY (store_id) REFERENCES dbo.dim_store (store_id),
        CONSTRAINT FK_store_product_dim_product
            FOREIGN KEY (product_id) REFERENCES dbo.dim_product (product_id),
        CONSTRAINT CK_store_product_dates
            CHECK (listed_to IS NULL OR listed_to > listed_from)
    );

    CREATE INDEX IX_store_product_product_id
        ON dbo.store_product (product_id);
END;
GO
