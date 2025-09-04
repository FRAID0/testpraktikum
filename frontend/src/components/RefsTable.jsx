import React, { useEffect, useState } from "react";
import { getRefs } from "../services/api";
import RefForm from "./RefForm";
import HistoryModal from "./HistoryModal";

export default function RefsTable() {
  const [refs, setRefs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState(null); // {id, ...}
  const [historySensor, setHistorySensor] = useState(null);

  useEffect(() => {
    load();
  }, []);

async function load() {
  setLoading(true);
  try {
    const data = await getRefs();
    console.log("Données reçues par getRefs:", data); // 👈 check ici
    setRefs(data);
  } finally {
    setLoading(false);
  }
}


  return (
    <div>
      <h2>Références</h2>
      <button onClick={() => setEditing({})}>Nouvelle version</button>
      {loading ? <p>chargement…</p> : (
        <table>
          <thead><tr><th>Capteur</th><th>Valeur</th><th>Valid from</th><th>Actions</th></tr></thead>
          <tbody>
            {refs.map(r => (
              <tr key={r.id}>
                <td>{r.sensor_name}</td>
                <td>{r.value} {r.unit}</td>
                <td>{new Date(r.valid_from).toLocaleString()}</td>
                <td>
                  <button onClick={() => setHistorySensor(r.sensor_name)}>History</button>
                  <button onClick={() => setEditing(r)}>Edit</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {editing !== null && (
        <RefForm initial={editing} onDone={() => { setEditing(null); load(); }} onCancel={() => setEditing(null)} />
      )}
      {historySensor && (
        <HistoryModal sensor={historySensor} onClose={() => setHistorySensor(null)} />
      )}
    </div>
  );
}
