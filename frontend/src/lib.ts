export type Status = 'waiting' | 'checking' | 'done' | 'failed'

export type Photo = {
  id: number
  file: File
  url: string
  status: Status
  result?: Enhancement
  error?: string
}

export type Verdict = 'retake' | 'fixed' | 'good'

export type Issue = 'dark' | 'bright' | 'low_contrast' | 'warm' | 'cool' | 'blurry'

export type Step = 'white_balance' | 'contrast' | 'exposure'

export type ScoreName = 'brightness' | 'contrast' | 'warmth' | 'total'

export type View = {
  image: string
  scores: Record<ScoreName, number>
  histogram: number[]
}

export type Enhancement = { issues: Issue[]; steps: Step[]; before: View; after: View }

export const ISSUES: Record<Issue, string> = {
  dark: 'Too dark',
  bright: 'Too bright',
  low_contrast: 'Flat and dull',
  warm: 'Too yellow',
  cool: 'Too blue',
  blurry: 'Blurry',
}

const PROBLEMS: Record<Issue, string> = {
  dark: 'too dark',
  bright: 'too bright',
  low_contrast: 'flat and dull',
  warm: 'too yellow',
  cool: 'too blue',
  blurry: 'blurry',
}

const FIXES: Record<Step, string> = {
  exposure: 'brightness',
  contrast: 'contrast',
  white_balance: 'color',
}

export const SCORES: { key: ScoreName; label: string }[] = [
  { key: 'brightness', label: 'Brightness' },
  { key: 'contrast', label: 'Contrast' },
  { key: 'warmth', label: 'Color' },
  { key: 'total', label: 'Overall' },
]

export const STEPS = [
  { title: 'Add your photos', text: 'Drop them anywhere on this page or click Add photos. You can add many at once.' },
  { title: 'Review each photo', text: 'Checking starts by itself. Click a photo to compare it before and after.' },
  { title: 'Download', text: 'Save one photo, or use Download all to get every checked photo in one ZIP file.' },
]

export const VERDICTS: Record<Verdict, string> = { fixed: 'Fixed', good: 'Good', retake: 'Retake' }

export const source = (image: string) => `data:image/jpeg;base64,${image}`

export function verdict(result: Enhancement): Verdict {
  if (result.issues.includes('blurry')) return 'retake'
  return result.steps.length > 0 ? 'fixed' : 'good'
}

const list = (items: string[]) =>
  items.length < 2 ? items.join('') : `${items.slice(0, -1).join(', ')} and ${items.at(-1)}`

const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1)

export function explain(result: Enhancement): string {
  const problems = result.issues.filter((issue) => issue !== 'blurry').map((issue) => PROBLEMS[issue])
  const fixes = result.steps.map((step) => FIXES[step])
  const corrected = fixes.length
    ? `${capital(list(fixes))} ${fixes.length > 1 ? 'were' : 'was'} corrected.`
    : ''
  if (verdict(result) === 'retake') {
    return ['It is blurry, and blur cannot be fixed after the photo is taken.', corrected]
      .filter(Boolean).join(' ')
  }
  if (!fixes.length) return 'Brightness, contrast and color are in the normal range, so nothing was changed.'
  return `It was ${list(problems)}. ${corrected}`
}

export const bytes = (image: string) => Uint8Array.from(atob(image), (c) => c.charCodeAt(0))

export function outputNames(photos: Photo[]): string[] {
  const seen = new Map<string, number>()
  return photos.map(({ file }) => {
    const stem = file.name.replace(/\.[^.]+$/, '') || 'photo'
    const count = seen.get(stem) ?? 0
    seen.set(stem, count + 1)
    return `${stem}${count ? `-${count + 1}` : ''}-enhanced.jpg`
  })
}

export async function enhance(photo: File): Promise<Enhancement> {
  const form = new FormData()
  form.append('photo', photo)
  let res: Response
  try {
    res = await fetch('/api/enhance', { method: 'POST', body: form })
  } catch {
    throw new Error('Cannot reach the checker. Start the backend with "uv run fastapi dev api/main.py", then try again.')
  }
  if (!res.ok) {
    const body = await res.json().catch(() => null)
    throw new Error(body?.detail ?? `The checker stopped with error ${res.status}. Try again.`)
  }
  return res.json()
}
