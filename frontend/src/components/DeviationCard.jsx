import React from 'react';

export default function DeviationCard({ item, threshold = 2 }) {
  if (!item) return null;

  // tolérances sur les noms de champs (selon ce que renvoie la view / le log)
  const dev = item.deviation_percent ?? item.deviation ?? item.deviationPercent ?? null;
  const measured = item.measured_value ?? item.measuredValue ?? item.measured ?? item.value ?? '—';
  const reference = item.reference_value ?? item.soll_value ?? item.value_ref ?? item.value ?? '—';
  const unit = item.soll_unit ?? item.measured_unit ?? item.unit ?? '';
  const measuredAt = item.measured_at ?? item.measuredAt ?? item.timestamp ?? null;

  const status = item.status ?? (dev !== null ? (Math.abs(Number(dev)) > threshold ? '⚠ Hors tolérance' : '✅ OK') : 'Inconnu');
  const color = String(status).toLowerCase().includes('hors') ? 'crimson' : 'green';

  return (
    <div style={{ border: '1px solid #eee', padding: 12, borderRadius: 8, marginBottom: 10, boxShadow: '0 1px 2px rgba(0,0,0,0.03)' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12 }}>
        <div>
          <div style={{ fontWeight: 700, fontSize: 16 }}>{item.sensor_name ?? item.sensor ?? '—'}</div>
          <div style={{ fontSize: 13, color: '#666', marginTop: 4 }}>
            Réf: {reference} {unit} • Mesuré: {measured} {unit}
          </div>
          {measuredAt && (
            <div style={{ fontSize: 12, color: '#999', marginTop: 6 }}>
              {new Date(measuredAt).toLocaleString()}
            </div>
          )}
        </div>

        <div style={{ textAlign: 'right', minWidth: 110 }}>
          <div style={{ color, fontWeight: 800, fontSize: 18 }}>
            {dev !== null ? `${Number(dev).toFixed(2)} %` : '—'}
          </div>
          <div style={{ fontSize: 12, color: '#444', marginTop: 6 }}>{status}</div>
        </div>
      </div>
    </div>
  );
}
