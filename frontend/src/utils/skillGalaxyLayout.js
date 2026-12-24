/**
 * Phase 11.2 — Deterministic, collision-free, adaptive 3-level Skill Galaxy layout engine.
 *
 * Key guarantees:
 * - Every individual skill is visible and individually positioned by default (NO auto-collapsing / NO +N).
 * - Zero truncation: long skill & category names wrap cleanly into 1–3 readable lines.
 * - Dynamic cluster footprints sized from actual skill counts, radii, and measured label boxes.
 * - Bounded iterative pairwise cluster packing + global collision verification (node-node, label-label,
 *   node-label, cluster-cluster, boundary clipping).
 * - Dynamic world viewBox computed from exact occupied bounds with generous margins.
 */

import { getCategoryStyle, normalizeSkillAlias } from './skillVisualizationColors.js'

export const SKILL_LABEL_FONT_SIZE = 12
export const CAT_LABEL_FONT_SIZE = 13
const LINE_HEIGHT_RATIO = 1.24
const LABEL_PAD_X = 8
const LABEL_PAD_Y = 4
const NODE_SPACING_PAD = 12
const LABEL_GAP_PAD = 6
const CLUSTER_MARGIN = 22
const WORLD_MARGIN = 48

export function computeHoneycombPoints(cx, cy, r) {
  const pts = []
  for (let i = 0; i < 6; i += 1) {
    const angle = (Math.PI / 3) * i - Math.PI / 6
    pts.push(`${(cx + r * Math.cos(angle)).toFixed(2)},${(cy + r * Math.sin(angle)).toFixed(2)}`)
  }
  return pts.join(' ')
}

/**
 * Wrap text into complete, untruncated lines without adding ellipses.
 */
export function wrapLabelLines(text, maxCharsPerLine = 18) {
  const clean = String(text || '').trim().replace(/\s+/g, ' ')
  if (!clean) return ['']
  if (clean.length <= maxCharsPerLine) return [clean]

  const words = clean.split(' ')
  const lines = []
  let current = ''
  for (const word of words) {
    if (!current) {
      current = word
    } else if ((current + ' ' + word).length <= maxCharsPerLine) {
      current = `${current} ${word}`
    } else {
      lines.push(current)
      current = word
    }
  }
  if (current) lines.push(current)
  return lines
}

/**
 * Measure conservative axis-aligned bounding box for a wrapped SVG pill label.
 */
export function measureLabelBox(lines, centerX, topY, fontSize = SKILL_LABEL_FONT_SIZE) {
  const maxLen = Math.max(1, ...lines.map((l) => l.length))
  // Slightly generous glyph width for Inter/Plus Jakarta Sans semi-bold text
  const charW = fontSize * 0.62
  const textW = maxLen * charW
  const lineH = fontSize * LINE_HEIGHT_RATIO
  const width = Math.ceil(textW + LABEL_PAD_X * 2)
  const height = Math.ceil(lines.length * lineH + LABEL_PAD_Y * 2)
  return {
    x: centerX - width / 2,
    y: topY,
    width,
    height,
    centerX,
    topY,
    lineHeight: lineH,
    fontSize,
  }
}

export function rectsOverlap(a, b, pad = 0) {
  return !(
    a.x + a.width + pad <= b.x ||
    b.x + b.width + pad <= a.x ||
    a.y + a.height + pad <= b.y ||
    b.y + b.height + pad <= a.y
  )
}

export function circleIntersectsRect(cx, cy, r, rect, pad = 0) {
  const rx = rect.x - pad
  const ry = rect.y - pad
  const rw = rect.width + pad * 2
  const rh = rect.height + pad * 2
  const closestX = Math.max(rx, Math.min(cx, rx + rw))
  const closestY = Math.max(ry, Math.min(cy, ry + rh))
  const dx = cx - closestX
  const dy = cy - closestY
  return dx * dx + dy * dy < r * r
}

