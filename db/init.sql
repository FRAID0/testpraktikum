-- db/create.sql
SET NOCOUNT ON;
GO

IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = N'SmartFactory')
BEGIN
    PRINT 'Creating database SmartFactory...';
    CREATE DATABASE SmartFactory;
END
GO

USE SmartFactory;
GO

-- Table: ReferenceValues (historique des valeurs de référence)
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='ReferenceValues' AND xtype='U')
BEGIN
    CREATE TABLE dbo.ReferenceValues (
        id INT IDENTITY(1,1) PRIMARY KEY,
        sensor_name NVARCHAR(200) NOT NULL,
        value FLOAT NOT NULL,
        unit NVARCHAR(50) NULL,
        valid_from DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
        valid_to DATETIME2 NULL,
        created_by NVARCHAR(100) NULL,
        created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
        comment NVARCHAR(400) NULL
    );
    CREATE INDEX IX_ReferenceValues_Sensor_ValidFrom ON dbo.ReferenceValues(sensor_name, valid_from DESC);
END
GO

-- Table: SensorData (historique des mesures)
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='SensorData' AND xtype='U')
BEGIN
    CREATE TABLE dbo.SensorData (
        id BIGINT IDENTITY(1,1) PRIMARY KEY,
        sensor_name NVARCHAR(200),
        measured_value FLOAT,
        unit NVARCHAR(50),
        measured_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
    );
    CREATE INDEX IX_SensorData_Sensor_MeasuredAt ON dbo.SensorData(sensor_name, measured_at DESC);
END
GO

-- Table: DeviationLog (historique des anomalies/déviations détectées)
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='DeviationLog' AND xtype='U')
BEGIN
    CREATE TABLE dbo.DeviationLog (
        id BIGINT IDENTITY(1,1) PRIMARY KEY,
        sensor_name NVARCHAR(200) NOT NULL,
        measured_at DATETIME2 NOT NULL,
        measured_value FLOAT NOT NULL,
        ref_value FLOAT NULL,
        deviation_percent FLOAT NULL,
        deviation_flag BIT NOT NULL DEFAULT 0,
        logged_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
    );
    CREATE INDEX IX_DeviationLog_Sensor_LoggedAt ON dbo.DeviationLog(sensor_name, logged_at DESC);
END
GO

