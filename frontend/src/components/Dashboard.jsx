import React, { useEffect, useMemo, useState } from "react";
import API, { getRefs as getRefsHelper } from "../services/api"; // utilise ton service axios
import "./Dashboard.css";

/* Chart.js + react-chartjs-2 */
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler,
} from "chart.js";
import { Line } from "react-chartjs-2";
ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend, Filler);

/* ---------- small fetch helper (no react-query) ---------- */
function useFetch(fn, deps = [], opts = {}) {
  const [data, setData] = useState(opts.initial ?? null);
  const [loading, setLoading] = useState(Boolean(opts.initial === undefined));
  const [error, setError] = useState(null);

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        setLoading(true);
        const res = await fn();
        if (!alive) return;
        setData(res);
      } catch (e) {
        if (!alive) return;
        setError(e);
      } finally {
        if (!alive) return;
        setLoading(false);
      }
    })();
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  return { data, loading, error, reload: async () => { try { setLoading(true); const r = await fn(); setData(r); } finally { setLoading(false); } } };
}

/* ---------- small utils ---------- */
const fmtDate = s => {
  try { return new Date(s).toLocaleString(); } catch { return s ?? "-"; }
};
const fmtShort = s => {
  try { return new Date(s).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }); } catch { return s ?? "-"; }
};

/* ---------- UI helpers ---------- */
function KPI({ title, value, hint, colorClass = "" }) {
  return (
    <div className="kpi">
      <div className="kpi-title">{title}</div>
      <div className={`kpi-value ${colorClass}`}>{value}</div>
      {hint && <div className="kpi-hint">{hint}</div>}
    </div>
  );
}
function StatusBadge({ status, deviation }) {
  const dev = Number(deviation) || 0;
  if ((status || "").toLowerCase().includes("hors") || dev > 5) {
    return <span className="badge badge-danger">⚠ Critique</span>;
  }
  if (dev > 2) return <span className="badge badge-warn">⚡ Attention</span>;
  return <span className="badge badge-ok">✓ Normal</span>;
}