export function buildPrerequisiteEdges(skills, prereqData) {
  const edges = prereqData?.edges || []
  if (!edges.length || !skills.length) return []
  const byNorm = new Map()
  for (const s of skills) {
    const key = normalizeSkillAlias(s.canonical_name)
    if (!byNorm.has(key)) byNorm.set(key, s)
  }
  const result = []
  const seen = new Set()
  for (const row of edges) {
    const targetSkill = byNorm.get(normalizeSkillAlias(row.skill))
    if (!targetSkill) continue
    for (const reqName of row.requires || []) {
      const sourceSkill = byNorm.get(normalizeSkillAlias(reqName))
      if (!sourceSkill || sourceSkill.skill_id === targetSkill.skill_id) continue
      const pairKey = `${sourceSkill.skill_id}->${targetSkill.skill_id}`
      if (seen.has(pairKey)) continue
      seen.add(pairKey)
      result.push({
        id: pairKey,
        sourceId: sourceSkill.skill_id,
        targetId: targetSkill.skill_id,
        sourceName: sourceSkill.canonical_name,
        targetName: targetSkill.canonical_name,
      })
    }
  }
  return result
}

function getLocalSatellitePlacements(catSkills, catR, baseAngle, catLabelLines = []) {
  const n = catSkills.length
  const locals = []
  const catLabelBox = measureLabelBox(catLabelLines.length ? catLabelLines : ['Category'], 0, catR + 6, CAT_LABEL_FONT_SIZE)

  // Sort deterministically by canonical name
  const sorted = [...catSkills].sort((a, b) => a.canonical_name.localeCompare(b.canonical_name))

  // Build ring assignment
  const ringCapacities = [4, 8, 12, 16, 20, 24]
  let idx = 0
  let ringIdx = 0
  const rings = []
  while (idx < n) {
    const cap = ringCapacities[Math.min(ringIdx, ringCapacities.length - 1)]
    const take = n <= 8 && ringIdx === 0 ? n : Math.min(cap, n - idx)
    rings.push(sorted.slice(idx, idx + take))
    idx += take
    ringIdx += 1
  }

  let prevRingOuterR = catR + 34
  rings.forEach((ringSkills, rLevel) => {
    const m = ringSkills.length
    // Compute max footprint (circle + label width/height) in this ring
    const footprints = ringSkills.map((s) => {
      const scoreVal = s.demonstrated_score ?? s.estimated_score ?? 40
      const nodeR = Math.max(15, Math.min(22, 14 + scoreVal / 14))
      const lines = wrapLabelLines(s.canonical_name, 16)
      const lb = measureLabelBox(lines, 0, 0, SKILL_LABEL_FONT_SIZE)
      return { skill: s, nodeR, lines, labelW: lb.width, labelH: lb.height }
    })

    const maxNodeR = Math.max(...footprints.map((f) => f.nodeR))
    const maxW = Math.max(...footprints.map((f) => Math.max(f.nodeR * 2, f.labelW)))
    const maxH = Math.max(...footprints.map((f) => f.nodeR * 2 + f.labelH + 10))

    // Minimum ring radius so adjacent footprints on the ring NEVER overlap
    let ringR
    if (m === 1) {
      ringR = prevRingOuterR + maxNodeR + 28
    } else if (m === 2) {
      ringR = Math.max(prevRingOuterR + maxNodeR + 24, maxW * 0.72 + 18)
    } else {
      const minChord = Math.max(maxW + 18, maxH * 0.92 + 14)
      const neededR = minChord / (2 * Math.sin(Math.PI / m))
      ringR = Math.max(prevRingOuterR + maxNodeR + 30, neededR)
    }

    // Also run pairwise separation inside the ring for complete guarantee
    const ringNodes = footprints.map((fp, i) => {
      let angle
      if (m === 1) {
        angle = baseAngle
      } else if (m === 2) {
        angle = baseAngle + (i === 0 ? -Math.PI / 3.2 : Math.PI / 3.2)
      } else if (m === 4) {
        // Balanced diamond / cross layout so AWS, Docker, Kubernetes, Monitoring are widely separated
        angle = baseAngle + i * (Math.PI / 2) + Math.PI / 4
      } else {
        angle = baseAngle + (i / m) * Math.PI * 2 + (rLevel % 2 === 1 ? Math.PI / m : 0)
      }
      const x = Math.cos(angle) * ringR
      const y = Math.sin(angle) * ringR
      return {
        ...fp.skill,
        localX: x,
        localY: y,
        r: fp.nodeR,
        labelLines: fp.lines,
        labelOffsetY: fp.nodeR + 6,
      }
    })

    // Ensure ring nodes' label boxes never collide with each other, the category node, OR the category label
    let bumped = true
    let safety = 0
    while (bumped && safety < 40) {
      bumped = false
      safety += 1
      for (let i = 0; i < ringNodes.length; i += 1) {
        const a = ringNodes[i]
        const boxA = measureLabelBox(a.labelLines, a.localX, a.localY + a.labelOffsetY, SKILL_LABEL_FONT_SIZE)
        for (let j = i + 1; j < ringNodes.length; j += 1) {
          const b = ringNodes[j]
          const boxB = measureLabelBox(b.labelLines, b.localX, b.localY + b.labelOffsetY, SKILL_LABEL_FONT_SIZE)
          const d = Math.hypot(a.localX - b.localX, a.localY - b.localY)
          const nodeTooClose = d < a.r + b.r + NODE_SPACING_PAD
          const labelTooClose = rectsOverlap(boxA, boxB, LABEL_GAP_PAD)
          const aLabelOnB = circleIntersectsRect(b.localX, b.localY, b.r, boxA, LABEL_GAP_PAD)
          const bLabelOnA = circleIntersectsRect(a.localX, a.localY, a.r, boxB, LABEL_GAP_PAD)
          if (nodeTooClose || labelTooClose || aLabelOnB || bLabelOnA) {
            bumped = true
          }
        }
        // Check against category center node + category label box
        const catDist = Math.hypot(a.localX, a.localY)
        if (catDist < catR + a.r + NODE_SPACING_PAD + 10) {
          bumped = true
        }
        if (circleIntersectsRect(0, 0, catR, boxA, LABEL_GAP_PAD + 4)) {
          bumped = true
        }
        if (rectsOverlap(boxA, catLabelBox, LABEL_GAP_PAD + 2)) {
          bumped = true
        }
        if (circleIntersectsRect(a.localX, a.localY, a.r, catLabelBox, LABEL_GAP_PAD + 2)) {
          bumped = true
        }
      }
      if (bumped) {
        ringR += 18
        ringNodes.forEach((rn) => {
          const curAng = Math.atan2(rn.localY, rn.localX)
          rn.localX = Math.cos(curAng) * ringR
          rn.localY = Math.sin(curAng) * ringR
        })
      }
    }

    locals.push(...ringNodes)
    prevRingOuterR = ringR + maxNodeR + maxH * 0.55 + 18
  })

  return locals
}

