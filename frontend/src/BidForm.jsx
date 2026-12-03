import { useState } from 'react'

const fmt = (v) =>
  '$' + Number(v).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })

// One DIBBS line -> POST /api/predict -> predicted winning unit price and bid / no-bid decision.
export default function BidForm() {
  // null before the first submit, then { ok, data } from /api/predict.
  const [result, setResult] = useState(null)

  async function handleSubmit(e) {
    e.preventDefault()
    const f = e.currentTarget
    const body = {
      last_price: f.last_price.value,
      quantity: f.quantity.value,
      landed_cost: f.landed_cost.value,
      n_approved_sources: f.n_approved_sources.value,
      approved_source_only: f.approved_source_only.checked,
    }
    const r = await fetch('/api/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
    const d = await r.json()
    setResult({ ok: r.ok, data: d })
  }

  return (
    <>
      <form id="line" onSubmit={handleSubmit}>
        <p><label>Last award unit price for this NSN ($) <input name="last_price" type="number" step="0.01" min="0.01" defaultValue="1250" required /></label></p>
        <p><label>Quantity on this solicitation <input name="quantity" type="number" step="1" min="1" defaultValue="10" required /></label></p>
        <p><label>Number of approved sources <input name="n_approved_sources" type="number" step="1" min="0" defaultValue="2" /></label></p>
        <p><label><input name="approved_source_only" type="checkbox" /> Approved source only</label></p>
        <p><label>Your landed cost per unit ($) <input name="landed_cost" type="number" step="0.01" min="0" defaultValue="1000" required /></label></p>
        <button type="submit" style={{ backgroundColor: 'green', color: 'white' }}>Get bid recommendation</button>
      </form>
      <div id="result" aria-live="polite">
        {result && (result.ok ? <Recommendation d={result.data} /> : result.data.error)}
      </div>
    </>
  )
}

function Recommendation({ d }) {
  return (
    <>
      <p>Predicted winning unit price: <b>{fmt(d.predicted_price)}</b></p>
      <p>
        Decision: <b>{d.decision}</b>
        {d.decision === 'BID'
          ? ` at ${fmt(d.recommended_bid)} per unit (${fmt(d.margin_per_unit)} margin per unit)`
          : ` (a bid 3% under the predicted price would fall below your floor of ${fmt(d.floor)})`}
      </p>
    </>
  )
}
