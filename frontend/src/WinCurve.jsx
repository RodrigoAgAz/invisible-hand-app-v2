// P(win) against the unit-price bid, drawn as inline SVG. points = [{ bid, p_win }] from /api/winprob.
const W = 520, H = 260, L = 50, R = 10, T = 10, B = 40

export default function WinCurve({ points, bid }) {
  const lo = points[0].bid
  const hi = Math.max(points[points.length - 1].bid, bid ?? 0)
  const x = (b) => L + ((b - lo) / (hi - lo)) * (W - L - R)
  const y = (p) => T + (1 - p) * (H - T - B)
  const path = points.map((p, i) => `${i ? 'L' : 'M'}${x(p.bid)},${y(p.p_win)}`).join(' ')
  return (
    <svg width={W} height={H} role="img" aria-label="Chance to win at each bid">
      <line x1={L} y1={y(0)} x2={W - R} y2={y(0)} stroke="black" />
      <line x1={L} y1={y(0)} x2={L} y2={y(1)} stroke="black" />
      {[0, 0.5, 1].map((p) => (
        <text key={p} x={L - 6} y={y(p) + 4} textAnchor="end" fontSize="12">{p * 100}%</text>
      ))}
      <text x={L} y={H - 22} fontSize="12">${lo.toFixed(2)}</text>
      <text x={W - R} y={H - 22} fontSize="12" textAnchor="end">${hi.toFixed(2)}</text>
      <text x={(L + W) / 2} y={H - 5} fontSize="12" textAnchor="middle">your bid per unit</text>
      <path d={path} fill="none" stroke="blue" strokeWidth="2" />
      {bid != null && (
        <>
          <line x1={x(bid)} y1={y(0)} x2={x(bid)} y2={y(1)} stroke="green" strokeDasharray="4" />
          <text x={x(bid) + 4} y={y(1) + 12} fontSize="12" fill="green">recommended ${bid.toFixed(2)}</text>
        </>
      )}
    </svg>
  )
}
