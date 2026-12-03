import { useEffect, useState } from 'react'

// GET /api/sample -> three rows from the companies table, or a message saying why not.
export default function DatabaseSample() {
  // { loading } until the request finishes, then { message } or { rows }.
  const [state, setState] = useState({ loading: true })

  useEffect(() => {
    let ignore = false
    async function loadSample() {
      let next
      try {
        const r = await fetch('/api/sample')
        const d = await r.json()
        if (d.error) next = { message: d.error }
        else if (!d.rows.length) next = { message: 'No company records found.' }
        else next = { rows: d.rows }
      } catch {
        next = { message: 'Could not reach the backend.' }
      }
      if (!ignore) setState(next)
    }
    loadSample()
    return () => {
      ignore = true
    }
  }, [])

  return (
    <div id="sample">
      {state.loading ? (
        <p>Loading…</p>
      ) : state.message ? (
        state.message
      ) : (
        <table border="1">
          <thead><tr><th>CAGE code</th><th>Company</th><th>State</th></tr></thead>
          <tbody>
            {state.rows.map((row) => (
              <tr key={row.cage_code}>
                <td>{row.cage_code}</td>
                <td>{row.name}</td>
                <td>{row.state}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}
