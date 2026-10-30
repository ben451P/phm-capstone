import Counter from './components/Counter'

export default function App() {
  return (
    <main className="container">
      <header>
        <p className="eyebrow">CAPSTONE PHM</p>
        <h1>Your frontend starts here.</h1>
        <p className="intro">
          Built with React and TypeScript. Start small, try an idea, and make it yours.
        </p>
      </header>

      <section className="card" aria-labelledby="getting-started">
        <h2 id="getting-started">Make your first change</h2>
        <p>
          Open <code>src/App.tsx</code>, change the heading above, and save.
          Your browser will update automatically while the development server is running.
        </p>
      </section>

      <Counter initialCount={0} />

      <footer>Need help? Follow the step-by-step guide in README.md.</footer>
    </main>
  )
}
