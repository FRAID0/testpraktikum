# app/db.py
"""
Database utilities for the ReferenceValues MVP.

Requirements:
 - pyodbc
 - python-dotenv

Place a `backend/.env` (or ../.env relative to this file) with:
DB_HOST=localhost
DB_PORT=1433
DB_NAME=SmartFactory
DB_USER=sa
DB_PASSWORD=YourStrong!Pass123
RUNNING_LOCALLY=1  # optional
"""

import os
import time
from typing import List, Dict, Optional
from dotenv import load_dotenv
import pyodbc

# Load .env from backend/.env (one level up from this file)
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

DB_SERVER = os.getenv('DB_HOST', 'db')
DB_PORT = os.getenv('DB_PORT', '1433')
DB_NAME = os.getenv('DB_NAME', 'SmartFactory')
DB_USER = os.getenv('DB_USER', 'sa')
DB_PASS = os.getenv('DB_PASSWORD', 'YourStrong!Pass123')

# If running the backend locally but env uses 'db' (Docker service name),
# force localhost to ease local dev.
if DB_SERVER == 'db' and os.getenv('RUNNING_LOCALLY', '1') == '1':
    DB_SERVER = 'localhost'

# Choose the driver name that exists on your system (check pyodbc.drivers()).
# On Windows typically: "ODBC Driver 18 for SQL Server"
# On Linux with msodbcsql installed: same name
DRIVER_NAME = os.getenv('ODBC_DRIVER', 'ODBC Driver 18 for SQL Server')

CONN_STR = (
    f"DRIVER={{{DRIVER_NAME}}};"
    f"SERVER={DB_SERVER},{DB_PORT};"
    f"DATABASE={DB_NAME};"
    f"UID={DB_USER};PWD={DB_PASS};"
    "Encrypt=no;TrustServerCertificate=yes;"
)

def get_conn(retries: int = 6, delay: int = 3):
    """
    Return a pyodbc connection. Retries a few times if connection fails (useful at startup).
    Raises the last exception if all retries fail.
    """
    last_exc = None
    for attempt in range(1, retries + 1):
        try:
            conn = pyodbc.connect(CONN_STR, autocommit=False, timeout=5)
            return conn
        except Exception as e:
            last_exc = e
            # simple logging to console — replace with proper logger if desired
            print(f"[db.get_conn] attempt {attempt}/{retries} failed: {e}")
            time.sleep(delay)
    # If we are here, all attempts failed
    raise last_exc

def call_create_reference(sensor_name: str,
                          value: float,
                          unit: Optional[str] = None,
                          valid_from: Optional[str] = None,
                          created_by: Optional[str] = None,
                          comment: Optional[str] = None) -> None:
    """
    Calls the stored procedure dbo.usp_CreateReference with the provided parameters.
    valid_from should be either a datetime string acceptable by SQL Server or None.
    """
    conn = get_conn()
    try:
        cur = conn.cursor()
        # pyodbc parameter placeholders are '?'
        params = (sensor_name, value, unit, valid_from, created_by, comment)
        cur.execute("EXEC dbo.usp_CreateReference ?,?,?,?,?,?", params)
        conn.commit()
    finally:
        conn.close()

def fetch_current_refs(sensor_name: Optional[str] = None) -> List[Dict]:
    """
    Fetch the current references from the view dbo.vCurrentReferenceValues.
    Returns a list of dicts (column name -> value).
    """
    conn = get_conn()
    try:
        cur = conn.cursor()
        if sensor_name:
            cur.execute(
                "SELECT id, sensor_name, value, unit, valid_from, valid_to, created_by, created_at, comment "
                "FROM dbo.vCurrentReferenceValues WHERE sensor_name = ?",
                (sensor_name,)
            )
        else:
            cur.execute(
                "SELECT id, sensor_name, value, unit, valid_from, valid_to, created_by, created_at, comment "
                "FROM dbo.vCurrentReferenceValues"
            )
        cols = [c[0] for c in cur.description]
        rows = [dict(zip(cols, row)) for row in cur.fetchall()]
        return rows
    finally:
        conn.close()

