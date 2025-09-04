from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from app import db, schemas
from fastapi import Path
from fastapi import Query
import asyncio
import json
from fastapi.responses import StreamingResponse
from fastapi import Request
import os
from typing import List
from datetime import datetime, timedelta

app = FastAPI()

app = FastAPI(title='ReferenceValues API')

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get('/refs', response_model=list[schemas.ReferenceOut])
def get_refs():
    rows = db.fetch_current_refs()
    return rows


@app.get('/refs/current')
def get_current_ref(sensor: str | None = None):
    rows = db.fetch_current_refs(sensor)
    if sensor and not rows:
        raise HTTPException(status_code=404, detail='Reference not found')
    return rows[0] if rows else rows


@app.get('/refs/{sensor}/history', response_model=list[schemas.ReferenceOut])
def get_history(sensor: str):
    rows = db.fetch_history(sensor)
    return rows


@app.post('/refs', status_code=201)
def create_ref(ref: schemas.ReferenceIn):
    try:
        db.call_create_reference(ref.sensor_name, ref.value, ref.unit, ref.valid_from, ref.created_by, ref.comment)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "created"}



@app.get('/refs/{ref_id}', response_model=schemas.ReferenceOut)
def get_ref_by_id(ref_id: int = Path(..., description="ID de la référence")):
    row = db.fetch_ref_by_id(ref_id)
    if not row:
        raise HTTPException(status_code=404, detail='Reference not found')
    return row

@app.put('/refs/{ref_id}', response_model=schemas.ReferenceOut)
def update_ref(ref_id: int, ref: schemas.ReferenceIn):
    # vérifier existence
    existing = db.fetch_ref_by_id(ref_id)
    if not existing:
        raise HTTPException(status_code=404, detail='Reference not found')
    try:
        updated = db.update_reference(
            ref_id=ref_id,
            sensor_name=ref.sensor_name,
            value=ref.value,
            unit=ref.unit,
            valid_from=ref.valid_from,
            valid_to=getattr(ref, "valid_to", None),
            created_by=ref.created_by,
            comment=ref.comment
        )
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    return updated



@app.get('/alerts')
def get_alerts(threshold: float = Query(2.0, description="Seuil en pourcent")):
    try:
        rows = db.fetch_latest_alerts(threshold)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return rows

from app.schemas import Anomaly, AnomalyLog

@app.get("/anomalies/current", response_model=list[Anomaly])
def get_current_anomalies():
    try:
        return db.fetch_anomalies_current()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/anomalies/history", response_model=list[AnomalyLog])
def get_anomaly_history():
    try:
        return db.fetch_anomalies_history()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# main.py additions


# broadcaster state
clients = set()  # each client is an asyncio.Queue()

POLL_INTERVAL = float(os.getenv("ANOMALY_POLL_INTERVAL", "2.0"))  # seconds

async def anomaly_poller():
    """
    Background task: poll DeviationLog for new rows and broadcast to connected SSE clients.
    Uses incremental id (last_id) to only fetch new rows.
    """
    await asyncio.sleep(1)  # small startup delay
    last_id = 0
    # initialize last_id to current max id to avoid sending historic rows on startup
    try:
        rows = db.fetch_anomalies_history()  # uses DeviationLog
        if rows:
            last_id = max(r["id"] for r in rows if r.get("id") is not None)
    except Exception:
        last_id = 0

    while True:
        try:
            new = db.fetch_new_anomalies(last_id)
            if new:
                # update last_id and broadcast each row
                for row in new:
                    last_id = max(last_id, row.get("id", last_id))
                    payload = json.dumps(row, default=str)
                    # push to all client queues
                    for q in list(clients):
                        try:
                            q.put_nowait(payload)
                        except asyncio.QueueFull:
                            # skip if a client's queue is full
                            pass
        except Exception as e:
            # log but continue
            import logging
            logging.getLogger("uvicorn.error").exception("Poller error")
        await asyncio.sleep(POLL_INTERVAL)


@app.on_event("startup")
async def startup_event():
    # start background poller
    loop = asyncio.get_event_loop()
    loop.create_task(anomaly_poller())


def sse_event_generator(q: asyncio.Queue):
    """
    Returns an async generator that yields SSE data from queue.
    This will be wrapped by StreamingResponse.
    """
    async def generator():
        try:
            # send a comment to keep connection alive initially
            yield ": connected\n\n"
            while True:
                try:
                    payload = await q.get()
                    # SSE format: data: <json>\n\n
                    yield f"data: {payload}\n\n"
                except asyncio.CancelledError:
                    break
        finally:
            # on disconnect, nothing else
            return
    return generator()


@app.get("/stream/anomalies")
async def stream_anomalies(request: Request):
    """
    SSE endpoint. Clients open an EventSource to this URL to receive new anomalies.
    """
    q: asyncio.Queue = asyncio.Queue(maxsize=64)
    clients.add(q)

    # Remove client on disconnect
    async def cleanup_task():
        clients.discard(q)

    # If client disconnects, StreamingResponse iteration ends; ensure queue removed
    try:
        generator = sse_event_generator(q)
        return StreamingResponse(generator, media_type="text/event-stream")
    finally:
        await cleanup_task()




@app.post("/sensor-data", status_code=201)
def post_sensor_data(payload: schemas.SensorDataIn):
    try:
        new_id = db.insert_sensor_data(
            sensor_name=payload.sensor_name,
            measured_value=payload.measured_value,
            unit=payload.unit,
            measured_at=payload.measured_at
        )
        return {"status": "inserted", "id": new_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))




@app.get("/sensor/{sensor}/timeseries")
def get_sensor_timeseries(sensor: str, range: str = "24h", limit: int = 500):
    """
    range: '1h', '6h', '24h', '7d'
    returns list of {measured_at, measured_value, unit}
    """
    # calcule depuis
    now = datetime.utcnow()
    if range.endswith('h'):
        hours = int(range[:-1])
        since = now - timedelta(hours=hours)
    elif range.endswith('d'):
        days = int(range[:-1])
        since = now - timedelta(days=days)
    else:
        since = now - timedelta(hours=24)

    try:
        rows = db.fetch_sensor_timeseries(sensor, since, limit)
        return rows
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
