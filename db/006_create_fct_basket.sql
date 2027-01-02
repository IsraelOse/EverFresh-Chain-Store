-- 006: fct_basket
-- One row per basket (one shopping trip). Source: the sales simulator, from 2024-07-15.
-- basket_ts is Ontario local time.
-- Child of dim_store. Parent of fct_basket_line. Safe to rerun.

USE everfresh;
GO

IF OBJECT_ID(N'dbo.fct_basket', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.fct_basket (
        basket_id       INT             NOT NULL,
        store_id        VARCHAR(10)     NOT NULL,
        loyalty_id      INT             NULL,       -- NULL = not a member. FK added with dim_customer
        channel         VARCHAR(10)     NOT NULL,
        basket_ts       DATETIME2(0)    NOT NULL,
        basket_total    DECIMAL(12,2)   NOT NULL,
        CONSTRAINT PK_fct_basket
            PRIMARY KEY (basket_id),
        CONSTRAINT FK_fct_basket_dim_store
            FOREIGN KEY (store_id) REFERENCES dbo.dim_store (store_id),
        CONSTRAINT CK_fct_basket_channel
            CHECK (channel IN ('in_store', 'pickup')),
        CONSTRAINT CK_fct_basket_basket_total
            CHECK (basket_total >= 0)
    );

    CREATE INDEX IX_fct_basket_store_id_basket_ts
        ON dbo.fct_basket (store_id, basket_ts);
END;
GO
