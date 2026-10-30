import { useState } from 'react'

// Props are inputs passed to a component. TypeScript checks their types.
type CounterProps = {
  initialCount?: number
}

export default function Counter({ initialCount = 0 }: CounterProps) {
  // State remembers a value and updates the screen when that value changes.
  const [count, setCount] = useState(initialCount)

  return (
    <section className="card" aria-labelledby="counter-heading">
      <h2 id="counter-heading">Try a little interaction</h2>
      <p>This component demonstrates typed props, state, and button events.</p>
      <p className="count" aria-live="polite" aria-atomic="true">Count: {count}</p>
      <div className="actions">
        <button type="button" onClick={() => setCount((current) => current + 1)}>
          Add one
        </button>
        <button className="secondary" type="button" onClick={() => setCount(initialCount)}>
          Reset
        </button>
      </div>
    </section>
  )
}
