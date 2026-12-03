import BidForm from './BidForm.jsx'
import DatabaseSample from './DatabaseSample.jsx'

export default function App() {
  return (
    <>
      <h1 style={{ color: 'blue' }}>The Invisible Hand: bid recommendation (v1 model)</h1>
      <BidForm />
      <h2 style={{ color: "blue" }}>Database sample</h2>
      <DatabaseSample />
    </>
  )
}
