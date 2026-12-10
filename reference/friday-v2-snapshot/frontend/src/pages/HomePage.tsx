import { useEffect, useState } from 'react';
import { api } from '../api';
import { go } from '../lib/router';
import { Icon } from '../components/Icon';

export function HomePage({ active, onAsk }: { active: boolean; onAsk: (q: string) => void }) {
  const [examples, setExamples] = useState<string[]>([]);
  useEffect(() => { api.examples().then(setExamples).catch(() => {}); }, []);

  return (
    <section className={'view' + (active ? ' active' : '')} id="v-home">
      <div className="hero">
        <div>
          <h1>Demystify<br />BIS <span>Standards.</span></h1>
          <p>Ask in plain language. Get a cited answer in seconds, plus a knowledge graph that shows how every
            requirement, test method and standard connects.</p>
          <div className="cta">
            <button className="btn primary" onClick={() => go('chat')}>Get Started</button>
            <button className="btn ghost" onClick={() => examples[0] && onAsk(examples[0])}>See a Demo</button>
          </div>
        </div>
        <div className="card try">
          <h3>Try asking</h3>
          <p>Pick a question to start, or ask your own.</p>
          <div className="try-list">
            {examples.slice(0, 4).map((q) => (
              <button key={q} className="try-q" onClick={() => onAsk(q)}>
                <span className="ico sm"><Icon name="ask" size={17} /></span>
                <span>{q}</span>
                <span className="go"><Icon name="send" size={18} /></span>
              </button>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