def fetch_history(sensor_name: str) -> List[Dict]:
    """
    Fetch history for a given sensor from dbo.ReferenceValues ordered by valid_from desc.
    """
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, sensor_name, value, unit, valid_from, valid_to, created_by, created_at, comment "
            "FROM dbo.ReferenceValues WHERE sensor_name = ? ORDER BY valid_from DESC",
            (sensor_name,)
        )
        cols = [c[0] for c in cur.description]
        rows = [dict(zip(cols, row)) for row in cur.fetchall()]
        return rows
    finally:
        conn.close()

def fetch_latest_sensordata() -> List[Dict]:
    """
    Return the latest measurement per sensor from dbo.SensorData.
    Useful if SensorData contains an historical log.
    """
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("""
            WITH Latest AS (
                SELECT *,
                       ROW_NUMBER() OVER (PARTITION BY sensor_name ORDER BY measured_at DESC) AS rn
                FROM dbo.SensorData
            )
            SELECT id, sensor_name, measured_value, unit, measured_at
            FROM Latest
            WHERE rn = 1
        """)
        cols = [c[0] for c in cur.description]
        rows = [dict(zip(cols, row)) for row in cur.fetchall()]
        return rows
    finally:
        conn.close()

def fetch_latest_alerts(threshold_percent: float = 2.0) -> List[Dict]:
    """
    Compare the latest SensorData with current references and return deviations and status.
    threshold_percent: percent deviation considered as 'Hors tolérance'
    """
    conn = get_conn()
    try:
        cur = conn.cursor()
        # Join current reference values with latest sensor data per sensor (CTE)
        cur.execute(f"""
            WITH Latest AS (
                SELECT *,
                       ROW_NUMBER() OVER (PARTITION BY sensor_name ORDER BY measured_at DESC) AS rn
                FROM dbo.SensorData
            )
            SELECT
                r.sensor_name,
                r.value AS soll_value,
                r.unit  AS soll_unit,
                l.measured_value,
                l.unit  AS measured_unit,
                l.measured_at,
                ROUND(((l.measured_value - r.value) / NULLIF(r.value,0)) * 100, 2) AS deviation_percent,
                CASE WHEN ABS((l.measured_value - r.value) / NULLIF(r.value,0)) * 100 > ? THEN 'Hors tolérance' ELSE 'OK' END AS status
            FROM dbo.vCurrentReferenceValues r
            JOIN Latest l ON r.sensor_name = l.sensor_name AND l.rn = 1
            ORDER BY r.sensor_name
        """, (threshold_percent,))
        cols = [c[0] for c in cur.description]
        rows = [dict(zip(cols, row)) for row in cur.fetchall()]
        return rows
    finally:
        conn.close()

def fetch_ref_by_id(ref_id: int) -> Optional[Dict]:
    """
    Récupère une ligne de dbo.ReferenceValues par id.
    Retourne un dict ou None si non trouvé.
    """
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, sensor_name, value, unit, valid_from, valid_to, created_by, created_at, comment "
            "FROM dbo.ReferenceValues WHERE id = ?",
            (ref_id,)
        )
        row = cur.fetchone()
        if not row:
            return None
        cols = [c[0] for c in cur.description]
        return dict(zip(cols, row))
    finally:
        conn.close()