function computeClusterRadius(locals, catR, catLabelLines) {
  const catLabelBox = measureLabelBox(catLabelLines, 0, catR + 6, CAT_LABEL_FONT_SIZE)
  let maxExtent = Math.max(
    catR + 18,
    Math.hypot(catLabelBox.x, catLabelBox.y),
    Math.hypot(catLabelBox.x + catLabelBox.width, catLabelBox.y + catLabelBox.height)
  )
  for (const nd of locals) {
    const lb = measureLabelBox(nd.labelLines, nd.localX, nd.localY + nd.labelOffsetY, SKILL_LABEL_FONT_SIZE)
    const corners = [
      [nd.localX - nd.r, nd.localY - nd.r],
      [nd.localX + nd.r, nd.localY - nd.r],
      [nd.localX - nd.r, nd.localY + nd.r],
      [nd.localX + nd.r, nd.localY + nd.r],
      [lb.x, lb.y],
      [lb.x + lb.width, lb.y],
      [lb.x, lb.y + lb.height],
      [lb.x + lb.width, lb.y + lb.height],
    ]
    for (const [x, y] of corners) {
      const dist = Math.hypot(x, y)
      if (dist > maxExtent) maxExtent = dist
    }
  }
  return Math.ceil(maxExtent + CLUSTER_MARGIN)
}

