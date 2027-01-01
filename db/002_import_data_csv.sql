
USE everfresh;
GO

TRUNCATE TABLE dbo.dim_store;

BULK INSERT dbo.dim_store
FROM 'C:\Users\israe\Desktop\Project\EverFresh\Data\seeds\dim_store.csv'
WITH (
    FIRSTROW        = 2,
    FIELDTERMINATOR = ',',
--    FORMAT          = 'CSV',
    ROWTERMINATOR   = '\n'
);
GO


-- Verify the data loads correctly
    
SELECT COUNT(*) AS row_count FROM dbo.dim_store; --Counts number of rows in the dim_store table

-- Check for duplicate store_id values
SELECT store_id,
COUNT(*) AS store_count
from dbo.dim_store
GROUP BY store_id
HAVING COUNT(*) > 1;

-- Check for store_category count
SELECT store_category, COUNT(*) AS category_count
from dbo.dim_store
GROUP BY store_category
ORDER by category_count DESC;
