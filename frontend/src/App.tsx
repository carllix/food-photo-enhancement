import { useEffect, useRef, useState } from 'react'
import { CircleHelp, Download, FolderDown, Loader2, Plus, RotateCcw, Trash2, X } from 'lucide-react'
import { Guide } from './Guide'
import { PhotoPanel } from './PhotoPanel'
import * as api from './lib'
import type { Photo } from './lib'
import { zip } from './zip'

const WORKERS = 2

function App() {
  const [photos, setPhotos] = useState<Photo[]>([])
  const [selected, setSelected] = useState<number | null>(null)
  const [dropping, setDropping] = useState(false)
  const nextId = useRef(0)
  const guide = useRef<HTMLDialogElement>(null)

  const current = photos.find((photo) => photo.id === selected) ?? null
  const result = current?.result
  const checked = photos.filter((photo) => photo.result)
  const counts = { fixed: 0, good: 0, retake: 0 }
  checked.forEach((photo) => counts[api.verdict(photo.result!)]++)
  const working = photos.filter((photo) => photo.status === 'waiting' || photo.status === 'checking').length

  const update = (id: number, change: Partial<Photo>) =>
    setPhotos((list) => list.map((p) => (p.id === id ? { ...p, ...change } : p)))

  useEffect(() => {
    const active = photos.filter((photo) => photo.status === 'checking').length
    photos.filter((photo) => photo.status === 'waiting').slice(0, WORKERS - active).forEach((photo) => {
      update(photo.id, { status: 'checking', error: undefined })
      api.enhance(photo.file)
        .then((done) => update(photo.id, { status: 'done', result: done }))
        .catch((err) => update(photo.id, {
          status: 'failed', error: err instanceof Error ? err.message : String(err),
        }))
    })
  }, [photos])

  const add = (files: FileList | null) => {
    const images = Array.from(files ?? []).filter((file) => file.type.startsWith('image/'))
    if (!images.length) return
    const added = images.map((file) => ({
      id: nextId.current++, file, url: URL.createObjectURL(file), status: 'waiting' as const,
    }))
    setPhotos((list) => [...list, ...added])
    setSelected(added[0].id)
  }

  const remove = (id: number) => {
    const index = photos.findIndex((p) => p.id === id)
    if (index < 0) return
    URL.revokeObjectURL(photos[index].url)
    const rest = photos.filter((p) => p.id !== id)
    setPhotos(rest)
    if (selected === id) setSelected((rest[index] ?? rest[index - 1])?.id ?? null)
  }

  const clear = () => {
    photos.forEach((photo) => URL.revokeObjectURL(photo.url))
    setPhotos([])
    setSelected(null)
  }

  const downloadAll = () => {
    const names = api.outputNames(checked)
    const archive = zip(checked.map((photo, i) => ({ name: names[i], data: api.bytes(photo.result!.after.image) })))
    const link = document.createElement('a')
    link.href = URL.createObjectURL(archive)
    link.download = 'menu-photos.zip'
    link.click()
    setTimeout(() => URL.revokeObjectURL(link.href), 1000)
  }

  const picker = (
    <input className="visually-hidden" type="file" accept="image/*" multiple
      onChange={(e) => { add(e.target.files); e.target.value = '' }} />
  )
  const tag = current?.result ? api.verdict(current.result) : null

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <img src="/logo.png" alt="" />
          <div>
            <h1>Menu Photo Check</h1>
            <p>Check your menu photos before you upload them.</p>
          </div>
        </div>
        <button className="button ghost" onClick={() => guide.current?.showModal()}>
          <CircleHelp size={18} /> Guide
        </button>
      </header>

      <main className={`workspace${dropping ? ' dropping' : ''}`}
        onDragOver={(e) => { e.preventDefault(); setDropping(true) }}
        onDragLeave={(e) => { if (!e.currentTarget.contains(e.relatedTarget as Node)) setDropping(false) }}
        onDrop={(e) => { e.preventDefault(); setDropping(false); add(e.dataTransfer.files) }}>

        {photos.length === 0 ? (
          <label className="empty">
            <img src="/logo.png" alt="" />
            <h2>Add your menu photos</h2>
            <p>Drop them here, or click to choose from your device. You can add many at once.</p>
            <span className="button"><Plus size={18} /> Add photos</span>
            {picker}
          </label>
        ) : (
          <div className="viewer">
            <PhotoPanel label="Before" src={current?.url ?? null} histogram={result?.before.histogram} />
            <PhotoPanel label="After" src={result ? api.source(result.after.image) : null}
              histogram={result?.after.histogram}>
              {current?.status === 'checking' && <p className="note"><Loader2 size={16} className="spin" /> Checking</p>}
              {current?.status === 'waiting' && <p className="note">Waiting for the photos before it</p>}
              {current?.status === 'failed' && <p className="note">Not checked</p>}
            </PhotoPanel>
          </div>
        )}

        {photos.length > 0 && (
          <div className="tray">
            <div className="strip" role="list" aria-label="Your photos">
              <label className="thumb-add" title="Add photos">
                <Plus size={20} /><span>Add</span>
                {picker}
              </label>
              {photos.map((photo) => {
                const label = photo.result ? api.verdict(photo.result) : null
                return (
                  <div key={photo.id} role="listitem" className={`thumb${photo.id === selected ? ' selected' : ''}`}>
                    <button className="thumb-pick" onClick={() => setSelected(photo.id)}
                      aria-pressed={photo.id === selected} title={photo.file.name}>
                      <img src={photo.url} alt={photo.file.name} />
                      {photo.status === 'checking' && <span className="tag"><Loader2 size={12} className="spin" /></span>}
                      {photo.status === 'failed' && <span className="tag failed">Error</span>}
                      {label && <span className={`tag ${label}`}>{api.VERDICTS[label]}</span>}
                    </button>
                    <button className="thumb-remove" onClick={() => remove(photo.id)}
                      aria-label={`Remove ${photo.file.name}`}><X size={12} /></button>
                  </div>
                )
              })}
            </div>
            <div className="batch">
              <p className="note" aria-live="polite">
                {working
                  ? `Checked ${photos.length - working} of ${photos.length}`
                  : `${counts.fixed} fixed, ${counts.good} good, ${counts.retake} to retake`}
              </p>
              <button className="button outline" onClick={downloadAll} disabled={!checked.length || working > 0}>
                <FolderDown size={18} /> Download all
              </button>
              <button className="button ghost" onClick={clear}><Trash2 size={18} /> Remove all</button>
            </div>
          </div>
        )}

        <aside className="side">
          {!current && (
            <section className="intro">
              <h2>How it works</h2>
              <ol className="steps">
                {api.STEPS.map((step) => <li key={step.title}><strong>{step.title}</strong> {step.text}</li>)}
              </ol>
              <button className="link" onClick={() => guide.current?.showModal()}>Read the full guide</button>
            </section>
          )}

          {current && (
            <>
              <p className="filename" title={current.file.name}>{current.file.name}</p>

              {current.status === 'failed' && (
                <section className="verdict" role="alert">
                  <h2><span className="chip failed">Error</span></h2>
                  <p>{current.error}</p>
                  <button className="button outline" onClick={() => update(current.id, { status: 'waiting' })}>
                    <RotateCcw size={18} /> Try again
                  </button>
                </section>
              )}

              {!result && current.status !== 'failed' && (
                <section className="verdict">
                  <h2><span className="chip">{current.status === 'checking' ? 'Checking' : 'In line'}</span></h2>
                  <p>Brightness, contrast, color and sharpness are being measured.</p>
                </section>
              )}

              {result && tag && (
                <>
                  <section className="verdict">
                    <h2><span className={`chip ${tag}`}>{api.VERDICTS[tag]}</span></h2>
                    <p>{api.explain(result)}</p>
                    {tag === 'retake' && <p>Hold the phone still and tap the food to focus before you shoot.</p>}
                  </section>

                  <section className="scores">
                    <table>
                      <caption>Score out of 100</caption>
                      <thead>
                        <tr><th scope="col"><span className="visually-hidden">Aspect</span></th>
                          <th scope="col">Before</th><th scope="col">After</th></tr>
                      </thead>
                      <tbody>
                        {api.SCORES.map(({ key, label }) => (
                          <tr key={key}>
                            <th scope="row">{label}</th>
                            <td>{result.before.scores[key].toFixed(0)}</td>
                            <td>{result.after.scores[key].toFixed(0)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                    <p className="note">Compared with well-lit food photos. Sharpness is not scored.</p>
                  </section>

                  <div className="side-actions">
                    <a className={`button${tag === 'retake' ? ' outline' : ''}`} href={api.source(result.after.image)}
                      download={api.outputNames([current])[0]}>
                      <Download size={18} /> {tag === 'retake' ? 'Download anyway' : 'Download this photo'}
                    </a>
                    <button className="button ghost" onClick={() => remove(current.id)}>
                      <Trash2 size={18} /> Remove
                    </button>
                  </div>
                </>
              )}
            </>
          )}
        </aside>
      </main>

      <Guide ref={guide} />
    </div>
  )
}

export default App
