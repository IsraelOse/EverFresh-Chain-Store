-- Used to create the dim_store table if it does not exist

USE everfresh;
GO

IF OBJECT_ID(N'dbo.dim_store', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.dim_store (
        store_id        VARCHAR(10)   NOT NULL PRIMARY KEY,
        store_name      VARCHAR(100)  NOT NULL,
        town            VARCHAR(20)   NOT NULL,
        store_category  VARCHAR(20)   NOT NULL,
        open_date       DATE          NOT NULL,
        latitude        DECIMAL(9,4)  NOT NULL,
        longitude       DECIMAL(9,4)  NOT NULL,
        sq_ft           INT           NOT NULL,
        CONSTRAINT CK_dim_store_category
            CHECK (store_category IN ('Full', 'Compact', 'Express'))
    );
END;
GO
