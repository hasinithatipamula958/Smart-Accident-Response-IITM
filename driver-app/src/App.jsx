import { useState } from 'react'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

export default function App() {
  const [latitude, setLatitude] = useState('13.0620')
  const [longitude, setLongitude] = useState('80.2510')
  const [speed, setSpeed] = useState('78')
  const [status, setStatus] = useState('')
  const [incidentId, setIncidentId] = useState('')
  const [submitting, setSubmitting] = useState(false)

  async function reportIncident(e) {
    e.preventDefault()
    setSubmitting(true)
    setStatus('Sending emergency alert...')

    try {
      const res = await fetch(`${API_URL}/incidents`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          latitude: Number(latitude),
          longitude: Number(longitude),
          speed: Number(speed),
          description: 'Reported from driver-app prototype',
        }),
      })
      const data = await res.json()

      if (!res.ok) {
        setStatus(`Error: ${data.detail || res.status}`)
        return
      }

      setIncidentId(data.incident_id)
      setStatus(`Incident created (${data.status})`)
    } catch (err) {
      setStatus(`Network error: ${err.message}`)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="page">
      <section className="card">
        <span className="badge">SOS Prototype</span>
        <h1>Driver Crash Alert</h1>
        <p className="subtitle">
          Simulate an accident alert with GPS coordinates and vehicle speed.
        </p>

        <form onSubmit={reportIncident}>
          <label>
            Latitude
            <input
              type="number"
              step="any"
              value={latitude}
              onChange={(e) => setLatitude(e.target.value)}
              required
            />
          </label>

          <label>
            Longitude
            <input
              type="number"
              step="any"
              value={longitude}
              onChange={(e) => setLongitude(e.target.value)}
              required
            />
          </label>

          <label>
            Speed (km/h)
            <input
              type="number"
              step="any"
              value={speed}
              onChange={(e) => setSpeed(e.target.value)}
            />
          </label>

          <button type="submit" disabled={submitting}>
            {submitting ? 'Sending Alert...' : 'Trigger Emergency Alert'}
          </button>
        </form>

        {(status || incidentId) && (
          <div className="status-box">
            {status && <div><strong>Status:</strong> {status}</div>}
            {incidentId && <div><strong>Incident ID:</strong> {incidentId}</div>}
          </div>
        )}
      </section>
    </main>
  )
}
