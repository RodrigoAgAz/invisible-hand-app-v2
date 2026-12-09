import { useState } from 'react'
import WinCurve from './WinCurve.jsx'

const fmt = (v) =>
  '$' + Number(v).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const pct = (v) => Math.round(v * 100) + '%'

// One DIBBS line -> POST /api/predict (recommendation) and GET /api/winprob (curve).
export default function BidForm() {
  // null before the first submit, then { ok, data, curve } from the backend.
  const [result, setResult] = useState(null)

  async function handleSubmit(e) {
    e.preventDefault()
    const f = e.currentTarget
    const body = {
      nsn: f.nsn.value,
      quantity: f.quantity.value,
      landed_cost: f.landed_cost.value,
      can_supply_approved_source: f.can_supply.checked,
    }
    const r = await fetch('/api/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
    const data = await r.json()
    let curve = null
    if (r.ok) {
      const q = new URLSearchParams({ nsn: body.nsn, quantity: body.quantity })
      const w = await fetch('/api/winprob?' + q)
      if (w.ok) curve = (await w.json()).points
    }
    setResult({ ok: r.ok, data, curve })
  }

  return (
    <>
      <form id="line" onSubmit={handleSubmit}>
        <p><label>NSN (13 digits) <input name="nsn" defaultValue="2530-01-470-5919" required /></label></p>
        <p><label>Quantity on this solicitation <input name="quantity" type="number" step="1" min="1" defaultValue="10" required /></label></p>
        <p><label>Your landed cost per unit ($) <input name="landed_cost" type="number" step="0.01" min="0.01" defaultValue="300" required /></label></p>
        <p><label><input name="can_supply" type="checkbox" /> I can supply a listed approved source's part (needed when the RFQ is approved-source-only)</label></p>
        <button type="submit" style={{ backgroundColor: 'green', color: 'white' }}>Get bid recommendation</button>
      </form>
      <div id="result" aria-live="polite">
        {result && (result.ok ? <Recommendation d={result.data} curve={result.curve} /> : <p>{result.data.error}</p>)}
      </div>
    </>
  )
}

function Recommendation({ d, curve }) {
  return (
    <>
      <p>Predicted winning unit price: <b>{fmt(d.predicted_price)}</b> (80% range {fmt(d.range_80[0])} to {fmt(d.range_80[1])})</p>
      <p>
        Decision: <b>{d.decision}</b>
        {d.decision === 'BID'
          ? ` at ${fmt(d.recommended_bid)} per unit: ${pct(d.p_win)} chance to win, expected profit ${fmt(d.expected_profit_per_unit)} per unit (${fmt(d.expected_profit_line)} for the line)`
          : ` (${d.reason})`}
      </p>
      <p>Last award: {fmt(d.last_award_price)} on {d.last_award_date}; {d.prior_awards} earlier awards for this NSN.
        Part type: <b>{d.part_type}</b> (how much its price has moved | how old the last award is | this order vs the last one).
        Approved source only (latest RFQ): {d.approved_source_only === null ? 'no RFQ on file' : d.approved_source_only ? 'yes' : 'no'}.</p>
      {curve && <WinCurve points={curve} bid={d.recommended_bid} />}
      <h2 style={{ color: 'blue' }}>Last 5 awards</h2>
      <table border="1">
        <thead><tr><th>Date</th><th>Unit price</th><th>Quantity</th><th>Contract</th></tr></thead>
        <tbody>
          {d.last_5_awards.map((a) => (
            <tr key={a.date + a.contract + a.unit_price}>
              <td>{a.date}</td><td>{fmt(a.unit_price)}</td><td>{a.quantity}</td><td>{a.contract}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  )
}