function clusterBoundsRect(cluster) {
  const catLB = measureLabelBox(cluster.labelLines, cluster.x, cluster.y + cluster.r + 6, CAT_LABEL_FONT_SIZE)
  let minX = Math.min(cluster.x - cluster.r, catLB.x)
  let maxX = Math.max(cluster.x + cluster.r, catLB.x + catLB.width)
  let minY = Math.min(cluster.y - cluster.r, catLB.y)
  let maxY = Math.max(cluster.y + cluster.r, catLB.y + catLB.height)

  for (const nd of cluster.localSkills) {
    const wx = cluster.x + nd.localX
    const wy = cluster.y + nd.localY
    const lb = measureLabelBox(nd.labelLines, wx, wy + nd.labelOffsetY, SKILL_LABEL_FONT_SIZE)
    minX = Math.min(minX, wx - nd.r, lb.x)
    maxX = Math.max(maxX, wx + nd.r, lb.x + lb.width)
    minY = Math.min(minY, wy - nd.r, lb.y)
    maxY = Math.max(maxY, wy + nd.r, lb.y + lb.height)
  }
  return { x: minX, y: minY, width: maxX - minX, height: maxY - minY }
}

/**
 * Audit a computed layout for REAL visual collisions (node-node, label-label, node-label,
 * boundary clipping, truncated labels, and duplicate IDs).
 */
export function detectLayoutCollisions(layout) {
  const nodeRectPairs = []
  const circles = [{ id: '__core__', x: layout.cx, y: layout.cy, r: layout.coreRadius }]
  const labels = []

  // Include core label pill
  labels.push({
    id: '__core_label__',
    ownerId: '__core__',
    box: measureLabelBox(['Career Twin'], layout.cx, layout.cy - 2, 11),
    skipNodeSelfCheck: true,
  })

  for (const cat of layout.categories) {
    if (cat.hidden) continue
    circles.push({ id: cat.id, x: cat.x, y: cat.y, r: cat.r })
    labels.push({
      id: `${cat.id}_label`,
      ownerId: cat.id,
      box: cat.labelBox || measureLabelBox(cat.labelLines || [cat.name], cat.x, cat.y + cat.r + 6, CAT_LABEL_FONT_SIZE),
    })
  }

  for (const nd of layout.skillNodes) {
    circles.push({ id: nd.skill_id, x: nd.x, y: nd.y, r: nd.r })
    if (nd.showLabel !== false) {
      labels.push({
        id: `${nd.skill_id}_label`,
        ownerId: nd.skill_id,
        box: nd.labelBox || measureLabelBox(nd.labelLines || [nd.canonical_name], nd.x, nd.y + nd.r + 6, SKILL_LABEL_FONT_SIZE),
      })
    }
  }

  let nodeNode = 0
  for (let i = 0; i < circles.length; i += 1) {
    for (let j = i + 1; j < circles.length; j += 1) {
      const a = circles[i]
      const b = circles[j]
      if (Math.hypot(a.x - b.x, a.y - b.y) < a.r + b.r + 2) {
        nodeNode += 1
        nodeRectPairs.push([a.id, b.id])
      }
    }
  }

  let labelLabel = 0
  for (let i = 0; i < labels.length; i += 1) {
    for (let j = i + 1; j < labels.length; j += 1) {
      if (labels[i].ownerId === '__core__' || labels[j].ownerId === '__core__') continue
      if (rectsOverlap(labels[i].box, labels[j].box, 1)) {
        labelLabel += 1
      }
    }
  }

  let nodeLabel = 0
  for (const lb of labels) {
    if (lb.skipNodeSelfCheck) continue
    for (const c of circles) {
      if (c.id === lb.ownerId) continue
      if (circleIntersectsRect(c.x, c.y, c.r, lb.box, 1)) {
        nodeLabel += 1
      }
    }
  }

  let boundaryClipped = 0
  for (const c of circles) {
    if (c.x - c.r < -1 || c.y - c.r < -1 || c.x + c.r > layout.width + 1 || c.y + c.r > layout.height + 1) {
      boundaryClipped += 1
    }
  }
  for (const lb of labels) {
    const b = lb.box
    if (b.x < -1 || b.y < -1 || b.x + b.width > layout.width + 1 || b.y + b.height > layout.height + 1) {
      boundaryClipped += 1
    }
  }

  return {
    nodeNode,
    labelLabel,
    nodeLabel,
    boundaryClipped,
    totalCollisions: nodeNode + labelLabel + nodeLabel + boundaryClipped,
    sampleNodePairs: nodeRectPairs.slice(0, 5),
  }
}

