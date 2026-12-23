import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import KnowledgeAssistant from '../pages/KnowledgeAssistant.jsx'
import * as ragService from '../services/ragService.js'

vi.mock('../services/ragService.js', () => ({
  getRagStatus: vi.fn(),
  retrieveKnowledge: vi.fn(),
  askKnowledgeAssistant: vi.fn(),
  ingestKnowledge: vi.fn(),
}))

function renderAssistant() {
  return render(
    <MemoryRouter initialEntries={['/assistant']}>
      <KnowledgeAssistant />
    </MemoryRouter>,
  )
}

describe('KnowledgeAssistant page', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    ragService.getRagStatus.mockResolvedValue({
      qdrant_mode: 'local',
      qdrant_available: true,
      collection: 'talentorbit_knowledge_bge_v1',
      indexed_chunks: 400,
      embedding_model: 'BAAI/bge-small-en-v1.5',
      embedding_dimension: 384,
      retrieval_available: true,
      llm_configured: true,
      llm_model: 'openai/gpt-oss-120b',
    })
  })

  it('renders status badges, distinct Search/Ask buttons, and filter chips', async () => {
    renderAssistant()
    expect(await screen.findByText(/400 indexed chunks/i)).toBeInTheDocument()
    expect(screen.getByText(/AI answers ready/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Search Knowledge/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Ask AI/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Learning resources' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Interview questions' })).toBeInTheDocument()
  })

  it('performs local Search Knowledge without calling Ask AI', async () => {
    const user = userEvent.setup()
    ragService.retrieveKnowledge.mockResolvedValue({
      query: 'Beginner SQL',
      mode: 'hybrid',
      count: 1,
      results: [
        {
          chunk_id: 'res1',
          source_id: 'res-db-07',
          source_type: 'learning_resource',
          title: 'Kaggle Learn: Intro to SQL',
          text: 'Interactive beginner SQL lessons covering SELECT, WHERE, and JOINs.',
          difficulty: 'beginner',
          access_type: 'free',
          provider: 'Kaggle',
          source_url: 'https://www.kaggle.com/learn/intro-to-sql',
        },
      ],
    })

    renderAssistant()
    const input = screen.getByLabelText(/Search or ask a career question/i)
    await user.type(input, 'Beginner SQL')
    await user.click(screen.getByRole('button', { name: /Search Knowledge/i }))

    expect(await screen.findByText(/Kaggle Learn: Intro to SQL/i)).toBeInTheDocument()
    expect(ragService.retrieveKnowledge).toHaveBeenCalledTimes(1)
    expect(ragService.askKnowledgeAssistant).not.toHaveBeenCalled()
  })

  it('submits Ask AI and renders grounded answer with expandable source citation', async () => {
    const user = userEvent.setup()
    ragService.askKnowledgeAssistant.mockResolvedValue({
      query: 'What is RAG?',
      answer: 'RAG retrieves verified sources before generating an answer [S1].',
      grounded: true,
      grounding_state: 'grounded',
      sources: [
        {
          source_ref: 'S1',
          chunk_id: 'c1',
          title: 'RAG & Vector Search Foundations',
          source_type: 'skill_guide',
          section: 'learning_guide',
          snippet: 'Retrieval-Augmented Generation grounds LLM answers in external knowledge.',
          source_url: 'https://qdrant.tech/documentation/',
        },
      ],
      retrieved_results: [],
      follow_up_suggestions: ['How does chunk overlap work?'],
      retrieved_count: 1,
      latency_ms: 410,
    })

    renderAssistant()
    const input = screen.getByLabelText(/Search or ask a career question/i)
    await user.type(input, 'What is RAG?')
    await user.click(screen.getByRole('button', { name: /Ask AI/i }))

    expect(
      await screen.findByText(/RAG retrieves verified sources before generating an answer/i),
    ).toBeInTheDocument()
    expect(screen.getByText('Grounded answer')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: /RAG & Vector Search Foundations/i }))
    expect(
      await screen.findByText(/grounds LLM answers in external knowledge/i),
    ).toBeInTheDocument()
  })

  it('displays visible error and retry button when search fails', async () => {
    const user = userEvent.setup()
    ragService.retrieveKnowledge.mockRejectedValueOnce({
      response: { status: 503, data: { detail: 'Vector store temporarily unavailable.' } },
    })

    renderAssistant()
    const input = screen.getByLabelText(/Search or ask a career question/i)
    await user.type(input, 'How should I learn SQL?')
    await user.click(screen.getByRole('button', { name: /Search Knowledge/i }))

    expect(
      await screen.findByText(/Vector store temporarily unavailable\./i),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Retry/i })).toBeInTheDocument()
  })
})
