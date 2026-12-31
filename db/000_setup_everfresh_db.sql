-- Used to Create our database

IF NOT EXISTS (SELECT * FROM sys.databases WHERE name = N'everfresh')
BEGIN
	CREATE DATABASE [everfresh];

END;
GO
