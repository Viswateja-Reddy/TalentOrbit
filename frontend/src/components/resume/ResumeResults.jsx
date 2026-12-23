import {
  Award,
  Briefcase,
  CheckCircle2,
  FolderGit2,
  GraduationCap,
  Lightbulb,
  RefreshCw,
} from 'lucide-react'
import Badge from '../common/Badge.jsx'
import Button from '../common/Button.jsx'

export default function ResumeResults({ detail, onOpenSync }) {
  const result = detail?.analysis_result
  if (!result) return null

  const techSkills = result.technical_skills || []
  const softSkills = result.soft_skills || []
  const education = result.education || []
  const experience = result.experience || []
  const projects = result.projects || []
  const certifications = result.certifications || []
  const achievements = result.achievements || []
  const suggestions = result.improvement_suggestions || []
  const warnings = result.extraction_warnings || []

  const groupedSkills = techSkills.reduce((acc, skill) => {
    const cat = skill.category || 'Other Technical'
    if (!acc[cat]) acc[cat] = []
    acc[cat].push(skill)
    return acc
  }, {})

  return (
    <div className="space-y-6">
      {/* Overview */}
      <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="truncate font-heading text-xl font-bold text-[var(--to-text)]">
                {detail.original_filename}
              </h2>
              <Badge variant={detail.sync_status === 'synchronized' ? 'success' : 'primary'}>
                {detail.sync_status === 'synchronized' ? 'Synced' : 'Analyzed'}
              </Badge>
            </div>
            {result.professional_summary && (
              <p className="mt-2 max-w-3xl text-sm leading-relaxed text-[var(--to-text-secondary)]">
                {result.professional_summary}
              </p>
            )}
          </div>
          <Button onClick={onOpenSync} className="shrink-0">
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
            Review profile updates
          </Button>
        </div>

        <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
          {[
            { label: 'Skills extracted', value: techSkills.length },
            { label: 'Projects', value: projects.length },
            { label: 'Experience', value: experience.length },
            { label: 'Certifications', value: certifications.length },
          ].map((stat) => (
            <div
              key={stat.label}
              className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3.5"
            >
              <p className="font-heading text-2xl font-bold text-[var(--to-text)]">{stat.value}</p>
              <p className="text-xs text-[var(--to-text-muted)]">{stat.label}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Extracted Skills */}
      <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6">
        <h3 className="font-heading text-lg font-semibold text-[var(--to-text)]">
          Extracted skills
        </h3>
        <p className="mt-1 text-xs text-[var(--to-text-muted)]">
          Skills listed or demonstrated in your resume. Mentioned skills are not automatically rated for proficiency.
        </p>

        {techSkills.length === 0 ? (
          <p className="mt-4 text-sm text-[var(--to-text-muted)]">No technical skills extracted.</p>
        ) : (
          <div className="mt-4 space-y-4">
            {Object.entries(groupedSkills).map(([category, items]) => (
              <div key={category}>
                <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-[var(--to-text-muted)]">
                  {category}
                </p>
                <div className="flex flex-wrap gap-2">
                  {items.map((skill) => (
                    <span
                      key={skill.normalized_name || skill.name}
                      title={skill.evidence_text ? `Evidence: ${skill.evidence_text}` : undefined}
                      className="inline-flex items-center gap-1.5 rounded-full border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-1 text-xs font-medium text-[var(--to-text)]"
                    >
                      {skill.name}
                      {skill.evidence_verified === false && (
                        <span className="text-[var(--to-warning)]">· Needs review</span>
                      )}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}

        {softSkills.length > 0 && (
          <div className="mt-5 border-t border-[var(--to-border)] pt-4">
            <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-[var(--to-text-muted)]">
              Soft skills
            </p>
            <div className="flex flex-wrap gap-2">
              {softSkills.map((s) => (
                <Badge key={s.normalized_name || s.name} variant="neutral">
                  {s.name}
                </Badge>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* Education & Experience */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6">
          <div className="flex items-center gap-2">
            <GraduationCap className="h-4 w-4 text-[var(--to-primary)]" aria-hidden="true" />
            <h3 className="font-heading text-base font-semibold text-[var(--to-text)]">Education</h3>
          </div>
          {education.length === 0 ? (
            <p className="mt-3 text-sm text-[var(--to-text-muted)]">No education entries found.</p>
          ) : (
            <ul className="mt-4 space-y-3">
              {education.map((edu, i) => (
                <li key={i} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4 text-sm">
                  <p className="font-semibold text-[var(--to-text)]">
                    {edu.degree || 'Degree not specified'}
                    {edu.branch ? ` · ${edu.branch}` : ''}
                  </p>
                  <p className="text-[var(--to-text-secondary)]">
                    {edu.institution || 'Institution not specified'}
                  </p>
                  <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-[var(--to-text-muted)]">
                    {(edu.start_year || edu.end_year) && (
                      <span className="rounded-md bg-[var(--to-surface-elevated)] px-2 py-0.5 font-medium text-[var(--to-text-secondary)]">
                        {edu.start_year || '—'} – {edu.end_year || '—'}
                      </span>
                    )}
                    {edu.grade_value !== null && edu.grade_value !== undefined && (
                      <span className="rounded-md bg-[var(--to-primary-soft)] px-2 py-0.5 font-medium text-[var(--to-primary)]">
                        {edu.grade_type === 'percentage'
                          ? `${edu.grade_value}%`
                          : `${edu.grade_value} ${edu.grade_type?.toUpperCase() || ''}`.trim()}
                      </span>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6">
          <div className="flex items-center gap-2">
            <Briefcase className="h-4 w-4 text-[var(--to-accent)]" aria-hidden="true" />
            <h3 className="font-heading text-base font-semibold text-[var(--to-text)]">
              Experience &amp; internships
            </h3>
          </div>
          {experience.length === 0 ? (
            <p className="mt-3 text-sm text-[var(--to-text-muted)]">
              No work experience listed (great for a fresher profile).
            </p>
          ) : (
            <ul className="mt-4 space-y-3">
              {experience.map((exp, i) => (
                <li key={i} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4 text-sm">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="font-semibold text-[var(--to-text)]">
                      {exp.role || 'Role'} · {exp.organization || 'Organization'}
                    </p>
                    {exp.employment_type && (
                      <Badge variant={exp.employment_type === 'internship' ? 'teal' : 'neutral'}>
                        {exp.employment_type.replace('_', ' ')}
                      </Badge>
                    )}
                  </div>
                  {(exp.start_date || exp.end_date || exp.is_current) && (
                    <p className="mt-1 text-xs text-[var(--to-text-muted)]">
                      {exp.start_date || '—'} – {exp.is_current ? 'Present' : exp.end_date || '—'}
                    </p>
                  )}
                  {exp.responsibilities?.length > 0 && (
                    <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-[var(--to-text-secondary)]">
                      {exp.responsibilities.map((r, j) => (
                        <li key={j}>{r}</li>
                      ))}
                    </ul>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      {/* Projects & Certifications */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6">
          <div className="flex items-center gap-2">
            <FolderGit2 className="h-4 w-4 text-[var(--to-primary)]" aria-hidden="true" />
            <h3 className="font-heading text-base font-semibold text-[var(--to-text)]">Projects</h3>
          </div>
          {projects.length === 0 ? (
            <p className="mt-3 text-sm text-[var(--to-text-muted)]">No projects extracted.</p>
          ) : (
            <ul className="mt-4 space-y-3">
              {projects.map((p, i) => (
                <li key={i} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4 text-sm">
                  <p className="font-semibold text-[var(--to-text)]">{p.title || 'Untitled project'}</p>
                  {p.description && (
                    <p className="mt-1 text-xs leading-relaxed text-[var(--to-text-secondary)]">
                      {p.description}
                    </p>
                  )}
                  {p.technologies?.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {p.technologies.map((t) => (
                        <Badge key={t} variant="neutral">
                          {t}
                        </Badge>
                      ))}
                    </div>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6">
          <div className="flex items-center gap-2">
            <Award className="h-4 w-4 text-[var(--to-accent)]" aria-hidden="true" />
            <h3 className="font-heading text-base font-semibold text-[var(--to-text)]">
              Certifications &amp; achievements
            </h3>
          </div>
          {certifications.length === 0 && achievements.length === 0 ? (
            <p className="mt-3 text-sm text-[var(--to-text-muted)]">None listed in resume.</p>
          ) : (
            <div className="mt-4 space-y-3">
              {certifications.map((c, i) => (
                <div key={i} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3 text-sm">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="font-medium text-[var(--to-text)]">{c.name}</p>
                    {c.distinction && <Badge variant="teal">{c.distinction}</Badge>}
                  </div>
                  <p className="mt-0.5 text-xs text-[var(--to-text-muted)]">
                    {[c.issuer, c.score ? `Score: ${c.score}` : null, c.issued_date]
                      .filter(Boolean)
                      .join(' · ') || 'Details not specified'}
                  </p>
                </div>
              ))}
              {achievements.length > 0 && (
                <ul className="space-y-1.5 pt-2 text-xs text-[var(--to-text-secondary)]">
                  {achievements.map((a, i) => (
                    <li key={i} className="flex items-start gap-2">
                      <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--to-success)]" aria-hidden="true" />
                      <span>{a}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </section>
      </div>

      {/* Improvement Suggestions */}
      {suggestions.length > 0 && (
        <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6">
          <div className="flex items-center gap-2">
            <Lightbulb className="h-4 w-4 text-[var(--to-warning)]" aria-hidden="true" />
            <h3 className="font-heading text-base font-semibold text-[var(--to-text)]">
              Improvement suggestions
            </h3>
          </div>
          <ul className="mt-4 space-y-3">
            {suggestions.map((s, i) => (
              <li key={i} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4 text-sm">
                <p className="font-semibold text-[var(--to-text)]">{s.section}</p>
                {s.observation && (
                  <p className="mt-1 text-xs text-[var(--to-text-muted)]">{s.observation}</p>
                )}
                {s.recommendation && (
                  <p className="mt-1 text-sm text-[var(--to-text-secondary)]">{s.recommendation}</p>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}

      {warnings.length > 0 && (
        <section className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900 dark:border-amber-500/30 dark:bg-amber-950/30 dark:text-amber-200">
          <p className="font-semibold">Notes from review</p>
          <ul className="mt-1.5 list-disc space-y-1 pl-4">
            {warnings.map((w, i) => (
              <li key={i}>{w}</li>
            ))}
          </ul>
        </section>
      )}
    </div>
  )
}