-- View: vCurrentReferenceValues (valeur de référence "courante" par capteur)
IF OBJECT_ID('dbo.vCurrentReferenceValues') IS NULL
BEGIN
    EXEC('
    CREATE VIEW dbo.vCurrentReferenceValues AS
    WITH LatestRef AS (
      SELECT *,
        ROW_NUMBER() OVER (PARTITION BY sensor_name ORDER BY valid_from DESC) AS rn
      FROM dbo.ReferenceValues
      WHERE valid_to IS NULL OR valid_to > SYSUTCDATETIME()
    )
    SELECT id, sensor_name, value, unit, valid_from, valid_to, created_by, created_at, comment
    FROM LatestRef
    WHERE rn = 1
    ');
END
GO



USE SmartFactory;
GO

-- Stored procedure to insert a new reference: mark previous as valid_to = NOW
IF OBJECT_ID('dbo.usp_CreateReference') IS NOT NULL
    DROP PROCEDURE dbo.usp_CreateReference;
GO

CREATE PROCEDURE dbo.usp_CreateReference
    @sensor_name NVARCHAR(200),
    @value FLOAT,
    @unit NVARCHAR(50) = NULL,
    @valid_from DATETIME2 = NULL,
    @created_by NVARCHAR(100) = NULL,
    @comment NVARCHAR(400) = NULL
AS
BEGIN
    SET NOCOUNT ON;

    IF @valid_from IS NULL
        SET @valid_from = SYSUTCDATETIME();

    -- close previous open reference(s) for this sensor
    UPDATE dbo.ReferenceValues
    SET valid_to = DATEADD(ms, -1, @valid_from)
    WHERE sensor_name = @sensor_name
      AND (valid_to IS NULL OR valid_to >= @valid_from);

    INSERT INTO dbo.ReferenceValues(sensor_name, value, unit, valid_from, valid_to, created_by, comment)
    VALUES(@sensor_name, @value, @unit, @valid_from, NULL, @created_by, @comment);

    SELECT SCOPE_IDENTITY() AS new_id;
END
GO


-- View: AbnormalReadings (join current ref + latest sensordata)
USE SmartFactory;
GO

IF OBJECT_ID('dbo.AbnormalReadings', 'V') IS NOT NULL
    DROP VIEW dbo.AbnormalReadings;
GO

CREATE VIEW dbo.AbnormalReadings AS
SELECT
    r.sensor_name,
    r.value        AS ref_value,
    r.unit         AS ref_unit,
    s.measured_value,
    s.unit         AS measured_unit,
    s.measured_at,
    ROUND(((s.measured_value - r.value) / NULLIF(r.value, 0)) * 100, 2) AS deviation_percent,
    CASE
        WHEN ABS((s.measured_value - r.value) / NULLIF(r.value, 0)) * 100 <= 2
            THEN 'Normal'
        ELSE 'Abnormal'
    END AS status
FROM dbo.vCurrentReferenceValues r
JOIN dbo.SensorData s
  ON r.sensor_name = s.sensor_name
WHERE r.value IS NOT NULL
  AND ABS((s.measured_value - r.value) / NULLIF(r.value, 0)) * 100 > 2;
GO


-- Trigger to log deviations on insert into SensorData
IF OBJECT_ID('dbo.trg_SensorData_AfterInsert') IS NOT NULL
    DROP TRIGGER dbo.trg_SensorData_AfterInsert;
GO


USE SmartFactory;
GO

-- Insérer les valeurs initiales dans ReferenceValues
IF NOT EXISTS (SELECT 1 FROM dbo.ReferenceValues)
BEGIN
    INSERT INTO dbo.ReferenceValues(sensor_name, value, unit, valid_from, valid_to, created_by, comment)
    VALUES
    ('Température_Chaudière', 810.0, '°C', SYSUTCDATETIME(), NULL, 'initial', 'Valeur de référence initiale'),
    ('Pression_Pompe', 5.0, 'bar', SYSUTCDATETIME(), NULL, 'initial', 'Valeur de référence initiale'),
    ('Température_Four', 450.0, '°C', SYSUTCDATETIME(), NULL, 'initial', 'Valeur de référence initiale'),
    ('Pression_Hydraulique', 120.0, 'psi', SYSUTCDATETIME(), NULL, 'initial', 'Valeur de référence initiale'),
    ('Température_Refroidisseur', 12.0, '°C', SYSUTCDATETIME(), NULL, 'initial', 'Valeur de référence initiale'),
    ('Niveau_Reservoir_A', 75.0, '%', SYSUTCDATETIME(), NULL, 'initial', 'Valeur de référence initiale'),
    ('Niveau_Reservoir_B', 40.0, '%', SYSUTCDATETIME(), NULL, 'initial', 'Valeur de référence initiale'),
    ('Débit_Eau_Entrée', 3.5, 'm3/h', SYSUTCDATETIME(), NULL, 'initial', 'Valeur de référence initiale'),
    ('Débit_Air_Compressé', 250.0, 'l/min', SYSUTCDATETIME(), NULL, 'initial', 'Valeur de référence initiale'),
    ('Niveau_Huile', 60.0, '%', SYSUTCDATETIME(), NULL, 'initial', 'Valeur de référence initiale'),
    ('Tension_Ligne_1', 230.0, 'V', SYSUTCDATETIME(), NULL, 'initial', 'Valeur de référence initiale'),
    ('Tension_Ligne_2', 400.0, 'V', SYSUTCDATETIME(), NULL, 'initial', 'Valeur de référence initiale'),
    ('Courant_Moteur_A', 15.0, 'A', SYSUTCDATETIME(), NULL, 'initial', 'Valeur de référence initiale'),
    ('Vibration_Moteur_B', 1.2, 'mm/s', SYSUTCDATETIME(), NULL, 'initial', 'Valeur de référence initiale'),
    ('Vibration_Moteur_C', 3.5, 'mm/s', SYSUTCDATETIME(), NULL, 'initial', 'Valeur de référence initiale');
END
GO

USE SmartFactory;
GO

-- Supprimer la view si elle existe déjà
IF OBJECT_ID('dbo.vAbnormalReadings', 'V') IS NOT NULL
    DROP VIEW dbo.vAbnormalReadings;
GO

-- Création de la view pour les anomalies
CREATE VIEW dbo.vAbnormalReadings AS
WITH Latest AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY sensor_name ORDER BY measured_at DESC) AS rn
    FROM dbo.SensorData
)
SELECT
    r.sensor_name,
    r.value AS soll_value,
    r.unit AS soll_unit,
    l.measured_value,
    l.unit AS measured_unit,
    l.measured_at,
    CASE 
        WHEN r.value = 0 THEN NULL
        ELSE ROUND(((l.measured_value - r.value) / NULLIF(r.value, 0)) * 100, 2)
    END AS deviation_percent,
    CASE 
        WHEN r.value IS NULL THEN 'Unknown'
        WHEN ABS((l.measured_value - r.value) / NULLIF(r.value, 0)) * 100 > 2 THEN 'Hors tolérance'
        ELSE 'OK'
    END AS status
FROM dbo.vCurrentReferenceValues r
JOIN Latest l 
    ON r.sensor_name = l.sensor_name 
   AND l.rn = 1;
GO


USE SmartFactory;
GO

IF OBJECT_ID('dbo.trg_SensorData_AfterInsert', 'TR') IS NOT NULL
    DROP TRIGGER dbo.trg_SensorData_AfterInsert;
GO

CREATE TRIGGER dbo.trg_SensorData_AfterInsert
ON dbo.SensorData
AFTER INSERT
AS
BEGIN
    SET NOCOUNT ON;

    INSERT INTO dbo.DeviationLog(
        sensor_name, 
        measured_at, 
        measured_value, 
        ref_value, 
        deviation_percent, 
        deviation_flag, 
        logged_at
    )
    SELECT 
        i.sensor_name,
        i.measured_at,
        i.measured_value,
        r.value AS ref_value,
        ROUND(((i.measured_value - r.value) / NULLIF(r.value,0)) * 100, 2) AS deviation_percent,
        1 AS deviation_flag,
        SYSUTCDATETIME() AS logged_at
    FROM inserted i
    JOIN dbo.vCurrentReferenceValues r 
        ON r.sensor_name = i.sensor_name
    WHERE r.value IS NOT NULL
      AND ABS((i.measured_value - r.value) / NULLIF(r.value,0)) * 100 > 2;  -- uniquement anomalies
END
GO
