import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import TwinIdentityCard from '../components/careerTwin/overview/TwinIdentityCard.jsx'
import SkillHoneycombCard from '../components/careerTwin/overview/SkillHoneycombCard.jsx'
import DemonstratedGaugeCard from '../components/careerTwin/overview/DemonstratedGaugeCard.jsx'
import EvidenceConfidenceCard from '../components/careerTwin/overview/EvidenceConfidenceCard.jsx'
import SkillGalaxyMap from '../components/careerTwin/galaxy/SkillGalaxyMap.jsx'
import { computeGalaxyLayout, detectLayoutCollisions, wrapLabelLines } from '../utils/skillGalaxyLayout.js'
import prereqData from '../data/skillPrerequisites.json'

const SAMPLE_SKILLS = [
  {
    skill_id: 's1',
    canonical_name: 'Python',
    category: 'Programming Languages',
    self_reported_score: 80,
    demonstrated_score: 70,
    estimated_score: 72,
    confidence_score: 65,
    freshness_status: 'recently_practiced',
    priority_band: 'medium',
  },
  {
    skill_id: 's2',
    canonical_name: 'JavaScript',
    category: 'Web Development',
    self_reported_score: 75,
    demonstrated_score: null,
    estimated_score: 75,
    confidence_score: 10,
    freshness_status: 'never_demonstrated',
    priority_band: 'high',
  },
  {
    skill_id: 's3',
    canonical_name: 'React.js',
    category: 'Web Development',
    self_reported_score: 70,
    demonstrated_score: 50,
    estimated_score: 54,
    confidence_score: 40,
    freshness_status: 'active',
    priority_band: 'high',
  },
  {
    skill_id: 's4',
    canonical_name: 'SQL',
    category: 'Databases',
    self_reported_score: 85,
    demonstrated_score: 0,
    estimated_score: 15,
    confidence_score: 55,
    freshness_status: 'revision_recommended',
    priority_band: 'critical',
  },
  {
    skill_id: 's5',
    canonical_name: 'PostgreSQL',
    category: 'Databases',
    self_reported_score: 60,
    demonstrated_score: 82,
    estimated_score: 78,
    confidence_score: 78,
    freshness_status: 'active',
    priority_band: 'low',
  },
  {
    skill_id: 's6',
    canonical_name: 'FastAPI',
    category: 'Backend Development',
    self_reported_score: 65,
    demonstrated_score: 68,
    estimated_score: 67,
    confidence_score: 52,
    freshness_status: 'active',
    priority_band: 'medium',
  },
]

