import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import SkillsManager from '../components/profile/SkillsManager.jsx'
import ProfileSyncModal from '../components/resume/ProfileSyncModal.jsx'
import * as skillService from '../services/skillService.js'

vi.mock('../services/skillService.js', () => ({
  getMySkills: vi.fn(),
  replaceMySkills: vi.fn(),
  updateSkillProficiency: vi.fn(),
}))

describe('Resume skill proficiency controls', () => {
  it('requires explicit proficiency selection before applying resume skill sync', async () => {
    const user = userEvent.setup()
    const preview = {
      resume_id: 'res-1',
      profile_updated_at: '2026-12-23T00:00:00Z',
      field_proposals: [],
      skill_proposals: [
        { name: 'HTML', normalized_name: 'html', category: 'Frontend', status: 'new' },
      ],
    }

    render(
      <ProfileSyncModal isOpen onClose={vi.fn()} preview={preview} onSynced={vi.fn()} />,
    )

    expect(
      screen.getByText(/Rate your current proficiency before adding them/i),
    ).toBeInTheDocument()

    await user.click(screen.getByRole('checkbox'))

    const applyBtn = screen.getByRole('button', { name: /Apply selected changes/i })
    expect(applyBtn).toBeDisabled()
    expect(screen.getByText(/Select or enter a proficiency value/i)).toBeInTheDocument()

    const pctInput = screen.getByLabelText(/HTML self-assessed proficiency percentage/i)
    await user.type(pctInput, '80')
    expect(applyBtn).toBeEnabled()
  })

  it('enables sliders for resume-imported skills while keeping assessment skills locked', async () => {
    const user = userEvent.setup()
    skillService.updateSkillProficiency.mockResolvedValueOnce({})
    skillService.getMySkills.mockResolvedValueOnce([
      {
        id: 'us-res',
        name: 'MySQL',
        normalized_name: 'mysql',
        proficiency_level: 0.75,
        source: 'resume',
      },
      {
        id: 'us-ass',
        name: 'DSA',
        normalized_name: 'dsa',
        proficiency_level: 0.9,
        source: 'assessment',
      },
    ])

    render(
      <SkillsManager
        skills={[
          { id: 'us-res', name: 'MySQL', normalized_name: 'mysql', proficiency_level: 0.5, source: 'resume' },
          { id: 'us-ass', name: 'DSA', normalized_name: 'dsa', proficiency_level: 0.9, source: 'assessment' },
        ]}
        onSkillsSaved={vi.fn()}
        onToast={vi.fn()}
      />,
    )

    expect(screen.getByText(/From resume · Self-rated/i)).toBeInTheDocument()

    const mysqlInput = screen.getByLabelText(/MySQL proficiency percentage/i)
    const dsaInput = screen.getByLabelText(/DSA proficiency percentage/i)
    expect(mysqlInput).toBeEnabled()
    expect(dsaInput).toBeDisabled()

    await user.clear(mysqlInput)
    await user.type(mysqlInput, '75')
    await user.click(screen.getByRole('button', { name: /Save skills/i }))

    expect(skillService.updateSkillProficiency).toHaveBeenCalledWith('us-res', 0.75)
    expect(skillService.replaceMySkills).not.toHaveBeenCalled()
  })
})
