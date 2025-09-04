USE SmartFactory;
GO

DELETE FROM dbo.ReferenceValues; -- optionnel

INSERT INTO dbo.ReferenceValues (sensor_name, ref_value, unit) VALUES
('Température_Chaudière', 810.0, '°C'),
('Pression_Pompe', 5.0, 'bar'),
('Température_Four', 450.0, '°C'),
('Pression_Hydraulique', 120.0, 'psi'),
('Température_Refroidisseur', 12.0, '°C'),
('Niveau_Reservoir_A', 75.0, '%'),
('Niveau_Reservoir_B', 40.0, '%'),
('Débit_Eau_Entrée', 3.5, 'm3/h'),
('Débit_Air_Compressé', 250.0, 'l/min'),
('Niveau_Huile', 60.0, '%'),
('Tension_Ligne_1', 230.0, 'V'),
('Tension_Ligne_2', 400.0, 'V'),
('Courant_Moteur_A', 15.0, 'A'),
('Vibration_Moteur_B', 1.2, 'mm/s'),
('Vibration_Moteur_C', 3.5, 'mm/s');
GO
