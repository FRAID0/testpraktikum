import React, { useState, useEffect } from 'react'
import { getCurrentRefs } from '../services/api'

export default function References(){
  const [refs, setRefs] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(()=>{
    setLoading(true)
    getCurrentRefs().then(r=>{
      setRefs(r.data)
      setLoading(false)
    }).catch(e=>{setLoading(false)})
  },[])

  if(loading) return <div>Chargement...</div>
  return (
    <div>
      <table className="min-w-full text-left border">
        <thead className="text-sm text-gray-600">
          <tr>
            <th className="p-2">Capteur</th>
            <th className="p-2">Valeur</th>
            <th className="p-2">Valid from</th>
            <th className="p-2">Action</th>
          </tr>
        </thead>
        <tbody>
          {refs.map(r=> (
            <tr key={r.id} className="border-t">
              <td className="p-2">{r.sensor_name}</td>
              <td className="p-2">{r.value} {r.unit || ''}</td>
              <td className="p-2">{new Date(r.valid_from).toLocaleString()}</td>
              <td className="p-2"><button className="px-2 py-1 border">History</button></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}