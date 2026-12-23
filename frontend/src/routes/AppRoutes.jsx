import { Route, Routes } from 'react-router-dom'
import { ROUTES } from '../constants/routes.js'
import Dashboard from '../pages/Dashboard.jsx'
import KnowledgeAssistant from '../pages/KnowledgeAssistant.jsx'
import Landing from '../pages/Landing.jsx'
import Login from '../pages/Login.jsx'
import NotFound from '../pages/NotFound.jsx'
import Profile from '../pages/Profile.jsx'
import Register from '../pages/Register.jsx'
import ResumeAnalyzer from '../pages/ResumeAnalyzer.jsx'
import Settings from '../pages/Settings.jsx'
import SystemStatus from '../pages/SystemStatus.jsx'
import ProtectedRoute from './ProtectedRoute.jsx'
import PublicRoute from './PublicRoute.jsx'

export default function AppRoutes() {
  return (
    <Routes>
      <Route path={ROUTES.LANDING} element={<Landing />} />
      <Route path={ROUTES.STATUS} element={<SystemStatus />} />

      <Route
        path={ROUTES.LOGIN}
        element={
          <PublicRoute>
            <Login />
          </PublicRoute>
        }
      />
      <Route
        path={ROUTES.REGISTER}
        element={
          <PublicRoute>
            <Register />
          </PublicRoute>
        }
      />

      <Route
        path={ROUTES.DASHBOARD}
        element={
          <ProtectedRoute>
            <Dashboard />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.PROFILE}
        element={
          <ProtectedRoute>
            <Profile />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.RESUME}
        element={
          <ProtectedRoute>
            <ResumeAnalyzer />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.ASSISTANT}
        element={
          <ProtectedRoute>
            <KnowledgeAssistant />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.SETTINGS}
        element={
          <ProtectedRoute>
            <Settings />
          </ProtectedRoute>
        }
      />

      <Route path="*" element={<NotFound />} />
    </Routes>
  )
}
