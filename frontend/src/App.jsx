import { useState, useEffect } from 'react'

const TIER_COLOUR = {
  apply_now: '#22c55e',
  stretch: '#f59e0b',
  skip: '#6b7280'
}

function ScoreList({ scores, onSelect }) {
  const tiers = ['apply_now', 'stretch', 'skip']
  const labels = { apply_now: 'Apply now', stretch: 'Stretch', skip: 'Skip' }

  return (
    <div style={{ maxWidth: '800px', margin: '0 auto', padding: '2rem', fontFamily: 'sans-serif' }}>
      <h1 style={{ fontSize: '1.5rem', fontWeight: '600', margin: '0 0 4px' }}>FitSignal</h1>
      <p style={{ color: '#6b7280', margin: '0 0 1.5rem' }}>{scores.length} jobs scored · Perth + remote</p>

      {tiers.map(tier => {
        const jobs = scores.filter(j => j.tier === tier)
        if (!jobs.length) return null
        return (
          <div key={tier} style={{ marginBottom: '1.5rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
              <span style={{ background: TIER_COLOUR[tier] + '20', color: TIER_COLOUR[tier],
                fontSize: '12px', padding: '3px 10px', borderRadius: '999px', fontWeight: '500' }}>
                {labels[tier]} · {jobs.length}
              </span>
            </div>
            <div style={{ border: '1px solid #e5e7eb', borderRadius: '12px', overflow: 'hidden' }}>
              {jobs.map((job, i) => (
                <div key={job.job_id} onClick={() => onSelect(job)}
                  style={{ display: 'flex', alignItems: 'center', gap: '12px',
                    padding: '12px 16px', cursor: 'pointer', background: 'white',
                    borderBottom: i < jobs.length - 1 ? '1px solid #e5e7eb' : 'none' }}>
                  <span style={{ fontSize: '1.1rem', fontWeight: '600', width: '32px',
                    color: TIER_COLOUR[tier] }}>{job.score}</span>
                  <div style={{ flex: 1 }}>
                    <p style={{ margin: 0, fontWeight: '500' }}>{job.title}</p>
                    <p style={{ margin: 0, fontSize: '0.8rem', color: '#6b7280' }}>{job.company} · {job.location}</p>
                  </div>
                  <span style={{ fontSize: '12px', color: '#9ca3af' }}>›</span>
                </div>
              ))}
            </div>
          </div>
        )
      })}
    </div>
  )
}

function ScoreDetail({ job, onBack }) {
  const [detail, setDetail] = useState(null)
  const [generating, setGenerating] = useState(null)
  const [generated, setGenerated] = useState(null)

  useEffect(() => {
    fetch(`http://localhost:8000/scores/devansh/${job.job_id}`)
      .then(res => res.json())
      .then(setDetail)
  }, [job.job_id])

  const generate = (type) => {
    setGenerating(type)
    setGenerated(null)
    fetch(`http://localhost:8000/generate/devansh/${job.job_id}/${type}`, { method: 'POST' })
      .then(res => res.json())
      .then(data => { setGenerated({ type, result: data.result }); setGenerating(null) })
  }

  if (!detail) return <div style={{ padding: '2rem' }}>Loading...</div>

  const verdictColour = { met: '#22c55e', partial: '#f59e0b', missing: '#ef4444' }
  const verdictIcon = { met: '✓', partial: '~', missing: '✗' }

  return (
    <div style={{ maxWidth: '800px', margin: '0 auto', padding: '2rem', fontFamily: 'sans-serif' }}>
      <button onClick={onBack} style={{ marginBottom: '1rem', cursor: 'pointer',
        background: 'none', border: '1px solid #e5e7eb', padding: '6px 12px', borderRadius: '8px' }}>
        ← Back
      </button>

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '1.5rem' }}>
        <div>
          <h2 style={{ margin: '0 0 4px', fontSize: '1.25rem' }}>{job.title}</h2>
          <p style={{ margin: 0, color: '#6b7280', fontSize: '0.9rem' }}>{job.company} · {job.location}</p>
        </div>
        <div style={{ textAlign: 'right' }}>
          <p style={{ margin: 0, fontSize: '2rem', fontWeight: '600', color: TIER_COLOUR[job.tier] }}>{job.score}</p>
          <span style={{ background: TIER_COLOUR[job.tier] + '20', color: TIER_COLOUR[job.tier],
            fontSize: '12px', padding: '3px 10px', borderRadius: '999px' }}>
            {job.tier.replace('_', ' ')}
          </span>
        </div>
      </div>

      <h3 style={{ fontSize: '0.9rem', fontWeight: '600', color: '#6b7280', marginBottom: '8px' }}>Requirement coverage</h3>
      <div style={{ border: '1px solid #e5e7eb', borderRadius: '12px', overflow: 'hidden', marginBottom: '1.5rem' }}>
        {detail.coverage.coverage.map((c, i) => (
          <div key={i} style={{ display: 'flex', gap: '10px', padding: '10px 14px',
            borderBottom: i < detail.coverage.coverage.length - 1 ? '1px solid #e5e7eb' : 'none' }}>
            <span style={{ color: verdictColour[c.verdict], fontWeight: '600', flexShrink: 0 }}>
              {verdictIcon[c.verdict]}
            </span>
            <div style={{ flex: 1 }}>
              <p style={{ margin: '0 0 2px', fontSize: '0.85rem', fontWeight: '500' }}>{c.requirement}</p>
              <p style={{ margin: 0, fontSize: '0.8rem', color: '#6b7280' }}>{c.evidence}</p>
            </div>
            <span style={{ fontSize: '11px', padding: '2px 8px', borderRadius: '999px', flexShrink: 0,
              background: verdictColour[c.verdict] + '20', color: verdictColour[c.verdict] }}>
              {c.verdict}
            </span>
          </div>
        ))}
      </div>

      <h3 style={{ fontSize: '0.9rem', fontWeight: '600', color: '#6b7280', marginBottom: '8px' }}>Application tips</h3>
      <div style={{ background: '#f9fafb', borderRadius: '12px', padding: '14px 16px', marginBottom: '1.5rem' }}>
        {detail.coverage.application_tips.map((tip, i) => (
          <div key={i} style={{ display: 'flex', gap: '10px', marginBottom: i < 2 ? '8px' : 0 }}>
            <span style={{ fontWeight: '600', color: '#6366f1', flexShrink: 0 }}>{i + 1}</span>
            <p style={{ margin: 0, fontSize: '0.85rem', color: '#4b5563', lineHeight: '1.6' }}>{tip}</p>
          </div>
        ))}
      </div>

      {detail.coverage.terminology_map?.length > 0 && (
        <>
          <h3 style={{ fontSize: '0.9rem', fontWeight: '600', color: '#6b7280', marginBottom: '8px' }}>Terminology to adopt</h3>
          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', marginBottom: '1.5rem' }}>
            {detail.coverage.terminology_map.map((t, i) => (
              <div key={i} style={{ background: '#f3f4f6', borderRadius: '8px', padding: '6px 12px',
                fontSize: '12px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <span style={{ color: '#6b7280' }}>{t.candidate_says}</span>
                <span>→</span>
                <span style={{ color: '#111827', fontWeight: '500' }}>{t.employer_says}</span>
              </div>
            ))}
          </div>
        </>
      )}

      <div style={{ display: 'flex', gap: '8px', marginBottom: '1.5rem' }}>
        <button onClick={() => generate('cover_letter')}
          style={{ padding: '8px 16px', borderRadius: '8px', cursor: 'pointer',
            background: '#6366f1', color: 'white', border: 'none', fontWeight: '500' }}>
          {generating === 'cover_letter' ? 'Generating...' : 'Generate cover letter'}
        </button>
        <button onClick={() => generate('resume_tailor')}
          style={{ padding: '8px 16px', borderRadius: '8px', cursor: 'pointer',
            background: '#f9fafb', border: '1px solid #e5e7eb', fontWeight: '500' }}>
          {generating === 'resume_tailor' ? 'Generating...' : 'Tailor resume'}
        </button>
      </div>

      {generating && (
        <div style={{ color: '#6b7280', fontSize: '0.85rem', marginBottom: '1rem' }}>
          Researching {job.company} and generating your {generating === 'cover_letter' ? 'cover letter' : 'resume brief'}... this takes about 20 seconds.
        </div>
      )}

      {generated && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
            <h3 style={{ fontSize: '0.9rem', fontWeight: '600', color: '#6b7280', margin: 0 }}>
              {generated.type === 'cover_letter' ? 'Cover letter' : 'Resume tailor brief'}
            </h3>
            <button onClick={() => navigator.clipboard.writeText(
              typeof generated.result === 'string' ? generated.result : JSON.stringify(generated.result, null, 2)
            )} style={{ fontSize: '12px', padding: '4px 10px', borderRadius: '6px',
              background: 'none', border: '1px solid #e5e7eb', cursor: 'pointer' }}>
              Copy
            </button>
          </div>
          <div style={{ background: '#f9fafb', borderRadius: '12px', padding: '1rem',
            whiteSpace: 'pre-wrap', fontSize: '0.85rem', lineHeight: '1.7', color: '#374151' }}>
            {typeof generated.result === 'string' ? generated.result : JSON.stringify(generated.result, null, 2)}
          </div>
        </div>
      )}
    </div>
  )
}

export default function App() {
  const [scores, setScores] = useState([])
  const [selectedJob, setSelectedJob] = useState(null)

  useEffect(() => {
    fetch('http://localhost:8000/scores/devansh')
      .then(res => res.json())
      .then(setScores)
  }, [])

  if (selectedJob) {
    return <ScoreDetail job={selectedJob} onBack={() => setSelectedJob(null)} />
  }

  return <ScoreList scores={scores} onSelect={setSelectedJob} />
}