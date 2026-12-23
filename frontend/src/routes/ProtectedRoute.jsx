import { Navigate, useLocation } from 'react-router-dom'
import Spinner from '../components/common/Spinner.jsx'
import { ROUTES } from '../constants/routes.js'
import { useAuth } from '../hooks/useAuth.js'

export default function ProtectedRoute({ children }) {
  const { isAuthenticated, isInitializing } = useAuth()
  const location = useLocation()

  if (isInitializing) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[var(--to-bg)]">
        <Spinner size="lg" label="Verifying your session..." />
      </div>
    )
  }

  if (!isAuthenticated) {
    const from = `${location.pathname}${location.search}`
    return <Navigate to={ROUTES.LOGIN} state={{ from }} replace />
  }

  return children
}
