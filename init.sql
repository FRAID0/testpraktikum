-- init.sql
USE master;
IF DB_ID('SmartFactory') IS NULL
BEGIN
    CREATE DATABASE SmartFactory;
END
GO
USE SmartFactory;
GO

CREATE TABLE IF NOT EXISTS dbo.ReferenceValues (
    id INT IDENTITY(1,1) PRIMARY KEY,
    sensor_name NVARCHAR(100) NOT NULL,
    value FLOAT NOT NULL,
    unit NVARCHAR(20) NULL,
    valid_from DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    valid_to DATETIME2 NULL,
    created_by NVARCHAR(100) NULL,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    comment NVARCHAR(400) NULL
);
GO

-- Index
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_ReferenceValues_Sensor_Active')
BEGIN
    CREATE INDEX IX_ReferenceValues_Sensor_Active
        ON dbo.ReferenceValues(sensor_name, valid_to);
END
GO

-- View for current refs
IF OBJECT_ID('dbo.vCurrentReferenceValues') IS NOT NULL
    DROP VIEW dbo.vCurrentReferenceValues;
GO
CREATE VIEW dbo.vCurrentReferenceValues AS
SELECT r.*
FROM dbo.ReferenceValues r
WHERE r.valid_to IS NULL;
GO

-- Stored proc to create a new reference (transactional)
IF OBJECT_ID('dbo.usp_CreateReference') IS NOT NULL
    DROP PROCEDURE dbo.usp_CreateReference;
GO
CREATE PROCEDURE dbo.usp_CreateReference
    @sensor_name NVARCHAR(100),
    @value FLOAT,
    @unit NVARCHAR(20) = NULL,
    @valid_from DATETIME2 = NULL,
    @created_by NVARCHAR(100) = NULL,
    @comment NVARCHAR(400) = NULL
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    DECLARE @now DATETIME2 = SYSUTCDATETIME();
    IF @valid_from IS NULL SET @valid_from = @now;

    BEGIN TRY
        BEGIN TRAN;

        -- Prevent simple backdating conflict for MVP
        IF EXISTS (
            SELECT 1 FROM dbo.ReferenceValues r
            WHERE r.sensor_name = @sensor_name
              AND r.valid_to IS NULL
              AND r.valid_from > @valid_from
        )
        BEGIN
            RAISERROR('Backdated valid_from conflicts with current version', 16, 1);
        END

        -- Close current version
        UPDATE dbo.ReferenceValues
        SET valid_to = @valid_from
        WHERE sensor_name = @sensor_name
          AND valid_to IS NULL;

        -- Insert new version
        INSERT INTO dbo.ReferenceValues (sensor_name, value, unit, valid_from, valid_to, created_by, created_at, comment)
        VALUES (@sensor_name, @value, @unit, @valid_from, NULL, @created_by, @now, @comment);

        COMMIT TRAN;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK TRAN;
        DECLARE @ErrMsg NVARCHAR(4000) = ERROR_MESSAGE();
        THROW 50000, @ErrMsg, 1;
    END CATCH
END
GO

-- Example inserts
INSERT INTO dbo.ReferenceValues (sensor_name, value, unit, valid_from, created_by, comment)
VALUES
('Température_Chaudière', 810, '°C', SYSUTCDATETIME(), 'init', 'Valeur initiale'),
('Pression_Pompe', 5.0, 'bar', SYSUTCDATETIME(), 'init', 'Valeur initiale');
GO