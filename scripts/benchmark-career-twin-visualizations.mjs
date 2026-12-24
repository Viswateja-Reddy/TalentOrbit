/**
 * Phase 11.2 real geometric collision & completeness benchmark for Skill Galaxy.
 *
 * Usage:
 *   node scripts/benchmark-career-twin-visualizations.mjs
 */

import fs from 'node:fs'
import path from 'node:path'
import { performance } from 'node:perf_hooks'
import { fileURLToPath } from 'node:url'
import {
  computeGalaxyLayout,
  detectLayoutCollisions,
} from '../frontend/src/utils/skillGalaxyLayout.js'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const prereqPath = path.resolve(__dirname, '../data/knowledge_base/skill_prerequisites.json')
const prereqData = JSON.parse(fs.readFileSync(prereqPath, 'utf-8'))

const CATEGORIES = [
  'Cloud and DevOps',
  'Programming Languages',
  'Web Development',
  'Databases',
  'Computer Science',
  'Embedded and IoT',
  'Development Tools',
  'Backend Development',
  'Artificial Intelligence',
  'Cybersecurity',
]

function buildScreenshot17Scenario() {
  return [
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
}

function buildSyntheticSkills(n) {
  const list = []
  for (let i = 0; i < n; i += 1) {
    list.push({
      skill_id: `syn-${i}`,
      canonical_name: `Skill ${i + 1}`,
      category: CATEGORIES[i % CATEGORIES.length],
      demonstrated_score: i % 3 === 0 ? null : (i * 19) % 101,
      estimated_score: 40 + (i % 55),
      confidence_score: i % 3 === 0 ? 10 : 40 + (i % 55),
    })
  }
  return list
}

function runScenario(label, skills) {
  const t0 = performance.now()
  const layout = computeGalaxyLayout({ skills, prereqData, width: 1200, height: 700 })
  const elapsedMs = +(performance.now() - t0).toFixed(3)
  const layout2 = computeGalaxyLayout({ skills, prereqData, width: 1200, height: 700 })
  const cols = detectLayoutCollisions(layout)

  const deterministic =
    layout.skillNodes.length === layout2.skillNodes.length &&
    layout.skillNodes.every((nd, i) => nd.x === layout2.skillNodes[i].x && nd.y === layout2.skillNodes[i].y)
  const allVisible = layout.skillNodes.length === skills.length
  const passed = cols.totalCollisions === 0 && deterministic && allVisible

  return {
    scenario: label,
    skills: skills.length,
    renderedNodes: layout.skillNodes.length,
    categories: layout.categories.length,
    world: `${layout.width}x${layout.height}`,
    nodeNode: cols.nodeNode,
    labelLabel: cols.labelLabel,
    nodeLabel: cols.nodeLabel,
    boundaryClipped: cols.boundaryClipped,
    allVisible,
    deterministic,
    layoutMs: elapsedMs,
    passed,
  }
}

const results = []
results.push(runScenario('screenshot_17_skills_10_cats', buildScreenshot17Scenario()))

const COUNTS = [0, 1, 2, 3, 5, 10, 17, 20, 25, 50, 75, 100, 150, 250, 500]
for (const n of COUNTS) {
  results.push(runScenario(`synthetic_${n}`, buildSyntheticSkills(n)))
}

const failures = results.filter((r) => !r.passed).length
console.log(JSON.stringify({ benchmark: 'phase_11_2_collision_free_galaxy', total: results.length, failures, results }, null, 2))
if (failures > 0) process.exit(1)
