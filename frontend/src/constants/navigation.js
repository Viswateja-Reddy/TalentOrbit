import {
  Activity,
  Award,
  BarChart3,
  BookOpen,
  Compass,
  FileText,
  FlaskConical,
  LayoutDashboard,
  MessageSquareText,
  Mic,
  Settings,
  Sparkles,
  User,
} from 'lucide-react'
import { ROUTES } from './routes.js'

export const SIDEBAR_SECTIONS = [
  {
    id: 'workspace',
    label: 'Workspace',
    items: [
      {
        id: 'dashboard',
        label: 'Dashboard',
        to: ROUTES.DASHBOARD,
        icon: LayoutDashboard,
        available: true,
      },
      {
        id: 'profile',
        label: 'My Profile',
        to: ROUTES.PROFILE,
        icon: User,
        available: true,
      },
    ],
  },
  {
    id: 'intelligence',
    label: 'Career Intelligence',
    items: [
      {
        id: 'resume-analyzer',
        label: 'Resume Analyzer',
        to: ROUTES.RESUME,
        icon: FileText,
        available: true,
      },
      {
        id: 'knowledge-assistant',
        label: 'Knowledge Assistant',
        to: ROUTES.ASSISTANT,
        icon: MessageSquareText,
        available: true,
      },
      {
        id: 'skill-gap',
        label: 'Skill Gap Analysis',
        icon: Compass,
        available: false,
        comingSoonLabel: 'Coming soon',
      },
      {
        id: 'roadmap',
        label: 'Learning Roadmap',
        icon: BookOpen,
        available: false,
        comingSoonLabel: 'Coming soon',
      },
    ],
  },
  {
    id: 'practice',
    label: 'Practice',
    items: [
      {
        id: 'practice-tests',
        label: 'Practice Tests',
        icon: Award,
        available: false,
        comingSoonLabel: 'Coming soon',
      },
      {
        id: 'mock-interviews',
        label: 'Mock Interviews',
        icon: Mic,
        available: false,
        comingSoonLabel: 'Coming soon',
      },
    ],
  },
  {
    id: 'insights',
    label: 'Insights',
    items: [
      {
        id: 'career-twin',
        label: 'Career Twin',
        icon: Sparkles,
        available: false,
        comingSoonLabel: 'Coming soon',
      },
      {
        id: 'scenario-sim',
        label: 'Scenario Simulator',
        icon: FlaskConical,
        available: false,
        comingSoonLabel: 'Coming soon',
      },
      {
        id: 'analytics',
        label: 'Analytics',
        icon: BarChart3,
        available: false,
        comingSoonLabel: 'Coming soon',
      },
    ],
  },
]

export const SIDEBAR_FOOTER_ITEMS = [
  {
    id: 'settings',
    label: 'Settings',
    to: ROUTES.SETTINGS,
    icon: Settings,
    available: true,
  },
  {
    id: 'status',
    label: 'System Status',
    to: ROUTES.STATUS,
    icon: Activity,
    available: true,
  },
]

export const PUBLIC_NAV_LINKS = [
  { label: 'Features', href: '#features' },
  { label: 'How it works', href: '#how-it-works' },
  { label: 'Career Intelligence', href: '#career-intelligence' },
  { label: 'FAQ', href: '#faq' },
]
