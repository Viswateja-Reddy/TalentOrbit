import { useEffect, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Brain,
  Cloud,
  Code2,
  Cpu,
  Database,
  GitBranch,
  Globe,
  Layers,
  List,
  Maximize2,
  Minimize2,
  Orbit,
  Pause,
  Play,
  RotateCcw,
  Search,
  Server,
  Shield,
  Users,
  Wrench,
  ZoomIn,
  ZoomOut,
} from 'lucide-react'
import { ROUTES } from '../../../constants/routes.js'
import prereqData from '../../../data/skillPrerequisites.json'
import {
  CAT_LABEL_FONT_SIZE,
  SKILL_LABEL_FONT_SIZE,
  computeGalaxyLayout,
} from '../../../utils/skillGalaxyLayout.js'
import {
  VISUALIZATION_MODES,
  getInitials,
  getLegendForMode,
  getSkillNodeVisual,
  normalizeSkillAlias,
} from '../../../utils/skillVisualizationColors.js'

const ICON_MAP = {
  code: Code2,
  globe: Globe,
  server: Server,
  database: Database,
  brain: Brain,
  chart: Layers,
  cloud: Cloud,
  shield: Shield,
  cpu: Cpu,
  wrench: Wrench,
  users: Users,
  layers: Layers,
}

function PillLabel({ box, lines, fontSize, isCategory = false }) {
  if (!box || !lines?.length) return null
  const startY = box.y + 4 + fontSize * 0.92
  return (
    <g className="pointer-events-none">
      <rect
        x={box.x}
        y={box.y}
        width={box.width}
        height={box.height}
        rx={isCategory ? 7 : 6}
        fill="var(--to-surface)"
        fillOpacity={isCategory ? 0.94 : 0.88}
        stroke="var(--to-border)"
        strokeWidth={isCategory ? 1.1 : 0.8}
      />
      <text
        x={box.centerX}
        y={startY}
        textAnchor="middle"
        fontSize={fontSize}
        className={isCategory ? 'fill-[var(--to-text)] font-semibold' : 'fill-[var(--to-text)] font-medium'}
      >
        {lines.map((line, i) => (
          <tspan key={i} x={box.centerX} dy={i === 0 ? 0 : box.lineHeight}>
            {line}
          </tspan>
        ))}
      </text>
    </g>
  )
}

