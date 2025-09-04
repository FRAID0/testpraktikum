import React, { useEffect, useState, useRef } from 'react';
import DeviationCard from './DeviationCard';

export default function DeviationsList({ threshold = 2, useSSE = true }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const eventSourceRef = useRef(null);

  const base = import.meta.env.VITE_API_URL ?? '';
  const currentUrl = `${base}/anomalies/current`;
  const sseUrl = `${base}/stream/anomalies`;

  // load initial snapshot
  async function loadInitial() {
    setLoading(true);
    try {
      const res = await fetch(currentUrl, { cache: 'no-store' });
      if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
      const data = await res.json();
      setItems(Array.isArray(data) ? data : []);
    } catch (e) {
      setError(e.message);
      setItems([]);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadInitial();

    if (!useSSE || typeof EventSource === 'undefined') {
      // browser doesn't support EventSource or user disabled SSE
      return;
    }

    const es = new EventSource(sseUrl);
    eventSourceRef.current = es;

    es.onopen = () => {
      // connection opened
      console.debug('SSE connected');
    };

    es.onerror = (err) => {
      console.warn('SSE error', err);
      // if connection closed, EventSource will try to reconnect automatically.
    };

    es.onmessage = (ev) => {
      try {
        const row = JSON.parse(ev.data);
        // append / prepend the new anomaly: put newest first
        setItems(prev => {
          // avoid duplicates by id if present
          const id = row.id ?? null;
          if (id && prev.some(p => p.id === id)) return prev;
          return [row, ...prev];
        });
      } catch (e) {
        console.error('Invalid SSE data', e);
      }
    };

    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
        eventSourceRef.current = null;
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sseUrl]);

  return (
    <div>
      <h2 className="text-xl font-bold mb-2">Déviations (Live)</h2>
      <div style={{ marginBottom: 12, color: '#333' }}>Seuil : {threshold}%</div>
      {error && <div style={{ color: 'crimson' }}>Erreur : {error}</div>}
      {loading && <div>Chargement…</div>}
      <div style={{ marginTop: 8 }}>
        {items.map(it => (
          <DeviationCard key={it.id ?? `${it.sensor_name}-${it.measured_at}`} item={it} threshold={threshold} />
        ))}
      </div>
    </div>
  );
}
