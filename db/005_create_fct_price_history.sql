-- 005: fct_price_history
-- One row per product, store and price period. See ADR-005.
-- Source: price_history.csv (built by scripts/build_product_catalogue.py, not stored in the repo),
-- repeated for each store that sells the product.
-- effective_from is the first day a price applies.
-- effective_to is the first day it no longer applies (exclusive). NULL = current price.
-- Price on day @d: effective_from <= @d AND (effective_to > @d OR effective_to IS NULL)
-- Child of dim_product and dim_store. Safe to rerun.

USE everfresh;
GO

-- The filtered index below needs both settings ON.
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

IF OBJECT_ID(N'dbo.fct_price_history', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.fct_price_history (
        price_id        BIGINT IDENTITY(1,1)    NOT NULL,
        product_id      INT                     NOT NULL,
        store_id        VARCHAR(10)             NOT NULL,
        price           DECIMAL(10,2)           NOT NULL,   -- what the customer pays
        regular_price   DECIMAL(10,2)           NOT NULL,   -- price before any promotion
        promo_flag      BIT                     NOT NULL
            CONSTRAINT DF_fct_price_history_promo_flag DEFAULT (0),
        is_estimated    BIT                     NOT NULL    -- 1 = worked out with CPI, not observed
            CONSTRAINT DF_fct_price_history_is_estimated DEFAULT (0),
        effective_from  DATE                    NOT NULL,
        effective_to    DATE                    NULL,
        CONSTRAINT PK_fct_price_history
            PRIMARY KEY (price_id),
        CONSTRAINT UQ_fct_price_history_product_id_store_id_effective_from
            UNIQUE (product_id, store_id, effective_from),
        CONSTRAINT FK_fct_price_history_dim_product
            FOREIGN KEY (product_id) REFERENCES dbo.dim_product (product_id),
        CONSTRAINT FK_fct_price_history_dim_store
            FOREIGN KEY (store_id) REFERENCES dbo.dim_store (store_id),
        CONSTRAINT CK_fct_price_history_price
            CHECK (price > 0),
        CONSTRAINT CK_fct_price_history_regular_price
            CHECK (regular_price >= price),
        CONSTRAINT CK_fct_price_history_dates
            CHECK (effective_to IS NULL OR effective_to > effective_from)
    );

    CREATE INDEX IX_fct_price_history_store_id
        ON dbo.fct_price_history (store_id);

    -- At most one current price per product and store.
    CREATE UNIQUE INDEX UX_fct_price_history_current
        ON dbo.fct_price_history (product_id, store_id)
        WHERE effective_to IS NULL;
END;
GO