export default function SkillGalaxyMap({
  skills = [],
  learner = null,
  metrics = null,
  lastSyncedAt = null,
  onSelectSkill,
}) {
  const containerRef = useRef(null)
  const [size, setSize] = useState({ width: 1080, height: 640 })
  const [mode, setMode] = useState('proficiency')
  const [search, setSearch] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('')
  const [showPrerequisites, setShowPrerequisites] = useState(false)
  const [animate, setAnimate] = useState(() => {
    if (typeof window === 'undefined' || !window.matchMedia) return true
    return !window.matchMedia('(prefers-reduced-motion: reduce)').matches
  })
  const [expandedCats, setExpandedCats] = useState(null)
  const [zoom, setZoom] = useState(1)
  const [pan, setPan] = useState({ x: 0, y: 0 })
  const [isFullscreen, setIsFullscreen] = useState(false)
  const [showListView, setShowListView] = useState(false)
  const [hovered, setHovered] = useState(null)
  const [focusedSkillId, setFocusedSkillId] = useState(null)
  const [showCoreSummary, setShowCoreSummary] = useState(false)
  const dragRef = useRef(null)

  useEffect(() => {
    const el = containerRef.current
    if (!el || typeof ResizeObserver === 'undefined') return undefined
    const obs = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const w = Math.max(360, Math.round(entry.contentRect.width))
        const h = w < 640 ? 480 : Math.min(760, Math.max(600, Math.round(window.innerHeight * 0.68)))
        setSize((prev) => (prev.width === w && prev.height === h ? prev : { width: w, height: h }))
      }
    })
    obs.observe(el)
    return () => obs.disconnect()
  }, [])

  const allCategoryNames = useMemo(
    () => Array.from(new Set(skills.map((s) => String(s.category || 'General').trim() || 'General'))).sort(),
    [skills]
  )

  const filteredSkills = useMemo(() => {
    if (!categoryFilter) return skills
    return skills.filter((s) => (s.category || 'General') === categoryFilter)
  }, [skills, categoryFilter])

  const layout = useMemo(
    () =>
      computeGalaxyLayout({
        skills: filteredSkills,
        expandedCategories: expandedCats,
        prereqData,
        width: size.width,
        height: size.height,
      }),
    [filteredSkills, expandedCats, size.width, size.height]
  )

  const searchNorm = normalizeSkillAlias(search)
  const matchedSkillIds = useMemo(() => {
    if (!search.trim()) return null
    const q = search.trim().toLowerCase()
    const set = new Set()
    for (const s of filteredSkills) {
      const nameL = s.canonical_name.toLowerCase()
      if (nameL.includes(q) || normalizeSkillAlias(nameL).includes(searchNorm)) {
        set.add(s.skill_id)
      }
    }
    return set
  }, [filteredSkills, search, searchNorm])

  const relatedIds = useMemo(() => {
    if (!focusedSkillId) return null
    const set = new Set([focusedSkillId])
    for (const e of layout.prerequisiteEdges) {
      if (e.sourceId === focusedSkillId) set.add(e.targetId)
      if (e.targetId === focusedSkillId) set.add(e.sourceId)
    }
    return set
  }, [focusedSkillId, layout.prerequisiteEdges])

  function toggleCategory(catId) {
    setExpandedCats((prev) => {
      const base = prev instanceof Set ? new Set(prev) : new Set(layout.categories.filter((c) => c.expanded).map((c) => c.id))
      if (base.has(catId)) base.delete(catId)
      else base.add(catId)
      return base
    })
  }

  function handleExpandAll() {
    setExpandedCats(null)
  }

  function handleCollapseAll() {
    setExpandedCats(new Set())
  }

  function handleResetView() {
    setZoom(1)
    setPan({ x: 0, y: 0 })
    setFocusedSkillId(null)
    setShowCoreSummary(false)
    setSearch('')
    setCategoryFilter('')
  }

  function handlePointerDown(e) {
    if (e.target.closest('[role="button"]')) return
    dragRef.current = { x: e.clientX, y: e.clientY, px: pan.x, py: pan.y }
  }

  function handlePointerMove(e) {
    if (!dragRef.current) return
    const dx = e.clientX - dragRef.current.x
    const dy = e.clientY - dragRef.current.y
    setPan({ x: dragRef.current.px + dx, y: dragRef.current.py + dy })
  }

  function handlePointerUp() {
    dragRef.current = null
  }

  const legend = getLegendForMode(mode)
  const initials = getInitials(learner?.full_name)

  if (skills.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-[var(--to-border)] bg-gradient-to-br from-indigo-50/50 via-[var(--to-surface)] to-teal-50/40 p-10 text-center dark:from-[#0f172a] dark:via-[#101827] dark:to-[#0c1f24]">
        <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-gradient-to-br from-indigo-600 to-teal-500 text-lg font-bold text-white shadow-md">
          {initials}
        </div>
        <h2 className="mt-4 font-heading text-lg font-semibold text-[var(--to-text)]">Your Skill Galaxy is waiting</h2>
        <p className="mx-auto mt-1 max-w-md text-sm text-[var(--to-text-muted)]">
          Add skills to your profile or analyze a resume to build your interactive category clusters and knowledge graph.
        </p>
        <div className="mt-5 flex flex-wrap justify-center gap-2.5">
          <Link to={ROUTES.PROFILE} className="rounded-xl bg-[var(--to-primary)] px-4 py-2 text-xs font-semibold text-white hover:opacity-90">
            Add Skills
          </Link>
          <Link to={ROUTES.RESUME} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-4 py-2 text-xs font-semibold text-[var(--to-text)] hover:border-[var(--to-primary)]">
            Analyze Resume
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div
      className={`rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 shadow-sm ${
        isFullscreen ? 'fixed inset-3 z-50 flex flex-col overflow-auto' : 'space-y-4'
      }`}
    >
      {/* Compact Toolbar */}
      <div className="flex flex-wrap items-center gap-2">
        <div className="relative min-w-[160px] flex-1">
          <Search className="absolute left-2.5 top-2.5 h-3.5 w-3.5 text-[var(--to-text-muted)]" aria-hidden="true" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search skill or alias (e.g. React, DSA)..."
            aria-label="Search skills in galaxy"
            className="w-full rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] py-1.5 pl-8 pr-2.5 text-xs text-[var(--to-text)]"
          />
        </div>
        <select
          aria-label="Filter by category"
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5 text-xs text-[var(--to-text)]"
        >
          <option value="">All categories ({allCategoryNames.length})</option>
          {allCategoryNames.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        <select
          aria-label="Visualization mode"
          value={mode}
          onChange={(e) => setMode(e.target.value)}
          className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5 text-xs font-medium text-[var(--to-text)]"
        >
          {VISUALIZATION_MODES.map((vm) => <option key={vm.id} value={vm.id}>{vm.label}</option>)}
        </select>

        <div className="flex flex-wrap items-center gap-1">
          <button
            type="button"
            onClick={() => setShowPrerequisites((v) => !v)}
            aria-pressed={showPrerequisites}
            title="Toggle prerequisite edges"
            className={`inline-flex items-center gap-1 rounded-lg border px-2 py-1.5 text-xs font-medium ${showPrerequisites ? 'border-[var(--to-primary)] bg-[var(--to-primary)]/10 text-[var(--to-primary)]' : 'border-[var(--to-border)] text-[var(--to-text-muted)]'}`}
          >
            <GitBranch className="h-3.5 w-3.5" aria-hidden="true" />
            Prereqs
          </button>
          <button type="button" onClick={() => setZoom((z) => Math.min(2.6, +(z + 0.2).toFixed(2)))} aria-label="Zoom in" className="rounded-lg border border-[var(--to-border)] p-1.5 text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
            <ZoomIn className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
          <button type="button" onClick={() => setZoom((z) => Math.max(0.5, +(z - 0.2).toFixed(2)))} aria-label="Zoom out" className="rounded-lg border border-[var(--to-border)] p-1.5 text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
            <ZoomOut className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
          <button type="button" onClick={handleExpandAll} className="rounded-lg border border-[var(--to-border)] px-2 py-1.5 text-[11px] font-medium text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
            Expand All
          </button>
          <button type="button" onClick={handleCollapseAll} className="rounded-lg border border-[var(--to-border)] px-2 py-1.5 text-[11px] font-medium text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
            Collapse All
          </button>
          <button type="button" onClick={() => setAnimate((v) => !v)} aria-label={animate ? 'Pause animation' : 'Play animation'} className="rounded-lg border border-[var(--to-border)] p-1.5 text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
            {animate ? <Pause className="h-3.5 w-3.5" aria-hidden="true" /> : <Play className="h-3.5 w-3.5" aria-hidden="true" />}
          </button>
          <button type="button" onClick={handleResetView} aria-label="Reset view" className="rounded-lg border border-[var(--to-border)] p-1.5 text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
            <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
          <button
            type="button"
            onClick={() => setShowListView((v) => !v)}
            aria-pressed={showListView}
            aria-label="Toggle accessible list view"
            className={`rounded-lg border p-1.5 ${showListView ? 'border-[var(--to-primary)] bg-[var(--to-primary)]/10 text-[var(--to-primary)]' : 'border-[var(--to-border)] text-[var(--to-text-muted)]'}`}
          >
            <List className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
          <button type="button" onClick={() => setIsFullscreen((v) => !v)} aria-label={isFullscreen ? 'Exit fullscreen' : 'Fullscreen'} className="rounded-lg border border-[var(--to-border)] p-1.5 text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
            {isFullscreen ? <Minimize2 className="h-3.5 w-3.5" aria-hidden="true" /> : <Maximize2 className="h-3.5 w-3.5" aria-hidden="true" />}
          </button>
        </div>
      </div>

      {/* Main Canvas OR Accessible List View */}
      {showListView ? (
        <div className="max-h-[580px] overflow-y-auto rounded-xl border border-[var(--to-border)]">
          <table className="w-full text-left text-xs">
            <thead className="sticky top-0 border-b border-[var(--to-border)] bg-[var(--to-surface-elevated)] text-[var(--to-text-muted)]">
              <tr>
                <th className="p-2.5">Skill</th>
                <th className="p-2.5">Category</th>
                <th className="p-2.5">Demonstrated</th>
                <th className="p-2.5">Estimate</th>
                <th className="p-2.5">Confidence</th>
                <th className="p-2.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--to-border)]">
              {filteredSkills
                .filter((s) => !matchedSkillIds || matchedSkillIds.has(s.skill_id))
                .map((s) => {
                  const vis = getSkillNodeVisual(s, mode)
                  return (
                    <tr key={s.skill_id} className="hover:bg-[var(--to-surface-elevated)]">
                      <td className="p-2.5 font-semibold text-[var(--to-text)]">
                        <button type="button" onClick={() => onSelectSkill?.(s.skill_id)} className="hover:text-[var(--to-primary)]">
                          {s.canonical_name}
                        </button>
                      </td>
                      <td className="p-2.5 text-[var(--to-text-muted)]">{s.category}</td>
                      <td className="p-2.5">{s.demonstrated_score != null ? `${s.demonstrated_score}%` : 'Not evaluated'}</td>
                      <td className="p-2.5">{s.estimated_score != null ? `${s.estimated_score}%` : '—'}</td>
                      <td className="p-2.5">{Math.round(s.confidence_score ?? 0)}%</td>
                      <td className="p-2.5">
                        <span className="inline-flex items-center gap-1.5">
                          <span className="h-2 w-2 rounded-full" style={{ backgroundColor: vis.fill }} />
                          {vis.label}
                        </span>
                      </td>
                    </tr>
                  )
                })}
            </tbody>
          </table>
        </div>
      ) : (
        <div
          ref={containerRef}
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerUp}
          onPointerLeave={handlePointerUp}
          className="relative cursor-grab overflow-hidden rounded-xl border border-[var(--to-border)] bg-gradient-to-br from-indigo-50/45 via-slate-50/35 to-teal-50/45 active:cursor-grabbing dark:from-[#080f1f] dark:via-[#0b1326] dark:to-[#071b22]"
        >
          <svg
            viewBox={`0 0 ${layout.width} ${layout.height}`}
            preserveAspectRatio="xMidYMid meet"
            className="block w-full select-none"
            style={{ height: isFullscreen ? 'calc(100vh - 180px)' : size.height }}
            role="img"
            aria-label={`Hybrid Skill Galaxy showing ${layout.skillNodes.length} of ${filteredSkills.length} skills across ${layout.categories.length} categories`}
          >
            <defs>
              <radialGradient id="galaxy-core-grad" cx="35%" cy="35%" r="70%">
                <stop offset="0%" stopColor="#818cf8" />
                <stop offset="55%" stopColor="#4f46e5" />
                <stop offset="100%" stopColor="#0d9488" />
              </radialGradient>
              <radialGradient id="galaxy-core-halo" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stopColor="#6366f1" stopOpacity="0.28" />
                <stop offset="100%" stopColor="#0d9488" stopOpacity="0" />
              </radialGradient>
              <pattern id="galaxy-starfield" width="84" height="84" patternUnits="userSpaceOnUse">
                <circle cx="14" cy="18" r="0.9" fill="#6366f1" fillOpacity="0.16" />
                <circle cx="58" cy="40" r="0.7" fill="#0d9488" fillOpacity="0.18" />
                <circle cx="32" cy="72" r="0.8" fill="#8b5cf6" fillOpacity="0.12" />
              </pattern>
            </defs>

            <rect x="0" y="0" width={layout.width} height={layout.height} fill="url(#galaxy-starfield)" />

            <g transform={`translate(${layout.cx + pan.x}, ${layout.cy + pan.y}) scale(${zoom}) translate(${-layout.cx}, ${-layout.cy})`}>
              {/* Orbital rings */}
              {layout.orbitRadii.map((r, i) => (
                <ellipse
                  key={`orb-${i}`}
                  cx={layout.cx}
                  cy={layout.cy}
                  rx={r}
                  ry={r * 0.78}
                  fill="none"
                  stroke="currentColor"
                  strokeOpacity="0.10"
                  strokeDasharray={i === 1 ? '6 7' : undefined}
                  className={animate && i === 1 ? 'text-indigo-500 animate-orbit-slow' : 'text-indigo-400'}
                  style={{ transformOrigin: `${layout.cx}px ${layout.cy}px` }}
                />
              ))}

              {/* Subtle category mini-galaxy halos */}
              {layout.categories.filter((c) => !c.hidden && c.expanded).map((cat) => (
                <circle
                  key={`halo-${cat.id}`}
                  cx={cat.x}
                  cy={cat.y}
                  r={Math.max(cat.r + 20, cat.clusterRadius * 0.88)}
                  fill={cat.style.soft}
                  fillOpacity="0.28"
                  stroke={cat.style.accent}
                  strokeOpacity="0.18"
                  strokeDasharray="4 5"
                />
              ))}

              {/* Layer 1: Curved hierarchy connections */}
              {layout.hierarchyEdges.map((e) => {
                const isDim = relatedIds && e.skillId && !relatedIds.has(e.skillId)
                const midX = (e.x1 + e.x2) / 2
                const midY = (e.y1 + e.y2) / 2 + (e.kind === 'core_category' ? -18 : 0)
                return (
                  <path
                    key={e.id}
                    d={`M ${e.x1} ${e.y1} Q ${midX} ${midY} ${e.x2} ${e.y2}`}
                    fill="none"
                    stroke={e.color}
                    strokeWidth={e.kind === 'core_category' ? 2 : 1.3}
                    strokeOpacity={isDim ? 0.08 : e.kind === 'core_category' ? 0.34 : 0.36}
                  />
                )
              })}

              {/* Layer 2: Prerequisite edges (clean by default; shown on toggle or skill focus) */}
              {(showPrerequisites || focusedSkillId) && layout.prerequisiteEdges.map((e) => {
                const active = focusedSkillId && (e.sourceId === focusedSkillId || e.targetId === focusedSkillId)
                if (!showPrerequisites && !active) return null
                const midX = (e.source.x + e.target.x) / 2
                const midY = (e.source.y + e.target.y) / 2 - 28
                return (
                  <path
                    key={e.id}
                    d={`M ${e.source.x} ${e.source.y} Q ${midX} ${midY} ${e.target.x} ${e.target.y}`}
                    fill="none"
                    stroke={active ? '#0d9488' : '#7c3aed'}
                    strokeWidth={active ? 2.4 : 1.3}
                    strokeDasharray="5 4"
                    strokeOpacity={focusedSkillId ? (active ? 0.95 : 0.1) : 0.45}
                  />
                )
              })}

              {/* Layer 3: Category planets + full wrapped labels */}
              {layout.categories.filter((c) => !c.hidden).map((cat) => {
                const CatIcon = ICON_MAP[cat.style.key] || Orbit
                return (
                  <g
                    key={cat.id}
                    role="button"
                    tabIndex={0}
                    aria-label={`${cat.name}: ${cat.count} skills. Click to ${cat.expanded ? 'collapse' : 'expand'}.`}
                    onClick={() => toggleCategory(cat.id)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault()
                        toggleCategory(cat.id)
                      }
                    }}
                    className="cursor-pointer"
                  >
                    <circle cx={cat.x} cy={cat.y} r={cat.r + 5} fill={cat.style.soft} />
                    <circle cx={cat.x} cy={cat.y} r={cat.r} fill={cat.style.accent} stroke="var(--to-surface)" strokeWidth="2.4" />
                    <foreignObject x={cat.x - 9} y={cat.y - 13} width="18" height="18" className="pointer-events-none">
                      <CatIcon className="h-[18px] w-[18px] text-white" />
                    </foreignObject>
                    <text x={cat.x} y={cat.y + 13} textAnchor="middle" className="fill-white text-[10px] font-bold">
                      {cat.count}
                    </text>
                    <PillLabel box={cat.labelBox} lines={cat.labelLines} fontSize={CAT_LABEL_FONT_SIZE} isCategory />
                  </g>
                )
              })}

              {/* Layer 4: Individual skill satellites + full wrapped labels */}
              {layout.skillNodes.map((node) => {
                const vis = getSkillNodeVisual(node, mode)
                const isSearchMatch = !matchedSkillIds || matchedSkillIds.has(node.skill_id)
                const isRelated = !relatedIds || relatedIds.has(node.skill_id)
                const isFocused = focusedSkillId === node.skill_id
                const opacity = !isSearchMatch ? 0.16 : !isRelated ? 0.25 : 1

                return (
                  <g
                    key={node.skill_id}
                    opacity={opacity}
                    role="button"
                    tabIndex={0}
                    aria-label={`${node.canonical_name}: ${vis.label}`}
                    onMouseEnter={() => setHovered(node)}
                    onMouseLeave={() => setHovered(null)}
                    onFocus={() => setHovered(node)}
                    onBlur={() => setHovered(null)}
                    onClick={() => {
                      setFocusedSkillId(node.skill_id)
                      setShowCoreSummary(false)
                      onSelectSkill?.(node.skill_id)
                    }}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault()
                        setFocusedSkillId(node.skill_id)
                        onSelectSkill?.(node.skill_id)
                      }
                    }}
                    className="cursor-pointer transition-opacity duration-200"
                  >
                    {isFocused && (
                      <circle cx={node.x} cy={node.y} r={node.r + 6} fill="none" stroke={vis.stroke} strokeWidth="2.2" strokeDasharray="3 2" />
                    )}
                    <circle cx={node.x} cy={node.y} r={node.r} fill={vis.fill} stroke="var(--to-surface)" strokeWidth="2" />
                    <PillLabel box={node.labelBox} lines={node.labelLines} fontSize={SKILL_LABEL_FONT_SIZE} />
                  </g>
                )
              })}

              {/* Layer 5: Central Career Twin Core */}
              <g
                role="button"
                tabIndex={0}
                aria-label="Career Twin Core — click for learner summary"
                onClick={() => setShowCoreSummary((v) => !v)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault()
                    setShowCoreSummary((v) => !v)
                  }
                }}
                className="cursor-pointer"
              >
                <circle cx={layout.cx} cy={layout.cy} r={layout.coreRadius + 20} fill="url(#galaxy-core-halo)" />
                <circle
                  cx={layout.cx}
                  cy={layout.cy}
                  r={layout.coreRadius}
                  fill="url(#galaxy-core-grad)"
                  stroke="var(--to-surface)"
                  strokeWidth="3"
                />
                <text x={layout.cx} y={layout.cy - 2} textAnchor="middle" className="fill-white font-heading text-base font-bold">
                  {initials}
                </text>
                <text x={layout.cx} y={layout.cy + 14} textAnchor="middle" className="fill-indigo-100 text-[10px] font-medium">
                  Career Twin
                </text>
              </g>
            </g>
          </svg>

          {/* Hover Tooltip */}
          {hovered && (
            <div className="pointer-events-none absolute left-3 top-3 z-20 w-60 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)]/95 p-3 text-xs shadow-lg backdrop-blur">
              <p className="font-semibold text-[var(--to-text)]">{hovered.canonical_name}</p>
              <p className="text-[11px] text-[var(--to-text-muted)]">{hovered.categoryName}</p>
              <div className="mt-2 space-y-0.5 text-[11px]">
                <p>Estimated: <strong>{hovered.estimated_score != null ? `${hovered.estimated_score}%` : '—'}</strong></p>
                <p>Demonstrated: <strong>{hovered.demonstrated_score != null ? `${hovered.demonstrated_score}%` : 'Not evaluated'}</strong></p>
                <p>Confidence: <strong>{Math.round(hovered.confidence_score ?? 0)}%</strong></p>
                <p className="capitalize">Freshness: <strong>{String(hovered.freshness_status || 'never_demonstrated').replaceAll('_', ' ')}</strong></p>
              </div>
            </div>
          )}

          {/* Core Summary Popover */}
          {showCoreSummary && (
            <div className="absolute right-3 top-3 z-20 w-60 rounded-xl border border-indigo-400/40 bg-[var(--to-surface)]/95 p-3 text-xs shadow-lg backdrop-blur">
              <div className="flex items-center justify-between">
                <p className="font-semibold text-[var(--to-text)]">{learner?.full_name || 'Learner'}</p>
                <button type="button" onClick={() => setShowCoreSummary(false)} className="text-[10px] text-[var(--to-text-muted)]">Close</button>
              </div>
              <p className="text-[11px] text-[var(--to-primary)]">{learner?.target_role || 'No target role set'}</p>
              <div className="mt-2 space-y-0.5 text-[11px] text-[var(--to-text-muted)]">
                <p>Recorded skills: <strong className="text-[var(--to-text)]">{metrics?.total_skills ?? skills.length}</strong></p>
                <p>Demonstrated: <strong className="text-[var(--to-text)]">{metrics?.demonstrated_skills ?? 0}</strong></p>
                <p>Avg demonstrated: <strong className="text-[var(--to-text)]">{metrics?.avg_demonstrated_score != null ? `${metrics.avg_demonstrated_score}%` : '—'}</strong></p>
                <p>Last synced: <strong className="text-[var(--to-text)]">{lastSyncedAt ? new Date(lastSyncedAt).toLocaleDateString() : 'Never'}</strong></p>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Dynamic Legend */}
      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-[var(--to-text-muted)]">
        <div className="flex flex-wrap items-center gap-3">
          {legend.map((item) => (
            <span key={item.label} className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: item.color }} aria-hidden="true" />
              {item.label}
            </span>
          ))}
        </div>
        <span>
          {layout.skillNodes.length} of {filteredSkills.length} skill(s) visible · {layout.prerequisiteEdges.length} prerequisite link(s)
        </span>
      </div>
    </div>
  )
}