def update_reference(ref_id: int,
                     sensor_name: str,
                     value: float,
                     unit: Optional[str],
                     valid_from: Optional[str],
                     valid_to: Optional[str],
                     created_by: Optional[str],
                     comment: Optional[str]) -> Dict:
    """
    Met à jour la référence identifiée par ref_id et retourne la ligne mise à jour.
    valid_from/valid_to peuvent être datetime objets (Pydantic) ou chaînes acceptables par SQL Server.
    """
    conn = get_conn()
    try:
        cur = conn.cursor()
        # Vérifier existence
        cur.execute("SELECT COUNT(1) FROM dbo.ReferenceValues WHERE id = ?", (ref_id,))
        if cur.fetchone()[0] == 0:
            raise ValueError("Reference not found")

        # UPDATE
        cur.execute(
            """
            UPDATE dbo.ReferenceValues
            SET sensor_name = ?, value = ?, unit = ?, valid_from = ?, valid_to = ?, created_by = ?, comment = ?
            WHERE id = ?
            """,
            (sensor_name, value, unit, valid_from, valid_to, created_by, comment, ref_id)
        )
        conn.commit()

        # Retourner la ligne mise à jour
        cur.execute(
            "SELECT id, sensor_name, value, unit, valid_from, valid_to, created_by, created_at, comment "
            "FROM dbo.ReferenceValues WHERE id = ?",
            (ref_id,)
        )
        row = cur.fetchone()
        cols = [c[0] for c in cur.description]
        return dict(zip(cols, row))
    finally:
        conn.close()


def fetch_anomalies_current() -> List[Dict]:
    """Lit les anomalies actuelles depuis la vue SQL (AbnormalReadingsView)."""
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT sensor_name, measured_at, measured_value, deviation_percent, status
            FROM AbnormalReadings
        """)
        cols = [c[0].lower() for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


def fetch_anomalies_history() -> List[Dict]:
    """Lit l’historique des anomalies depuis la table DeviationLog."""
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, sensor_name, measured_at, measured_value, deviation_flag
            FROM DeviationLog
            ORDER BY measured_at DESC
        """)
        cols = [c[0].lower() for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


# db.py (append)
from typing import List, Dict, Optional

def fetch_new_anomalies(since_id: int = 0, limit: int = 100) -> List[Dict]:
    """
    Retourne les entrées de DeviationLog avec id > since_id, triées par id asc.
    """
    sql = """
        SELECT id, sensor_name, measured_at, measured_value, deviation_flag, logged_at
        FROM DeviationLog
        WHERE id > ?
        ORDER BY id ASC
    """
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(sql, (since_id,))
        cols = [c[0].lower() for c in cursor.description]
        rows = cursor.fetchall()
        return [dict(zip(cols, row)) for row in rows]


from datetime import datetime

def insert_sensor_data(sensor_name: str, measured_value: float, unit: str | None = None, measured_at: datetime | None = None):
    """
    Insère une ligne dans SensorData. Ne touche pas à la colonne ID (IDENTITY).
    """
    sql = """
    INSERT INTO dbo.SensorData (sensor_name, measured_value, unit, measured_at)
    VALUES (?, ?, ?, ?)
    """
    # measured_at: s'il est None, on met l'heure actuelle
    if measured_at is None:
        measured_at = datetime.utcnow()
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(sql, (sensor_name, float(measured_value), unit, measured_at))
        conn.commit()
        # optionally return new id:
        try:
            cur.execute("SELECT SCOPE_IDENTITY()")
            new_id = cur.fetchone()[0]
            return int(new_id) if new_id is not None else None
        except Exception:
            return None


def fetch_sensor_timeseries(sensor_name: str, since: datetime, limit: int = 500):
    conn = get_conn()
    try:
        cur = conn.cursor()
        sql = """
        SELECT TOP (?) measured_at, measured_value, unit
        FROM dbo.SensorData
        WHERE sensor_name = ?
          AND measured_at >= ?
        ORDER BY measured_at ASC
        """
        cur.execute(sql, (limit, sensor_name, since))
        rows = []
        for r in cur.fetchall():
            rows.append({
                "measured_at": r.measured_at.isoformat() if hasattr(r.measured_at, "isoformat") else str(r.measured_at),
                "measured_value": float(r.measured_value),
                "unit": r.unit
            })
        cur.close()
        return rows
    finally:
        conn.close()