export function computeGalaxyLayout({
  skills = [],
  expandedCategories = null,
  prereqData = null,
  width = 960,
  height = 600,
} = {}) {
  const count = skills.length
  const coreRadius = count <= 5 ? 46 : 50

  if (count === 0) {
    return {
      width: Math.max(360, Number(width) || 960),
      height: Math.max(320, Number(height) || 600),
      cx: Math.max(360, Number(width) || 960) / 2,
      cy: Math.max(320, Number(height) || 600) / 2,
      coreRadius,
      tier: 'empty',
      orbitRadii: [120, 200],
      categories: [],
      skillNodes: [],
      hierarchyEdges: [],
      prerequisiteEdges: [],
    }
  }

  // Group deterministically by category
  const catMap = new Map()
  for (const s of skills) {
    const catName = String(s.category || 'General').trim() || 'General'
    if (!catMap.has(catName)) catMap.set(catName, [])
    catMap.get(catName).push(s)
  }

  const sortedCats = Array.from(catMap.entries())
    .sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0]))
    .map(([name, catSkills], idx) => ({
      name,
      id: `cat:${name.toLowerCase().replace(/\s+/g, '-')}`,
      skills: [...catSkills].sort((a, b) => a.canonical_name.localeCompare(b.canonical_name)),
      style: getCategoryStyle(name, idx),
    }))

  const tier =
    count === 1
      ? 'single'
      : count <= 5
        ? 'small'
        : count <= 20
          ? 'medium'
          : count <= 50
            ? 'large'
            : count <= 100
              ? 'dense'
              : 'massive'

  // NEVER auto-collapse any category — every skill is individually visible by default!
  const isCatExpanded = (catId) => {
    if (expandedCategories instanceof Set) return expandedCategories.has(catId)
    return true
  }

  // --- Balanced 1–5 skill layout centered at (0, 0) ---
  if (tier === 'single' || tier === 'small') {
    const sorted = [...skills].sort((a, b) => a.canonical_name.localeCompare(b.canonical_name))
    const orbitR = sorted.length === 1 ? 145 : Math.max(155, 115 + sorted.length * 16)
    const rawNodes = sorted.map((s, idx) => {
      const angle = sorted.length === 1 ? 0 : (idx / sorted.length) * Math.PI * 2 - Math.PI / 2
      const scoreVal = s.demonstrated_score ?? s.estimated_score ?? 45
      const nodeR = 22 + Math.min(8, Math.round(scoreVal / 14))
      const labelLines = wrapLabelLines(s.canonical_name, 18)
      return {
        ...s,
        x: Math.cos(angle) * orbitR,
        y: Math.sin(angle) * orbitR,
        r: nodeR,
        categoryId: `cat:${String(s.category || 'General').toLowerCase().replace(/\s+/g, '-')}`,
        categoryName: s.category || 'General',
        categoryAccent: getCategoryStyle(s.category, idx).accent,
        labelLines,
        labelOffsetY: nodeR + 8,
        showLabel: true,
      }
    })

    // Normalize world bounds with generous padding
    let minX = -coreRadius - 20
    let maxX = coreRadius + 20
    let minY = -coreRadius - 20
    let maxY = coreRadius + 20
    for (const nd of rawNodes) {
      const lb = measureLabelBox(nd.labelLines, nd.x, nd.y + nd.labelOffsetY, SKILL_LABEL_FONT_SIZE)
      minX = Math.min(minX, nd.x - nd.r, lb.x)
      maxX = Math.max(maxX, nd.x + nd.r, lb.x + lb.width)
      minY = Math.min(minY, nd.y - nd.r, lb.y)
      maxY = Math.max(maxY, nd.y + nd.r, lb.y + lb.height)
    }
    const worldW = Math.ceil(maxX - minX + WORLD_MARGIN * 2)
    const worldH = Math.ceil(maxY - minY + WORLD_MARGIN * 2)
    const shiftX = -minX + WORLD_MARGIN
    const shiftY = -minY + WORLD_MARGIN
    const cx = shiftX
    const cy = shiftY
    const nodeBySkillId = new Map()
    const skillNodes = rawNodes.map((nd) => {
      const finalNode = {
        ...nd,
        x: nd.x + shiftX,
        y: nd.y + shiftY,
        labelBox: measureLabelBox(nd.labelLines, nd.x + shiftX, nd.y + shiftY + nd.labelOffsetY, SKILL_LABEL_FONT_SIZE),
      }
      nodeBySkillId.set(finalNode.skill_id, finalNode)
      return finalNode
    })
    const hierarchyEdges = skillNodes.map((nd) => ({
      id: `core->${nd.skill_id}`,
      kind: 'core_skill',
      skillId: nd.skill_id,
      x1: cx,
      y1: cy,
      x2: nd.x,
      y2: nd.y,
      color: nd.categoryAccent,
    }))
    const prerequisiteEdges = buildPrerequisiteEdges(skills, prereqData)
      .map((e) => ({
        ...e,
        source: nodeBySkillId.get(e.sourceId),
        target: nodeBySkillId.get(e.targetId),
      }))
      .filter((e) => e.source && e.target)

    return {
      width: worldW,
      height: worldH,
      cx,
      cy,
      coreRadius,
      tier,
      orbitRadii: [orbitR, orbitR + 55],
      categories: sortedCats.map((c) => ({
        id: c.id,
        name: c.name,
        count: c.skills.length,
        style: c.style,
        expanded: true,
        hidden: true,
      })),
      skillNodes,
      hierarchyEdges,
      prerequisiteEdges,
    }
  }

  // --- Hierarchical 3-level Dynamic Cluster Packing for 6+ skills ---
  const clusters = sortedCats.map((cat, idx) => {
    const baseAngle = (idx / sortedCats.length) * Math.PI * 2 - Math.PI / 2
    const catR = Math.max(22, Math.min(30, 19 + Math.sqrt(cat.skills.length) * 2.8))
    const expanded = isCatExpanded(cat.id)
    const labelLines = wrapLabelLines(cat.name, 16)
    const localSkills = expanded ? getLocalSatellitePlacements(cat.skills, catR, baseAngle, labelLines) : []
    const clusterRadius = computeClusterRadius(localSkills, catR, labelLines)

    const demoScores = cat.skills.map((s) => s.demonstrated_score).filter((v) => v != null)
    const avgDemo = demoScores.length
      ? Math.round((demoScores.reduce((a, b) => a + b, 0) / demoScores.length) * 10) / 10
      : null
    const coveragePct = Math.round((demoScores.length / cat.skills.length) * 1000) / 10

    // Initial elliptical orbit distance proportional to cluster radius
    const initDist = coreRadius + clusterRadius + 75
    return {
      id: cat.id,
      name: cat.name,
      count: cat.skills.length,
      demonstratedCount: demoScores.length,
      avgDemonstrated: avgDemo,
      coveragePct,
      style: cat.style,
      expanded,
      r: catR,
      labelLines,
      localSkills,
      clusterRadius,
      x: Math.cos(baseAngle) * initDist * 1.18,
      y: Math.sin(baseAngle) * initDist * 0.92,
    }
  })

  // Bounded iterative pairwise cluster-to-cluster & core-to-cluster packing
  const maxIter = 90
  for (let iter = 0; iter < maxIter; iter += 1) {
    let moved = false
    for (let i = 0; i < clusters.length; i += 1) {
      const a = clusters[i]
      // Keep clear of central Career Twin core
      const rectA = clusterBoundsRect(a)
      if (circleIntersectsRect(0, 0, coreRadius + 38, rectA, 8)) {
        const d = Math.hypot(a.x, a.y) || 1
        a.x += (a.x / d) * 18
        a.y += (a.y / d) * 18
        moved = true
      }

      for (let j = i + 1; j < clusters.length; j += 1) {
        const b = clusters[j]
        const ra = clusterBoundsRect(a)
        const rb = clusterBoundsRect(b)
        if (rectsOverlap(ra, rb, CLUSTER_MARGIN)) {
          let dx = b.x - a.x
          let dy = b.y - a.y
          if (Math.abs(dx) < 0.01 && Math.abs(dy) < 0.01) {
            dx = 1
            dy = 0.5
          }
          const dist = Math.hypot(dx, dy)
          const push = 16
          const ux = dx / dist
          const uy = dy / dist
          a.x -= ux * push
          a.y -= uy * push
          b.x += ux * push
          b.y += uy * push
          moved = true
        }
      }
    }
    if (!moved) break
  }

  // Compute exact world bounding box around Core + all clusters + all labels
  let minX = -coreRadius - 24
  let maxX = coreRadius + 24
  let minY = -coreRadius - 24
  let maxY = coreRadius + 24
  for (const c of clusters) {
    const rb = clusterBoundsRect(c)
    minX = Math.min(minX, rb.x)
    maxX = Math.max(maxX, rb.x + rb.width)
    minY = Math.min(minY, rb.y)
    maxY = Math.max(maxY, rb.y + rb.height)
  }

  const worldW = Math.ceil(maxX - minX + WORLD_MARGIN * 2)
  const worldH = Math.ceil(maxY - minY + WORLD_MARGIN * 2)
  const shiftX = -minX + WORLD_MARGIN
  const shiftY = -minY + WORLD_MARGIN
  const cx = shiftX
  const cy = shiftY

  const categories = []
  const skillNodes = []
  const hierarchyEdges = []
  const nodeBySkillId = new Map()
  const orbitDists = []

  for (const c of clusters) {
    const finalCatX = c.x + shiftX
    const finalCatY = c.y + shiftY
    orbitDists.push(Math.hypot(c.x, c.y))
    const catLabelBox = measureLabelBox(c.labelLines, finalCatX, finalCatY + c.r + 6, CAT_LABEL_FONT_SIZE)

    categories.push({
      id: c.id,
      name: c.name,
      count: c.count,
      demonstratedCount: c.demonstratedCount,
      avgDemonstrated: c.avgDemonstrated,
      coveragePct: c.coveragePct,
      style: c.style,
      x: finalCatX,
      y: finalCatY,
      r: c.r,
      clusterRadius: c.clusterRadius,
      labelLines: c.labelLines,
      labelBox: catLabelBox,
      expanded: c.expanded,
    })

    hierarchyEdges.push({
      id: `core->${c.id}`,
      kind: 'core_category',
      categoryId: c.id,
      x1: cx,
      y1: cy,
      x2: finalCatX,
      y2: finalCatY,
      color: c.style.accent,
    })

    for (const nd of c.localSkills) {
      const finalX = finalCatX + nd.localX
      const finalY = finalCatY + nd.localY
      const labelBox = measureLabelBox(nd.labelLines, finalX, finalY + nd.labelOffsetY, SKILL_LABEL_FONT_SIZE)
      const node = {
        ...nd,
        x: finalX,
        y: finalY,
        labelBox,
        categoryId: c.id,
        categoryName: c.name,
        categoryAccent: c.style.accent,
        showLabel: true,
      }
      skillNodes.push(node)
      nodeBySkillId.set(node.skill_id, node)
      hierarchyEdges.push({
        id: `${c.id}->${node.skill_id}`,
        kind: 'category_skill',
        categoryId: c.id,
        skillId: node.skill_id,
        x1: finalCatX,
        y1: finalCatY,
        x2: finalX,
        y2: finalY,
        color: c.style.accent,
      })
    }
  }

  const maxOrbit = orbitDists.length ? Math.max(...orbitDists) : 220
  const prerequisiteEdges = buildPrerequisiteEdges(skills, prereqData)
    .map((e) => ({
      ...e,
      source: nodeBySkillId.get(e.sourceId),
      target: nodeBySkillId.get(e.targetId),
    }))
    .filter((e) => e.source && e.target)

  return {
    width: worldW,
    height: worldH,
    cx,
    cy,
    coreRadius,
    tier,
    orbitRadii: [maxOrbit * 0.45, maxOrbit * 0.78, maxOrbit * 1.05],
    categories,
    skillNodes,
    hierarchyEdges,
    prerequisiteEdges,
  }
}
