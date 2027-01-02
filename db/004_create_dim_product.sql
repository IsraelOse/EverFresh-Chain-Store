-- 004: dim_product
-- One row per product (SKU). See ADR-005.
-- Source: product_catalogue.csv (built by scripts/build_product_catalogue.py, not stored in the repo).
-- Child of dim_subcategory. Parent of fct_price_history, fct_basket_line and store_product.
-- Safe to rerun: creates the table only if it is missing.

USE everfresh;
GO

IF OBJECT_ID(N'dbo.dim_product', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.dim_product (
        product_id          INT             NOT NULL,
        product_name        NVARCHAR(200)   NOT NULL,
        brand               NVARCHAR(60)    NOT NULL,
        private_label_tier  VARCHAR(30)     NOT NULL,
        subcategory_id      SMALLINT        NOT NULL,
        pack_size           DECIMAL(10,3)   NULL,       -- NULL when the source gives no size
        pack_unit           VARCHAR(10)     NULL,
        taxability          VARCHAR(60)     NOT NULL,
        price_source        VARCHAR(20)     NOT NULL,       -- which extract the real price came from (ADR-005)
        shelf_life_days     SMALLINT        NULL,       -- NULL = stock is not tracked by age
        CONSTRAINT PK_dim_product
            PRIMARY KEY (product_id),
        CONSTRAINT FK_dim_product_dim_subcategory
            FOREIGN KEY (subcategory_id) REFERENCES dbo.dim_subcategory (subcategory_id),
        CONSTRAINT CK_dim_product_private_label_tier
            CHECK (private_label_tier IN
                ('National brand', 'Unbranded', 'EverFresh Value', 'EverFresh', 'EverFresh Select')),
        CONSTRAINT CK_dim_product_pack_size
            CHECK (pack_size > 0),
        CONSTRAINT CK_dim_product_pack_unit
            CHECK (pack_unit IN ('g', 'kg', 'mL', 'L', 'each')),
        CONSTRAINT CK_dim_product_pack_pair
            CHECK ((pack_size IS NULL AND pack_unit IS NULL)
                OR (pack_size IS NOT NULL AND pack_unit IS NOT NULL)),
        CONSTRAINT CK_dim_product_price_source
            CHECK (price_source IN ('hammer_primary', 'hammer_fill')),
        CONSTRAINT CK_dim_product_shelf_life_days
            CHECK (shelf_life_days > 0)
    );

    CREATE INDEX IX_dim_product_subcategory_id
        ON dbo.dim_product (subcategory_id);
END;
GO
