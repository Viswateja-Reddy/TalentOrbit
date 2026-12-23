import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import SystemStatus from '../pages/SystemStatus.jsx'
import api from '../services/api.js'

vi.mock('../services/api.js', () => ({
  API_BASE_URL: 'http://127.0.0.1:8000',
  default: {
    get: vi.fn(),
  },
}))

function renderStatus() {
  return render(
    <MemoryRouter initialEntries={['/status']}>
      <SystemStatus />
    </MemoryRouter>,
  )
}

describe('SystemStatus page', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('renders TalentOrbit branding and loading state initially', () => {
    api.get.mockReturnValue(new Promise(() => {}))

    renderStatus()

    expect(
      screen.getByRole('heading', { name: /TalentOrbit/i }),
    ).toBeInTheDocument()
    expect(
      screen.getByText(/Personalized Growth & Career Intelligence/i),
    ).toBeInTheDocument()
    expect(
      screen.getByText(/Phase 1 — System Initialization/i),
    ).toBeInTheDocument()
    expect(
      screen.getByText(/Checking backend health endpoint/i),
    ).toBeInTheDocument()
  })

  it('displays connected status and version on successful health response', async () => {
    api.get.mockResolvedValueOnce({
      data: {
        status: 'healthy',
        service: 'TalentOrbit Backend',
        version: '1.0.0',
      },
    })

    renderStatus()

    await waitFor(() => {
      expect(
        screen.getByText(/Connected to TalentOrbit Backend/i),
      ).toBeInTheDocument()
    })

    expect(screen.getByText('Healthy')).toBeInTheDocument()
    expect(screen.getByText('v1.0.0')).toBeInTheDocument()
    expect(api.get).toHaveBeenCalledTimes(1)
    expect(api.get).toHaveBeenCalledWith(
      '/health',
      expect.objectContaining({ signal: expect.any(AbortSignal) }),
    )
  })

  it('displays disconnected status when backend request fails', async () => {
    api.get.mockRejectedValueOnce(
      new Error('Unable to reach the backend server.'),
    )

    renderStatus()

    await waitFor(() => {
      expect(screen.getByRole('alert')).toBeInTheDocument()
    })

    expect(screen.getByText(/Backend Disconnected/i)).toBeInTheDocument()
    expect(
      screen.getByText(/Unable to reach the backend server/i),
    ).toBeInTheDocument()
    expect(screen.getByText('Disconnected')).toBeInTheDocument()
  })

  it('retries connection when Retry Connection button is clicked', async () => {
    const user = userEvent.setup()

    api.get
      .mockRejectedValueOnce(new Error('Network offline'))
      .mockResolvedValueOnce({
        data: {
          status: 'healthy',
          service: 'TalentOrbit Backend',
          version: '1.0.0',
        },
      })

    renderStatus()

    await waitFor(() => {
      expect(screen.getByText(/Backend Disconnected/i)).toBeInTheDocument()
    })

    const retryButton = screen.getByRole('button', {
      name: /Retry Connection/i,
    })
    await user.click(retryButton)

    await waitFor(() => {
      expect(
        screen.getByText(/Connected to TalentOrbit Backend/i),
      ).toBeInTheDocument()
    })

    expect(api.get).toHaveBeenCalledTimes(2)
  })

  it('handles malformed API responses gracefully without crashing', async () => {
    api.get.mockResolvedValueOnce({
      data: { unexpected: true },
    })

    renderStatus()

    await waitFor(() => {
      expect(screen.getByRole('alert')).toBeInTheDocument()
    })

    expect(
      screen.getByText(/malformed health check response/i),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { name: /TalentOrbit/i }),
    ).toBeInTheDocument()
  })
})
