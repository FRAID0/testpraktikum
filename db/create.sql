-- crée la base et la table (si elle n'existe pas)
IF DB_ID(N'SmartFactory') IS NULL
BEGIN
  CREATE DATABASE SmartFactory;
END
GO

USE SmartFactory;
GO

IF OBJECT_ID('dbo.SensorData','U') IS NULL
BEGIN
  CREATE TABLE dbo.SensorData (
    id INT IDENTITY(1,1) PRIMARY KEY,
    sensor_name NVARCHAR(200),
    measured_value FLOAT,
    unit NVARCHAR(50),
    measured_at DATETIME2 DEFAULT SYSUTCDATETIME()
  );
END
GO

IF OBJECT_ID('dbo.ReferenceValues','U') IS NULL
BEGIN
  CREATE TABLE dbo.ReferenceValues (
    id INT IDENTITY(1,1) PRIMARY KEY,
    sensor_name NVARCHAR(200),
    value FLOAT,
    unit NVARCHAR(50)
  );
END
GO