describe('Phase 11.1 Hybrid Metrics Dashboard Cards', () => {
  it('renders TwinIdentityCard with real user name, initials, and role', () => {
    render(
      <MemoryRouter>
        <TwinIdentityCard
          learner={{ full_name: 'Asha Verma', target_role: 'Backend Developer' }}
          lastSyncedAt="2026-12-24T10:00:00Z"
        />
      </MemoryRouter>
    )
    expect(screen.getByText('Asha Verma')).toBeInTheDocument()
    expect(screen.getByText('Backend Developer')).toBeInTheDocument()
    expect(screen.getByText('AV')).toBeInTheDocument()
  })

  it('shows Set target role when user has no role selected', () => {
    render(
      <MemoryRouter>
        <TwinIdentityCard learner={{ full_name: 'Solo Learner', target_role: null }} />
      </MemoryRouter>
    )
    expect(screen.getByText('Set target role')).toBeInTheDocument()
  })

  it('renders SkillHoneycombCard with exact coverage and click interaction', async () => {
    const user = userEvent.setup()
    const onSelect = vi.fn()
    render(
      <SkillHoneycombCard
        skills={SAMPLE_SKILLS}
        demonstratedCount={5}
        totalCount={6}
        coveragePct={83.3}
        selfOnlyCount={1}
        onSelectSkill={onSelect}
      />
    )
    expect(screen.getByText('83.3%')).toBeInTheDocument()
    expect(screen.getByText(/Self-only: 1/i)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: /Python:/i }))
    expect(onSelect).toHaveBeenCalledWith('s1')
  })

  it('renders SkillHoneycombCard empty state cleanly with 0 skills', () => {
    render(<SkillHoneycombCard skills={[]} demonstratedCount={0} totalCount={0} coveragePct={0} selfOnlyCount={0} />)
    expect(screen.getByText('No recorded skills yet.')).toBeInTheDocument()
  })

  it('renders DemonstratedGaugeCard distinguishing null vs genuine 0%', () => {
    const { rerender } = render(<DemonstratedGaugeCard avgDemonstrated={null} avgEstimated={60.35} demonstratedCount={0} />)
    expect(screen.getByText('Not yet evaluated')).toBeInTheDocument()
    expect(screen.getByText('60.35%')).toBeInTheDocument()

    rerender(<DemonstratedGaugeCard avgDemonstrated={0} avgEstimated={12} demonstratedCount={1} />)
    expect(screen.getByText('0%')).toBeInTheDocument()
    expect(screen.getByText('Demonstrated avg')).toBeInTheDocument()
  })

  it('renders EvidenceConfidenceCard with segmented meter and exact classification', () => {
    render(<EvidenceConfidenceCard confidenceScore={16.24} skillsNeedingRevision={2} skillsImproving={1} />)
    expect(screen.getByText('16.24%')).toBeInTheDocument()
    expect(screen.getByText('Very Low')).toBeInTheDocument()
    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '16')
  })
})