/* ---------- Dashboard component ---------- */
export default function Dashboard() {
  const [selectedSensor, setSelectedSensor] = useState(null);
  const [timeRange, setTimeRange] = useState("24h");
  const [manualRefreshFlag, setManualRefreshFlag] = useState(0);

  // fetch refs
  const refsFetch = useFetch(async () => {
    const res = await API.get("/refs");
    return res?.data ?? [];
  }, [manualRefreshFlag], { initial: [] });

  // fetch anomalies (current)
  const anomFetch = useFetch(async () => {
    const res = await API.get("/anomalies/current");
    return res?.data ?? [];
  }, [manualRefreshFlag], { initial: [] });

  // fetch timeseries for selected sensor
  const seriesFetch = useFetch(async () => {
    if (!selectedSensor) return [];
    const res = await API.get(`/sensor/${encodeURIComponent(selectedSensor)}/timeseries?range=${timeRange}`);
    return res?.data ?? [];
  }, [selectedSensor, timeRange, manualRefreshFlag], { initial: null });

  // Normalize anomalies into array
  const anomalies = Array.isArray(anomFetch.data) ? anomFetch.data : [];

  // Group anomalies by sensor
  const grouped = useMemo(() => {
    const map = {};
    for (const a of anomalies || []) {
      const name = a.sensor_name ?? a.sensor ?? a.sensorId ?? "unknown";
      map[name] = map[name] || [];
      map[name].push(a);
    }
    return Object.keys(map).map(name => {
      const arr = map[name].slice().sort((x,y) => new Date(y.measured_at ?? y.timestamp) - new Date(x.measured_at ?? x.timestamp));
      return { sensor: name, latest: arr[0], count: arr.length, all: arr };
    }).sort((a,b) => new Date(b.latest.measured_at ?? b.latest.timestamp) - new Date(a.latest.measured_at ?? a.latest.timestamp));
  }, [anomalies]);

  // KPIs
  const kpis = useMemo(() => {
    const totalSensors = (refsFetch.data?.length) || 0;
    const active = anomalies?.length || 0;
    const avg = anomalies && anomalies.length ? (anomalies.reduce((s,a)=>s+(Number(a.deviation_percent)||0),0)/anomalies.length).toFixed(2) : "-";
    const last = anomalies && anomalies.length ? fmtDate(anomalies[0].measured_at ?? anomalies[0].timestamp) : "-";
    return { totalSensors, active, avg, last };
  }, [refsFetch.data, anomalies]);

  // Chart data using chart.js if series available
  const chartData = useMemo(() => {
    if (!seriesFetch.data || !Array.isArray(seriesFetch.data) || seriesFetch.data.length === 0) return null;
    const labels = seriesFetch.data.map(p => fmtShort(p.measured_at ?? p.timestamp));
    const data = seriesFetch.data.map(p => p.measured_value ?? p.value ?? 0);
    return {
      labels,
      datasets: [{
        label: selectedSensor,
        data,
        fill: true,
        tension: 0.3,
        backgroundColor: "rgba(79,70,229,0.06)",
        borderColor: "rgba(79,70,229,1)",
        pointRadius: 2
      }]
    };
  }, [seriesFetch.data, selectedSensor]);

  const refreshAll = async () => {
    // quick way: bump flag to re-trigger fetch hooks (they depend on manualRefreshFlag)
    setManualRefreshFlag(x => x + 1);
  };

  return (
    <div className="dashboard-root">
      <header className="topbar">
        <div className="brand">
          <h1>IIoT Monitoring</h1>
          <p className="subtitle">Références & anomalies — suivi temps réel</p>
        </div>
        <div className="actions">
          <button className="btn-primary" onClick={refreshAll}>Rafraîchir</button>
        </div>
      </header>

      <main className="layout">
        <section className="kpis">
          <KPI title="Capteurs (total)" value={kpis.totalSensors} />
          <KPI title="Anomalies actives" value={kpis.active} colorClass="text-danger" />
          <KPI title="Déviation moyenne (%)" value={kpis.avg} />
          <KPI title="Dernier évènement" value={kpis.last} />
        </section>

        <section className="content-grid">
          <aside className="panel left">
            <div className="panel-head">
              <h3>Anomalies par capteur</h3>
              <div className="small-muted">{grouped.length} capteur(s)</div>
            </div>

            <div className="list">
              {anomFetch.loading ? (
                <div className="placeholder">Chargement …</div>
              ) : grouped.length === 0 ? (
                <div className="placeholder">Aucune anomalie détectée</div>
              ) : (
                grouped.map((g, idx) => {
                  const latest = g.latest;
                  const dev = latest.deviation_percent ?? latest.deviation ?? latest.deviationPercent ?? "-";
                  return (
                    <div
                      key={`${g.sensor}-${idx}`}
                      className={`anomaly-row ${selectedSensor === g.sensor ? "selected" : ""}`}
                      onClick={() => setSelectedSensor(g.sensor)}
                    >
                      <div className="anomaly-left">
                        <div className="sensor-name">{g.sensor}</div>
                        <div className="meta">{latest.measured_value ?? latest.value} {latest.measured_unit ?? latest.unit}</div>
                      </div>
                      <div className="anomaly-right">
                        <div className={`dev ${Number(dev) > 5 ? "bad" : Number(dev) > 2 ? "warn" : "ok"}`}>
                          {String(dev) === "undefined" ? "-" : `${Number(dev).toFixed?.(2) ?? dev}%`}
                        </div>
                        <StatusBadge status={latest.status} deviation={dev} />
                        <div className="time">{fmtDate(latest.measured_at ?? latest.timestamp)}</div>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </aside>

          <section className="panel right">
            <div className="panel-head between">
              <div>
                <h3>Évolution temporelle</h3>
                <div className="small-muted">{selectedSensor ? `Capteur: ${selectedSensor}` : "Sélectionne un capteur à gauche"}</div>
              </div>

              <div className="controls">
                <select value={timeRange} onChange={e => setTimeRange(e.target.value)} className="select">
                  <option value="1h">1h</option>
                  <option value="6h">6h</option>
                  <option value="24h">24h</option>
                  <option value="7d">7d</option>
                </select>
              </div>
            </div>

            <div className="chart-area">
              {seriesFetch.loading ? (
                <div className="placeholder">Chargement des séries…</div>
              ) : chartData ? (
                <Line data={chartData}
                      options={{
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                          legend: { display: false },
                          tooltip: { mode: "index", intersect: false }
                        },
                        scales: {
                          x: { ticks: { maxRotation: 0, autoSkip: true } },
                          y: { beginAtZero: false }
                        }
                      }}
                />
              ) : (
                <div className="placeholder">Sélectionne un capteur pour afficher sa série</div>
              )}
            </div>
          </section>
        </section>
      </main>
    </div>
  );
}
