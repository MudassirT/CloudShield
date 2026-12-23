import { Info } from 'lucide-react'

export function AboutPage() {
  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <Info className="h-6 w-6 text-cyan-400" />
          About &amp; Limitations
        </h1>
        <p className="text-sm text-slate-300 mt-1">
          Transparent boundaries of the CloudShield prototype and the research paper behind it.
        </p>
      </div>

      <div className="glass rounded-xl p-5 space-y-3 text-sm text-slate-200 leading-relaxed">
        <h2 className="font-semibold text-white">What this is (and is not)</h2>
        <ul className="list-disc pl-5 space-y-1.5 text-xs text-slate-300">
          <li>The paper&apos;s two-tier architecture is a <strong>conceptual proposal</strong> that was not experimentally validated in the original review paper. This site is a <strong>first prototype</strong>, not proof that it works in production clouds.</li>
          <li>All traffic shown in the Live Lab is a <strong>replay of recorded public benchmark datasets</strong> (CICIDS2017 / CSE-CIC-IDS2018), never live cloud traffic.</li>
          <li>Tenant names (FinTech Corp, E-Health Clinic, SaaS Retail) are <strong>simulated</strong> for demonstration.</li>
          <li>No attack tool is included. &ldquo;Attack&rdquo; buttons only replay labelled records from the test set.</li>
          <li>Adversarial testing and concept-drift simulation (Protocol Step 6) are not yet implemented.</li>
          <li>Reported figures in the Research page&apos;s Table III preserve every <code>†</code> (not verified against full paper) and <code>Not confirmed</code> mark exactly as written in the paper.</li>
        </ul>
      </div>

      <div className="glass rounded-xl p-5 space-y-2 text-xs text-slate-300 leading-relaxed">
        <h2 className="text-sm font-semibold text-white">AI Assistance Acknowledgment</h2>
        <p>
          <strong>Research paper:</strong> An AI assistant (Claude, Anthropic) helped organise the literature list, draft the text, and format the paper, with instructor permission. The author reviewed the content and is responsible for it.
        </p>
        <p>
          <strong>This website:</strong> Built with AI assistance under the author&apos;s supervision as a BS Computer Science &amp; DevOps learning project.
        </p>
      </div>
    </div>
  )
}
