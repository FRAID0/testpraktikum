import React, { useState } from 'react'
import { createRef } from '../services/api'

export default function NewRefModal({ onClose }){
  const [sensor, setSensor] = useState('')
  const [value, setValue] = useState('')
  const [unit, setUnit] = useState('')
  const [err, setErr] = useState(null)

  const submit = async ()=>{
    setErr(null)
    try{
      await createRef({ sensor_name: sensor, value: parseFloat(value), unit, created_by: 'web.user' })
      onClose()
      window.location.reload()
    }catch(e){ setErr(e?.response?.data?.detail || e.message) }
  }

  return (
    <div className="fixed inset-0 flex items-center justify-center bg-black bg-opacity-30">
      <div className="bg-white p-4 rounded shadow w-96">
        <h3 className="font-semibold mb-2">Nouvelle référence</h3>
        {err && <div className="text-red-600 mb-2">{err}</div>}
        <div className="mb-2"><input placeholder="Capteur" className="w-full border p-1" value={sensor} onChange={e=>setSensor(e.target.value)} /></div>
        <div className="mb-2"><input placeholder="Valeur" className="w-full border p-1" value={value} onChange={e=>setValue(e.target.value)} /></div>
        <div className="mb-2"><input placeholder="Unité" className="w-full border p-1" value={unit} onChange={e=>setUnit(e.target.value)} /></div>
        <div className="flex justify-end gap-2">
          <button onClick={onClose} className="px-3 py-1 border rounded">Annuler</button>
          <button onClick={submit} className="px-3 py-1 bg-indigo-600 text-white rounded">Créer</button>
        </div>
      </div>
    </div>
  )
}