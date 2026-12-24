/**
 * Data-driven color, band, legend, and category encoding for Phase 11.1
 * Skill Galaxy + Knowledge Graph and Hybrid Metrics Dashboard.
 *
 * All thresholds match the existing Career Twin backend rules.
 */

export const VISUALIZATION_MODES = [
  { id: 'proficiency', label: 'Proficiency' },
  { id: 'confidence', label: 'Evidence Confidence' },
  { id: 'freshness', label: 'Skill Freshness' },
  { id: 'priority', label: 'Improvement Priority' },
  { id: 'role', label: 'Role Relevance' },
]

export const CATEGORY_COLORS = {
  'programming languages': { accent: '#6366f1', soft: 'rgba(99, 102, 241, 0.14)', key: 'code' },
  programming: { accent: '#6366f1', soft: 'rgba(99, 102, 241, 0.14)', key: 'code' },
  'web development': { accent: '#0ea5e9', soft: 'rgba(14, 165, 233, 0.14)', key: 'globe' },
  frontend: { accent: '#0ea5e9', soft: 'rgba(14, 165, 233, 0.14)', key: 'globe' },
  'backend development': { accent: '#8b5cf6', soft: 'rgba(139, 92, 246, 0.14)', key: 'server' },
  backend: { accent: '#8b5cf6', soft: 'rgba(139, 92, 246, 0.14)', key: 'server' },
  databases: { accent: '#0d9488', soft: 'rgba(13, 148, 136, 0.14)', key: 'database' },
  database: { accent: '#0d9488', soft: 'rgba(13, 148, 136, 0.14)', key: 'database' },
  'artificial intelligence': { accent: '#a855f7', soft: 'rgba(168, 85, 247, 0.14)', key: 'brain' },
  'machine learning': { accent: '#a855f7', soft: 'rgba(168, 85, 247, 0.14)', key: 'brain' },
  'data science': { accent: '#ec4899', soft: 'rgba(236, 72, 153, 0.14)', key: 'chart' },
  'cloud and devops': { accent: '#06b6d4', soft: 'rgba(6, 182, 212, 0.14)', key: 'cloud' },
  cloud: { accent: '#06b6d4', soft: 'rgba(6, 182, 212, 0.14)', key: 'cloud' },
  devops: { accent: '#06b6d4', soft: 'rgba(6, 182, 212, 0.14)', key: 'cloud' },
  cybersecurity: { accent: '#f43f5e', soft: 'rgba(244, 63, 94, 0.14)', key: 'shield' },
  'core computer science': { accent: '#4f46e5', soft: 'rgba(79, 70, 229, 0.14)', key: 'cpu' },
  'core cs': { accent: '#4f46e5', soft: 'rgba(79, 70, 229, 0.14)', key: 'cpu' },
  'embedded systems': { accent: '#f59e0b', soft: 'rgba(245, 158, 11, 0.14)', key: 'cpu' },
  'development tools': { accent: '#64748b', soft: 'rgba(100, 116, 139, 0.14)', key: 'wrench' },
  tools: { accent: '#64748b', soft: 'rgba(100, 116, 139, 0.14)', key: 'wrench' },
  'professional skills': { accent: '#10b981', soft: 'rgba(16, 185, 129, 0.14)', key: 'users' },
  'soft skills': { accent: '#10b981', soft: 'rgba(16, 185, 129, 0.14)', key: 'users' },
}

const FALLBACK_PALETTE = [
  { accent: '#6366f1', soft: 'rgba(99, 102, 241, 0.14)', key: 'layers' },
  { accent: '#0d9488', soft: 'rgba(13, 148, 136, 0.14)', key: 'layers' },
  { accent: '#8b5cf6', soft: 'rgba(139, 92, 246, 0.14)', key: 'layers' },
  { accent: '#0ea5e9', soft: 'rgba(14, 165, 233, 0.14)', key: 'layers' },
  { accent: '#f59e0b', soft: 'rgba(245, 158, 11, 0.14)', key: 'layers' },
]

export function getCategoryStyle(category, fallbackIndex = 0) {
  const key = String(category || 'general').trim().toLowerCase()
  if (CATEGORY_COLORS[key]) return CATEGORY_COLORS[key]
  for (const [pat, style] of Object.entries(CATEGORY_COLORS)) {
    if (key.includes(pat) || pat.includes(key)) return style
  }
  return FALLBACK_PALETTE[Math.abs(fallbackIndex) % FALLBACK_PALETTE.length]
}

