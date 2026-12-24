import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowLeft,
  Bookmark,
  FolderPlus,
  Search,
  Star,
  Trash2,
} from 'lucide-react'
import AppLayout from '../components/layout/AppLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import {
  addBookmarkToCollection,
  createCollection,
  deleteBookmark,
  deleteCollection,
  listBookmarks,
  listCollections,
  updateBookmark,
} from '../services/interviewService.js'

export default function SavedQuestions() {
  const [bookmarks, setBookmarks] = useState([])
  const [collections, setCollections] = useState([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [difficulty, setDifficulty] = useState('')
  const [difficultOnly, setDifficultOnly] = useState(false)
  const [selectedCol, setSelectedCol] = useState('')
  const [newColName, setNewColName] = useState('')
  const [editingNoteId, setEditingNoteId] = useState(null)
  const [noteDraft, setNoteDraft] = useState('')
  const [error, setError] = useState('')

  const loadData = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [bmRes, colRes] = await Promise.all([
        listBookmarks({
          search: search || undefined,
          difficulty: difficulty || undefined,
          is_difficult: difficultOnly ? true : undefined,
        }),
        listCollections(),
      ])
      setBookmarks(bmRes.bookmarks || [])
      setCollections(colRes.collections || [])
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not load saved questions.')
    } finally {
      setLoading(false)
    }
  }, [search, difficulty, difficultOnly])

  useEffect(() => {
    loadData()
  }, [loadData])

  async function handleCreateCollection(e) {
    e.preventDefault()
    if (!newColName.trim()) return
    try {
      await createCollection({ name: newColName.trim() })
      setNewColName('')
      loadData()
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not create collection.')
    }
  }

  async function handleSaveNote(bookmarkId) {
    try {
      await updateBookmark(bookmarkId, { note: noteDraft })
      setEditingNoteId(null)
      loadData()
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not save note.')
    }
  }

  async function handleToggleDifficult(bm) {
    try {
      await updateBookmark(bm.id, { is_difficult: !bm.is_difficult })
      loadData()
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not update bookmark.')
    }
  }

  async function handleMasteryChange(bm, status) {
    try {
      await updateBookmark(bm.id, { mastery_status: status })
      loadData()
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not update mastery status.')
    }
  }

  async function handleDeleteBookmark(id) {
    try {
      await deleteBookmark(id)
      loadData()
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not remove bookmark.')
    }
  }

  async function handleDeleteCollection(id) {
    try {
      await deleteCollection(id)
      if (selectedCol === id) setSelectedCol('')
      loadData()
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not delete collection.')
    }
  }

  const activeCollection = collections.find((c) => c.id === selectedCol)
  const displayed = activeCollection
    ? bookmarks.filter((b) => activeCollection.bookmark_ids.includes(b.id))
    : bookmarks

  return (
    <AppLayout title="Saved Questions">
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <Link to={ROUTES.MOCK_INTERVIEWS} className="inline-flex items-center gap-1.5 text-xs text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Back to Mock Interviews
            </Link>
            <h1 className="mt-1 font-display text-2xl font-bold text-[var(--to-text)]">Saved Questions & Revision</h1>
            <p className="text-sm text-[var(--to-text-muted)]">
              Organize bookmarked interview questions, notes, and revision collections.
            </p>
          </div>
          <Link to={ROUTES.MOCK_INTERVIEWS_CREATE} className="inline-flex rounded-xl bg-[var(--to-primary)] px-4 py-2 text-xs font-semibold text-white hover:opacity-90">
            Practice Interview
          </Link>
        </div>

        {error && (
          <div role="alert" className="rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-500/40 dark:bg-red-500/10 dark:text-red-300">
            {error}
          </div>
        )}

        <div className="grid gap-6 lg:grid-cols-4">
          {/* Collections sidebar */}
          <aside className="space-y-4 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
            <h2 className="text-sm font-semibold text-[var(--to-text)]">Revision Collections</h2>
            <button
              type="button"
              onClick={() => setSelectedCol('')}
              className={`w-full rounded-lg px-3 py-2 text-left text-xs font-medium ${!selectedCol ? 'bg-[var(--to-primary)]/15 text-[var(--to-primary)]' : 'text-[var(--to-text-muted)] hover:bg-[var(--to-surface-elevated)]'}`}
            >
              All Saved ({bookmarks.length})
            </button>
            <ul className="space-y-1">
              {collections.map((col) => (
                <li key={col.id} className="flex items-center justify-between gap-1">
                  <button
                    type="button"
                    onClick={() => setSelectedCol(col.id)}
                    className={`flex-1 truncate rounded-lg px-3 py-2 text-left text-xs font-medium ${selectedCol === col.id ? 'bg-[var(--to-primary)]/15 text-[var(--to-primary)]' : 'text-[var(--to-text-muted)] hover:bg-[var(--to-surface-elevated)]'}`}
                  >
                    {col.name} ({col.item_count})
                  </button>
                  <button
                    type="button"
                    aria-label={`Delete collection ${col.name}`}
                    onClick={() => handleDeleteCollection(col.id)}
                    className="rounded p-1 text-[var(--to-text-muted)] hover:text-red-500"
                  >
                    <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                  </button>
                </li>
              ))}
            </ul>
            <form onSubmit={handleCreateCollection} className="space-y-2 border-t border-[var(--to-border)] pt-3">
              <input
                type="text"
                value={newColName}
                onChange={(e) => setNewColName(e.target.value)}
                placeholder="New collection name..."
                className="w-full rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5 text-xs text-[var(--to-text)]"
              />
              <button
                type="submit"
                className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg border border-[var(--to-border)] px-3 py-1.5 text-xs font-semibold text-[var(--to-text)] hover:border-[var(--to-primary)]"
              >
                <FolderPlus className="h-3.5 w-3.5" aria-hidden="true" />
                Create Collection
              </button>
            </form>
          </aside>

          {/* Bookmarks list */}
          <div className="space-y-4 lg:col-span-3">
            <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-3.5">
              <div className="relative flex-1 min-w-[180px]">
                <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-[var(--to-text-muted)]" aria-hidden="true" />
                <input
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search saved questions, notes, or skills..."
                  className="w-full rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] py-1.5 pl-8 pr-3 text-xs text-[var(--to-text)]"
                />
              </div>
              <select
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value)}
                aria-label="Filter by difficulty"
                className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5 text-xs text-[var(--to-text)]"
              >
                <option value="">All difficulties</option>
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
              <label className="inline-flex items-center gap-1.5 text-xs text-[var(--to-text)]">
                <input
                  type="checkbox"
                  checked={difficultOnly}
                  onChange={(e) => setDifficultOnly(e.target.checked)}
                />
                Marked difficult
              </label>
            </div>

            {!loading && displayed.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-[var(--to-border)] bg-[var(--to-surface)] p-12 text-center">
                <Bookmark className="mx-auto h-10 w-10 text-[var(--to-text-muted)]" aria-hidden="true" />
                <h2 className="mt-3 font-semibold text-[var(--to-text)]">No saved questions yet</h2>
                <p className="mt-1 text-sm text-[var(--to-text-muted)]">
                  Bookmark questions from any interview report to build your personal revision workspace.
                </p>
              </div>
            ) : (
              <div className="space-y-3">
                {displayed.map((bm) => (
                  <article key={bm.id} className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="min-w-0 flex-1">
                        <p className="text-sm font-semibold text-[var(--to-text)]">{bm.question_text}</p>
                        <div className="mt-1.5 flex flex-wrap gap-1.5 text-[11px]">
                          <span className="rounded-full bg-[var(--to-surface-elevated)] px-2 py-0.5 capitalize text-[var(--to-text-muted)]">
                            {bm.difficulty}
                          </span>
                          <span className="rounded-full bg-[var(--to-surface-elevated)] px-2 py-0.5 capitalize text-[var(--to-text-muted)]">
                            {bm.rubric_type}
                          </span>
                          {(bm.skill_names || []).map((sk) => (
                            <span key={sk} className="rounded-full bg-teal-500/10 px-2 py-0.5 text-teal-700 dark:text-teal-300">
                              {sk}
                            </span>
                          ))}
                        </div>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <button
                          type="button"
                          aria-label={bm.is_difficult ? 'Unmark difficult' : 'Mark difficult'}
                          onClick={() => handleToggleDifficult(bm)}
                          className={`rounded-lg p-1.5 ${bm.is_difficult ? 'bg-amber-500/15 text-amber-600' : 'text-[var(--to-text-muted)] hover:bg-[var(--to-surface-elevated)]'}`}
                        >
                          <Star className="h-4 w-4" aria-hidden="true" />
                        </button>
                        <select
                          aria-label="Mastery status"
                          value={bm.mastery_status}
                          onChange={(e) => handleMasteryChange(bm, e.target.value)}
                          className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2 py-1 text-[11px] text-[var(--to-text)]"
                        >
                          <option value="needs_review">Needs Review</option>
                          <option value="practicing">Practicing</option>
                          <option value="mastered">Mastered</option>
                        </select>
                        {collections.length > 0 && (
                          <select
                            aria-label="Add to collection"
                            defaultValue=""
                            onChange={async (e) => {
                              if (!e.target.value) return
                              await addBookmarkToCollection(e.target.value, bm.id)
                              e.target.value = ''
                              loadData()
                            }}
                            className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2 py-1 text-[11px] text-[var(--to-text)]"
                          >
                            <option value="">+ Collection</option>
                            {collections.map((c) => (
                              <option key={c.id} value={c.id}>{c.name}</option>
                            ))}
                          </select>
                        )}
                        <button
                          type="button"
                          aria-label="Remove bookmark"
                          onClick={() => handleDeleteBookmark(bm.id)}
                          className="rounded-lg p-1.5 text-[var(--to-text-muted)] hover:text-red-500"
                        >
                          <Trash2 className="h-4 w-4" aria-hidden="true" />
                        </button>
                      </div>
                    </div>

                    <div className="mt-3 border-t border-[var(--to-border)] pt-3">
                      {editingNoteId === bm.id ? (
                        <div className="space-y-2">
                          <textarea
                            rows={2}
                            value={noteDraft}
                            onChange={(e) => setNoteDraft(e.target.value)}
                            className="w-full rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] p-2 text-xs text-[var(--to-text)]"
                            placeholder="Write your personal revision notes..."
                          />
                          <div className="flex gap-2">
                            <button
                              type="button"
                              onClick={() => handleSaveNote(bm.id)}
                              className="rounded-lg bg-[var(--to-primary)] px-3 py-1 text-xs font-semibold text-white"
                            >
                              Save note
                            </button>
                            <button
                              type="button"
                              onClick={() => setEditingNoteId(null)}
                              className="rounded-lg border border-[var(--to-border)] px-3 py-1 text-xs text-[var(--to-text-muted)]"
                            >
                              Cancel
                            </button>
                          </div>
                        </div>
                      ) : (
                        <div className="flex items-start justify-between gap-2 text-xs">
                          <p className="text-[var(--to-text-muted)]">
                            {bm.note || 'No personal notes yet.'}
                          </p>
                          <button
                            type="button"
                            onClick={() => {
                              setEditingNoteId(bm.id)
                              setNoteDraft(bm.note || '')
                            }}
                            className="shrink-0 font-medium text-[var(--to-primary)] hover:underline"
                          >
                            {bm.note ? 'Edit note' : 'Add note'}
                          </button>
                        </div>
                      )}
                    </div>
                  </article>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </AppLayout>
  )
}
