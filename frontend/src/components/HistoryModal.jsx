import React, { useEffect, useState } from "react";
import { getHistory } from "../services/api";

export default function HistoryModal({ sensor, onClose }) {
  const [rows, setRows] = useState([]);
  useEffect(() => {
    getHistory(sensor).then(setRows);
  }, [sensor]);

  return (
    <div className="modal">
      <h3>Historique — {sensor}</h3>
      <button onClick={onClose}>Close</button>
      <table>
        <thead><tr><th>id</th><th>value</th><th>valid_from</th><th>valid_to</th><th>created_at</th></tr></thead>
        <tbody>
          {rows.map(r => (
            <tr key={r.id}>
              <td>{r.id}</td>
              <td>{r.value} {r.unit}</td>
              <td>{new Date(r.valid_from).toLocaleString()}</td>
              <td>{r.valid_to ? new Date(r.valid_to).toLocaleString() : "-"}</td>
              <td>{new Date(r.created_at).toLocaleString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