export function getConfidenceBandInfo(score) {
  if (score == null || Number.isNaN(Number(score))) {
    return { band: 'unverified', label: 'Unverified', color: '#64748b', bgClass: 'bg-slate-500/15 text-slate-600 dark:text-slate-300' }
  }
  const s = Math.max(0, Math.min(100, Number(score)))
  if (s >= 90) return { band: 'very_high', label: 'Very High', color: '#10b981', bgClass: 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300' }
  if (s >= 75) return { band: 'high', label: 'High', color: '#0d9488', bgClass: 'bg-teal-500/15 text-teal-700 dark:text-teal-300' }
  if (s >= 50) return { band: 'moderate', label: 'Moderate', color: '#6366f1', bgClass: 'bg-indigo-500/15 text-indigo-700 dark:text-indigo-300' }
  if (s >= 25) return { band: 'low', label: 'Low', color: '#f59e0b', bgClass: 'bg-amber-500/15 text-amber-800 dark:text-amber-300' }
  return { band: 'very_low', label: 'Very Low', color: '#f97316', bgClass: 'bg-orange-500/15 text-orange-700 dark:text-orange-300' }
}

export function getProficiencyBandInfo(score, isDemonstrated = false) {
  if (score == null || Number.isNaN(Number(score))) {
    return { label: 'Not evaluated', fill: '#64748b', stroke: '#94a3b8' }
  }
  const s = Math.max(0, Math.min(100, Number(score)))
  if (!isDemonstrated) {
    return { label: 'Self-reported only', fill: '#6366f1', stroke: '#818cf8' }
  }
  if (s >= 90) return { label: 'Advanced (90–100%)', fill: '#059669', stroke: '#34d399' }
  if (s >= 75) return { label: 'Strong (75–89%)', fill: '#10b981', stroke: '#6ee7b7' }
  if (s >= 60) return { label: 'Competent (60–74%)', fill: '#0d9488', stroke: '#5eead4' }
  if (s >= 40) return { label: 'Developing (40–59%)', fill: '#d97706', stroke: '#fbbf24' }
  return { label: 'Needs improvement (0–39%)', fill: '#e11d48', stroke: '#fb7185' }
}

export function getSkillNodeVisual(skill, mode = 'proficiency') {
  const isDemo = skill?.demonstrated_score != null
  const est = skill?.estimated_score
  const conf = skill?.confidence_score

  if (mode === 'confidence') {
    if (!isDemo) {
      return { fill: '#64748b', stroke: '#94a3b8', ringOpacity: 0.35, label: 'Unverified' }
    }
    const info = getConfidenceBandInfo(conf)
    return { fill: info.color, stroke: info.color, ringOpacity: Math.max(0.35, (conf ?? 0) / 100), label: info.label }
  }

  if (mode === 'freshness') {
    const f = skill?.freshness_status || 'never_demonstrated'
    const map = {
      recently_practiced: { fill: '#10b981', stroke: '#34d399', label: 'Recently practiced' },
      active: { fill: '#0d9488', stroke: '#2dd4bf', label: 'Active' },
      revision_suggested: { fill: '#f59e0b', stroke: '#fbbf24', label: 'Revision suggested' },
      revision_recommended: { fill: '#f97316', stroke: '#fb923c', label: 'Revision recommended' },
      stale_evidence: { fill: '#e11d48', stroke: '#fb7185', label: 'Stale evidence' },
      never_demonstrated: { fill: '#64748b', stroke: '#94a3b8', label: 'Never demonstrated' },
    }
    return map[f] || map.never_demonstrated
  }

  if (mode === 'priority') {
    const p = skill?.priority_band || 'low'
    const map = {
      critical: { fill: '#e11d48', stroke: '#fb7185', label: 'Critical priority' },
      high: { fill: '#f97316', stroke: '#fb923c', label: 'High priority' },
      medium: { fill: '#6366f1', stroke: '#818cf8', label: 'Medium priority' },
      low: { fill: '#0d9488', stroke: '#2dd4bf', label: 'Low priority' },
    }
    return map[p] || map.low
  }

  if (mode === 'role') {
    const imp = skill?.explanation?.role_importance ?? 0.5
    if (imp >= 0.8) {
      return isDemo
        ? { fill: '#0d9488', stroke: '#2dd4bf', label: 'Core role skill (verified)' }
        : { fill: '#f59e0b', stroke: '#fbbf24', label: 'Core role skill (unverified)' }
    }
    if (imp >= 0.6) {
      return { fill: '#6366f1', stroke: '#818cf8', label: 'Relevant role skill' }
    }
    return { fill: '#64748b', stroke: '#94a3b8', label: 'Supporting skill' }
  }

  // Default: proficiency mode
  const info = getProficiencyBandInfo(isDemo ? skill.demonstrated_score : est, isDemo)
  return { fill: info.fill, stroke: info.stroke, label: info.label }
}

export function getLegendForMode(mode = 'proficiency') {
  if (mode === 'confidence') {
    return [
      { label: 'Very High (90–100%)', color: '#10b981' },
      { label: 'High (75–89%)', color: '#0d9488' },
      { label: 'Moderate (50–74%)', color: '#6366f1' },
      { label: 'Low (25–49%)', color: '#f59e0b' },
      { label: 'Very Low (0–24%)', color: '#f97316' },
      { label: 'Unverified (no evidence)', color: '#64748b' },
    ]
  }
  if (mode === 'freshness') {
    return [
      { label: 'Recently practiced', color: '#10b981' },
      { label: 'Active', color: '#0d9488' },
      { label: 'Revision suggested', color: '#f59e0b' },
      { label: 'Revision recommended', color: '#f97316' },
      { label: 'Stale evidence', color: '#e11d48' },
      { label: 'Never demonstrated', color: '#64748b' },
    ]
  }
  if (mode === 'priority') {
    return [
      { label: 'Critical', color: '#e11d48' },
      { label: 'High', color: '#f97316' },
      { label: 'Medium', color: '#6366f1' },
      { label: 'Low', color: '#0d9488' },
    ]
  }
  if (mode === 'role') {
    return [
      { label: 'Core role skill (verified)', color: '#0d9488' },
      { label: 'Core role skill (unverified)', color: '#f59e0b' },
      { label: 'Relevant role skill', color: '#6366f1' },
      { label: 'Supporting skill', color: '#64748b' },
    ]
  }
  return [
    { label: 'Advanced (90–100%)', color: '#059669' },
    { label: 'Strong (75–89%)', color: '#10b981' },
    { label: 'Competent (60–74%)', color: '#0d9488' },
    { label: 'Developing (40–59%)', color: '#d97706' },
    { label: 'Needs improvement (0–39%)', color: '#e11d48' },
    { label: 'Self-reported only', color: '#6366f1' },
    { label: 'Not evaluated', color: '#64748b' },
  ]
}

export function getHoneycombCellStyle(skill) {
  if (!skill) {
    return { fill: 'rgba(100,116,139,0.12)', stroke: '#94a3b8', dash: '3 2', label: 'No evidence' }
  }
  if (skill.demonstrated_score != null) {
    const s = Number(skill.demonstrated_score)
    if (s >= 75) return { fill: '#10b981', stroke: '#059669', dash: null, label: 'Strong demonstrated' }
    if (s >= 60) return { fill: '#0d9488', stroke: '#0f766e', dash: null, label: 'Moderate demonstrated' }
    if (s >= 40) return { fill: '#f59e0b', stroke: '#d97706', dash: null, label: 'Developing demonstrated' }
    return { fill: '#fb7185', stroke: '#e11d48', dash: null, label: 'Low demonstrated' }
  }
  if (skill.self_reported_score != null) {
    return { fill: 'rgba(99,102,241,0.18)', stroke: '#6366f1', dash: null, label: 'Self-reported only' }
  }
  return { fill: 'rgba(148,163,184,0.14)', stroke: '#64748b', dash: '3 2', label: 'Unverified / resume mention' }
}

const ALIAS_MAP = {
  reactjs: 'react.js',
  react: 'react.js',
  nodejs: 'node.js',
  nextjs: 'next.js',
  expressjs: 'express.js',
  dsa: 'data structures and algorithms',
  dbms: 'database management systems',
  rest: 'rest apis',
  'rest api': 'rest apis',
  rag: 'retrieval-augmented generation',
  llm: 'large language models',
  llms: 'large language models',
  nlp: 'natural language processing',
  ml: 'machine learning',
  dl: 'deep learning',
  sklearn: 'scikit-learn',
}

export function normalizeSkillAlias(name) {
  const clean = String(name || '').trim().toLowerCase()
  return ALIAS_MAP[clean] || clean
}

export function getInitials(name) {
  const parts = String(name || '').trim().split(/\s+/).filter(Boolean)
  if (parts.length === 0) return 'TO'
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
}
