import React, { useState, useEffect } from 'react';
import { createRef, updateRef } from '../services/api';

export default function RefForm({ initial = null, onDone, onCancel }) {
  const [form, setForm] = useState({
    sensor_name: '',
    value: '',
    unit: '',
    valid_from: '',
    valid_to: '',
    created_by: 'me',
    comment: '',
  });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (initial) {
      setForm({
        sensor_name: initial.sensor_name || '',
        value: initial.value ?? '',
        unit: initial.unit || '',
        valid_from: initial.valid_from ? new Date(initial.valid_from).toISOString().slice(0,16) : '',
        valid_to: initial.valid_to ? new Date(initial.valid_to).toISOString().slice(0,16) : '',
        created_by: initial.created_by || 'me',
        comment: initial.comment || '',
      });
    }
  }, [initial]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    // basic validation
    if (!form.sensor_name || form.value === '') return alert('Sensor name & value required');

    const payload = {
      sensor_name: form.sensor_name,
      value: parseFloat(form.value),
      unit: form.unit || undefined,
      valid_from: form.valid_from ? new Date(form.valid_from).toISOString() : undefined,
      valid_to: form.valid_to ? new Date(form.valid_to).toISOString() : undefined,
      created_by: form.created_by,
      comment: form.comment,
    };

    try {
      setSaving(true);
      if (initial && initial.id) {
        await updateRef(initial.id, payload);
      } else {
        await createRef(payload);
      }
      onDone?.();
    } catch (err) {
      console.error(err);
      alert('Erreur: ' + (err.response?.data || err.message));
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={handleSubmit}>
      {/* inputs... */}
      <input value={form.sensor_name} onChange={e => setForm({...form, sensor_name: e.target.value})} />
      <input type="number" value={form.value} onChange={e => setForm({...form, value: e.target.value})} />
      {/* valid_from / valid_to as datetime-local */}
      <button type="submit" disabled={saving}>{saving ? 'Saving...' : 'Save'}</button>
    </form>
  );
}
