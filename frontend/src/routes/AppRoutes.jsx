import { lazy, Suspense } from 'react'
import { Route, Routes } from 'react-router-dom'
import { ROUTES } from '../constants/routes.js'
import Dashboard from '../pages/Dashboard.jsx'
import Landing from '../pages/Landing.jsx'
import Login from '../pages/Login.jsx'
import NotFound from '../pages/NotFound.jsx'
import Profile from '../pages/Profile.jsx'
import Register from '../pages/Register.jsx'
import Settings from '../pages/Settings.jsx'
import SystemStatus from '../pages/SystemStatus.jsx'
import ProtectedRoute from './ProtectedRoute.jsx'
import PublicRoute from './PublicRoute.jsx'

// Route-level code splitting to significantly reduce initial main bundle size
const KnowledgeAssistant = lazy(() => import('../pages/KnowledgeAssistant.jsx'))
const LearningRoadmap = lazy(() => import('../pages/LearningRoadmap.jsx'))
const PracticeTests = lazy(() => import('../pages/PracticeTests.jsx'))
const CreateAssessment = lazy(() => import('../pages/CreateAssessment.jsx'))
const AssessmentSession = lazy(() => import('../pages/AssessmentSession.jsx'))
const AssessmentResults = lazy(() => import('../pages/AssessmentResults.jsx'))
const AssessmentHistory = lazy(() => import('../pages/AssessmentHistory.jsx'))
const AssessmentAnalytics = lazy(() => import('../pages/AssessmentAnalytics.jsx'))
const MockInterviews = lazy(() => import('../pages/MockInterviews.jsx'))
const CreateInterview = lazy(() => import('../pages/CreateInterview.jsx'))
const InterviewSession = lazy(() => import('../pages/InterviewSession.jsx'))
const InterviewReport = lazy(() => import('../pages/InterviewReport.jsx'))
const InterviewHistory = lazy(() => import('../pages/InterviewHistory.jsx'))
const InterviewAnalytics = lazy(() => import('../pages/InterviewAnalytics.jsx'))
const SavedQuestions = lazy(() => import('../pages/SavedQuestions.jsx'))
const RecruitmentSimulations = lazy(() => import('../pages/RecruitmentSimulations.jsx'))
const CareerTwin = lazy(() => import('../pages/CareerTwin.jsx'))
const CareerReadiness = lazy(() => import('../pages/CareerReadiness.jsx'))
const ResumeAnalyzer = lazy(() => import('../pages/ResumeAnalyzer.jsx'))
const SkillGapAnalysis = lazy(() => import('../pages/SkillGapAnalysis.jsx'))
const Analytics = lazy(() => import('../pages/Analytics.jsx'))

function RouteLoader() {
  return (
    <div className="flex min-h-[40vh] items-center justify-center p-8 text-sm text-[var(--to-text-muted)]">
      Loading workspace…
    </div>
  )
}

export default function AppRoutes() {
  return (
    <Suspense fallback={<RouteLoader />}>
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
        path={ROUTES.SKILL_GAP}
        element={
          <ProtectedRoute>
            <SkillGapAnalysis />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.ROADMAP}
        element={
          <ProtectedRoute>
            <LearningRoadmap />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.PRACTICE_TESTS}
        element={
          <ProtectedRoute>
            <PracticeTests />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.PRACTICE_TESTS_CREATE}
        element={
          <ProtectedRoute>
            <CreateAssessment />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.PRACTICE_TESTS_HISTORY}
        element={
          <ProtectedRoute>
            <AssessmentHistory />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.PRACTICE_TESTS_ANALYTICS}
        element={
          <ProtectedRoute>
            <AssessmentAnalytics />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.PRACTICE_TESTS_SESSION}
        element={
          <ProtectedRoute>
            <AssessmentSession />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.PRACTICE_TESTS_RESULTS}
        element={
          <ProtectedRoute>
            <AssessmentResults />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.MOCK_INTERVIEWS}
        element={
          <ProtectedRoute>
            <MockInterviews />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.MOCK_INTERVIEWS_CREATE}
        element={
          <ProtectedRoute>
            <CreateInterview />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.MOCK_INTERVIEWS_HISTORY}
        element={
          <ProtectedRoute>
            <InterviewHistory />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.MOCK_INTERVIEWS_ANALYTICS}
        element={
          <ProtectedRoute>
            <InterviewAnalytics />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.MOCK_INTERVIEWS_SAVED}
        element={
          <ProtectedRoute>
            <SavedQuestions />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.MOCK_INTERVIEWS_SIMULATIONS}
        element={
          <ProtectedRoute>
            <RecruitmentSimulations />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.CAREER_TWIN}
        element={
          <ProtectedRoute>
            <CareerTwin />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.CAREER_READINESS}
        element={
          <ProtectedRoute>
            <CareerReadiness />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.ANALYTICS}
        element={
          <ProtectedRoute>
            <Suspense fallback={<div className="p-8 text-center text-sm text-[var(--to-text-muted)]">Loading Analytics…</div>}>
              <Analytics />
            </Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.MOCK_INTERVIEWS_SESSION}
        element={
          <ProtectedRoute>
            <InterviewSession />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.MOCK_INTERVIEWS_REPORT}
        element={
          <ProtectedRoute>
            <InterviewReport />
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
    </Suspense>
  )
}
