-- 007: fct_basket_line
-- One row per item in a basket. Source: the sales simulator.
-- unit_price is copied in at the time of sale, so later price changes never alter a past sale.
-- line_value must be rounded half up on exact decimals, as ROUND does on DECIMAL here.
-- Python round() on floats gives a different cent on some weighed items.
-- Returns go in their own table, so units are always positive here.
-- Child of fct_basket and dim_product. Safe to rerun.

USE everfresh;
GO

IF OBJECT_ID(N'dbo.fct_basket_line', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.fct_basket_line (
        basket_id       INT             NOT NULL,
        line_number     SMALLINT        NOT NULL,
        product_id      INT             NOT NULL,
        units           DECIMAL(10,3)   NOT NULL,   -- decimals for items sold by weight
        unit_price      DECIMAL(10,2)   NOT NULL,
        discount_amount DECIMAL(10,2)   NOT NULL
            CONSTRAINT DF_fct_basket_line_discount_amount DEFAULT (0),
        line_value      DECIMAL(12,2)   NOT NULL,
        CONSTRAINT PK_fct_basket_line
            PRIMARY KEY (basket_id, line_number),
        CONSTRAINT FK_fct_basket_line_fct_basket
            FOREIGN KEY (basket_id) REFERENCES dbo.fct_basket (basket_id),
        CONSTRAINT FK_fct_basket_line_dim_product
            FOREIGN KEY (product_id) REFERENCES dbo.dim_product (product_id),
        CONSTRAINT CK_fct_basket_line_line_number
            CHECK (line_number >= 1),
        CONSTRAINT CK_fct_basket_line_units
            CHECK (units > 0),
        CONSTRAINT CK_fct_basket_line_unit_price
            CHECK (unit_price >= 0),
        CONSTRAINT CK_fct_basket_line_discount_amount
            CHECK (discount_amount >= 0),
        CONSTRAINT CK_fct_basket_line_line_value
            CHECK (line_value >= 0
               AND line_value = ROUND(units * unit_price - discount_amount, 2))
    );

    CREATE INDEX IX_fct_basket_line_product_id
        ON dbo.fct_basket_line (product_id);
END;
GO
