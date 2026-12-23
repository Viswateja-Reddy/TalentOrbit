import { Component } from 'react'
import Button from './Button.jsx'

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false }
  }

  static getDerivedStateFromError() {
    return { hasError: true }
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-screen flex-col items-center justify-center bg-[var(--to-bg)] px-4 text-center">
          <div className="max-w-md rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-8 shadow-sm">
            <h1 className="font-heading text-xl font-bold text-[var(--to-text)]">
              Something went wrong
            </h1>
            <p className="mt-2 text-sm text-[var(--to-text-muted)]">
              An unexpected error interrupted this view. Reloading the page usually resolves it.
            </p>
            <div className="mt-6">
              <Button onClick={() => window.location.reload()}>Reload page</Button>
            </div>
          </div>
        </div>
      )
    }

    return this.props.children
  }
}
