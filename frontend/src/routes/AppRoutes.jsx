import { Route, Routes } from 'react-router-dom'
import { ROUTES } from '../constants/routes.js'
import Dashboard from '../pages/Dashboard.jsx'
import KnowledgeAssistant from '../pages/KnowledgeAssistant.jsx'
import Landing from '../pages/Landing.jsx'
import LearningRoadmap from '../pages/LearningRoadmap.jsx'
import PracticeTests from '../pages/PracticeTests.jsx'
import CreateAssessment from '../pages/CreateAssessment.jsx'
import AssessmentSession from '../pages/AssessmentSession.jsx'
import AssessmentResults from '../pages/AssessmentResults.jsx'
import AssessmentHistory from '../pages/AssessmentHistory.jsx'
import AssessmentAnalytics from '../pages/AssessmentAnalytics.jsx'
import MockInterviews from '../pages/MockInterviews.jsx'
import CreateInterview from '../pages/CreateInterview.jsx'
import InterviewSession from '../pages/InterviewSession.jsx'
import InterviewReport from '../pages/InterviewReport.jsx'
import InterviewHistory from '../pages/InterviewHistory.jsx'
import InterviewAnalytics from '../pages/InterviewAnalytics.jsx'
import SavedQuestions from '../pages/SavedQuestions.jsx'
import RecruitmentSimulations from '../pages/RecruitmentSimulations.jsx'
import CareerTwin from '../pages/CareerTwin.jsx'
import CareerReadiness from '../pages/CareerReadiness.jsx'
import Login from '../pages/Login.jsx'
import NotFound from '../pages/NotFound.jsx'
import Profile from '../pages/Profile.jsx'
import Register from '../pages/Register.jsx'
import ResumeAnalyzer from '../pages/ResumeAnalyzer.jsx'
import Settings from '../pages/Settings.jsx'
import SkillGapAnalysis from '../pages/SkillGapAnalysis.jsx'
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
  )
}