describe('Phase 11.1 Hybrid Skill Galaxy + Knowledge Graph', () => {
  it('renders empty state with Add Skills and Analyze Resume CTAs for 0 skills', () => {
    render(
      <MemoryRouter>
        <SkillGalaxyMap skills={[]} learner={{ full_name: 'New User' }} />
      </MemoryRouter>
    )
    expect(screen.getByText('Your Skill Galaxy is waiting')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Add Skills' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Analyze Resume' })).toBeInTheDocument()
  })

  it('renders hierarchical galaxy with categories, prerequisite edges, and switches modes', async () => {
    const user = userEvent.setup()
    const onSelect = vi.fn()
    render(
      <MemoryRouter>
        <SkillGalaxyMap
          skills={SAMPLE_SKILLS}
          learner={{ full_name: 'Asha Verma', target_role: 'Full Stack Developer' }}
          metrics={{ total_skills: 6, demonstrated_skills: 5, avg_demonstrated_score: 54 }}
          onSelectSkill={onSelect}
        />
      </MemoryRouter>
    )
    // Dynamic prerequisite count from real skillPrerequisites.json (Python->FastAPI, JS->React.js, SQL->PostgreSQL)
    expect(screen.getByText(/3 prerequisite link\(s\)/i)).toBeInTheDocument()

    // Switch visualization mode -> legend updates
    await user.selectOptions(screen.getByLabelText('Visualization mode'), 'confidence')
    expect(screen.getByText('Very High (90–100%)')).toBeInTheDocument()

    // Toggle accessible list view and verify all skills are discoverable
    await user.click(screen.getByLabelText('Toggle accessible list view'))
    const table = screen.getByRole('table')
    expect(within(table).getByText('Python')).toBeInTheDocument()
    expect(within(table).getByText('PostgreSQL')).toBeInTheDocument()
    expect(within(table).getByText('React.js')).toBeInTheDocument()

    // Click skill inside accessible list
    await user.click(within(table).getByRole('button', { name: 'Python' }))
    expect(onSelect).toHaveBeenCalledWith('s1')
  })

  it('supports alias search and animation toggle', async () => {
    const user = userEvent.setup()
    render(
      <MemoryRouter>
        <SkillGalaxyMap skills={SAMPLE_SKILLS} learner={{ full_name: 'Asha' }} />
      </MemoryRouter>
    )
    const searchInput = screen.getByLabelText('Search skills in galaxy')
    await user.type(searchInput, 'react')
    expect(searchInput).toHaveValue('react')
    const animBtn = screen.getByRole('button', { name: /animation/i })
    await user.click(animBtn)
  })

  it('guarantees zero node/label/boundary collisions and full names for the 17-skill screenshot scenario (Phase 11.2)', () => {
    const skills17 = [
      { skill_id: 'sc-1', canonical_name: 'AWS', category: 'Cloud and DevOps', demonstrated_score: null, estimated_score: 65, confidence_score: 10 },
      { skill_id: 'sc-2', canonical_name: 'Docker', category: 'Cloud and DevOps', demonstrated_score: 48, estimated_score: 52, confidence_score: 45 },
      { skill_id: 'sc-3', canonical_name: 'Kubernetes', category: 'Cloud and DevOps', demonstrated_score: null, estimated_score: 45, confidence_score: 10 },
      { skill_id: 'sc-4', canonical_name: 'Monitoring', category: 'Cloud and DevOps', demonstrated_score: null, estimated_score: 50, confidence_score: 10 },
      { skill_id: 'sc-5', canonical_name: 'Computer Networks', category: 'Computer Science', demonstrated_score: 55, estimated_score: 60, confidence_score: 40 },
      { skill_id: 'sc-6', canonical_name: 'Computer Science Fundamentals', category: 'Computer Science', demonstrated_score: null, estimated_score: 70, confidence_score: 10 },
      { skill_id: 'sc-7', canonical_name: 'Database Management Systems', category: 'Databases', demonstrated_score: null, estimated_score: 68, confidence_score: 10 },
      { skill_id: 'sc-8', canonical_name: 'SQL, React, Java, DSA, OS, DBMS', category: 'Databases', demonstrated_score: null, estimated_score: 60, confidence_score: 10 },
      { skill_id: 'sc-9', canonical_name: 'Frontend Libraries', category: 'Web Development', demonstrated_score: null, estimated_score: 65, confidence_score: 10 },
      { skill_id: 'sc-10', canonical_name: 'React.js', category: 'Web Development', demonstrated_score: 62, estimated_score: 66, confidence_score: 50 },
      { skill_id: 'sc-11', canonical_name: 'HTML', category: 'Web Development', demonstrated_score: 80, estimated_score: 78, confidence_score: 60 },
      { skill_id: 'sc-12', canonical_name: 'CSS', category: 'Web Development', demonstrated_score: 74, estimated_score: 72, confidence_score: 55 },
      { skill_id: 'sc-13', canonical_name: 'Python', category: 'Programming Languages', demonstrated_score: 70, estimated_score: 72, confidence_score: 65 },
      { skill_id: 'sc-14', canonical_name: 'Development Tools', category: 'Development Tools', demonstrated_score: null, estimated_score: 55, confidence_score: 10 },
      { skill_id: 'sc-15', canonical_name: 'APIs and Backend Services', category: 'Backend Development', demonstrated_score: null, estimated_score: 62, confidence_score: 10 },
      { skill_id: 'sc-16', canonical_name: 'AWS, Azure, Google Cloud', category: 'Cloud and DevOps', demonstrated_score: null, estimated_score: 58, confidence_score: 10 },
      { skill_id: 'sc-17', canonical_name: 'Embedded C', category: 'Embedded and IoT', demonstrated_score: null, estimated_score: 50, confidence_score: 10 },
    ]
    const layout = computeGalaxyLayout({ skills: skills17, prereqData, width: 1200, height: 700 })
    const collisions = detectLayoutCollisions(layout)

    expect(layout.skillNodes).toHaveLength(17)
    expect(collisions.nodeNode).toBe(0)
    expect(collisions.labelLabel).toBe(0)
    expect(collisions.nodeLabel).toBe(0)
    expect(collisions.boundaryClipped).toBe(0)

    // Verify zero truncation when wrapping long names
    for (const sk of skills17) {
      const wrapped = wrapLabelLines(sk.canonical_name, 16)
      expect(wrapped.join(' ')).toBe(sk.canonical_name)
    }
  })
})
