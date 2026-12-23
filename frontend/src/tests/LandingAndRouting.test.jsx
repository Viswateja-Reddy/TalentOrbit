import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import App from '../App.jsx'
import { AuthProvider } from '../context/AuthContext.jsx'
import { ThemeProvider } from '../context/ThemeContext.jsx'

function renderAt(path) {
  return render(
    <ThemeProvider>
      <AuthProvider>
        <MemoryRouter initialEntries={[path]}>
          <App />
        </MemoryRouter>
      </AuthProvider>
    </ThemeProvider>,
  )
}

describe('Public pages and routing', () => {
  it('renders original Landing page and FAQ accordion', async () => {
    const user = userEvent.setup()
    renderAt('/')

    expect(screen.getByRole('heading', { name: /Know your skills/i })).toBeInTheDocument()
    expect(screen.getAllByText(/Coming soon/i).length).toBeGreaterThan(0)
    expect(screen.getByRole('heading', { name: /Meet your Career Twin/i })).toBeInTheDocument()

    const secondFaq = screen.getByRole('button', { name: /Who can use TalentOrbit/i })
    await user.click(secondFaq)
    expect(screen.getByText(/internships or placements/i)).toBeInTheDocument()
  })

  it('redirects unauthenticated users from /dashboard to /login', async () => {
    renderAt('/dashboard')
    expect(await screen.findByRole('heading', { name: /^Welcome back$/i })).toBeInTheDocument()
  })

  it('renders custom 404 page for unknown routes', () => {
    renderAt('/non-existent-route')
    expect(screen.getByText('404')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /Page not found/i })).toBeInTheDocument()
  })
})
