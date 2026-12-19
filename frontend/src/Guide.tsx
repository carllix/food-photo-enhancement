import type { RefObject } from 'react'
import { X } from 'lucide-react'
import { STEPS } from './lib'

export function Guide({ ref }: { ref: RefObject<HTMLDialogElement | null> }) {
  const close = () => ref.current?.close()
  return (
    <dialog ref={ref} className="guide" aria-labelledby="guide-title"
      onClick={(e) => { if (e.target === e.currentTarget) close() }}>
      <div className="guide-body">
        <header className="guide-head">
          <h2 id="guide-title">How to use Menu Photo Check</h2>
          <button className="icon-button" onClick={close} aria-label="Close guide"><X size={18} /></button>
        </header>

        <section>
          <h3>Three steps</h3>
          <ol className="steps">
            {STEPS.map((step) => <li key={step.title}><strong>{step.title}</strong> {step.text}</li>)}
          </ol>
        </section>

        <section>
          <h3>What the labels mean</h3>
          <dl className="legend">
            <div><dt><span className="tag fixed">Fixed</span></dt>
              <dd>Light, contrast or color was off and has been corrected.</dd></div>
            <div><dt><span className="tag good">Good</span></dt>
              <dd>Nothing was wrong, so the photo was not changed.</dd></div>
            <div><dt><span className="tag retake">Retake</span></dt>
              <dd>The photo is blurry. Take it again, because blur cannot be fixed afterwards.</dd></div>
          </dl>
        </section>

        <section>
          <h3>What is checked</h3>
          <ul className="plain">
            <li><strong>Brightness:</strong> too dark from dim light, or too bright with white areas burned out.</li>
            <li><strong>Contrast:</strong> a flat, washed-out look.</li>
            <li><strong>Color:</strong> a yellow tint from warm lamps or a blue tint from shade.</li>
            <li><strong>Sharpness:</strong> blur from a shaking hand or missed focus. This is only flagged.</li>
          </ul>
          <p>
            Each photo is compared with a set of well-lit food photos. The score from 0 to 100 shows
            how close brightness, contrast and color are to that set. It does not rate taste, plating or framing.
          </p>
          <p>
            The small chart under each photo shows its brightness, from dark on the left to bright on the right.
            A dark photo piles up on the left. A flat photo sits in a narrow hump in the middle.
          </p>
        </section>

        <section>
          <h3>For your next photo</h3>
          <ul className="plain">
            <li>Shoot near a window in daylight, and switch off yellow ceiling lamps if you can.</li>
            <li>Hold the phone with both hands and tap the food to focus before you shoot.</li>
            <li>Let the dish fill most of the frame.</li>
          </ul>
        </section>

        <section>
          <h3>What it cannot fix</h3>
          <p>Blur, grainy noise, framing, green or pink tints, and areas that are already pure white or pure black.</p>
        </section>
      </div>
    </dialog>
  )
}
