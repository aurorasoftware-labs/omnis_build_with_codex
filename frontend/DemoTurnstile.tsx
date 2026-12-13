import { useEffect, useRef, useState } from 'react';

type TurnstileApi = {
  render(element: HTMLElement, options: {
    sitekey: string;
    action: string;
    appearance: 'interaction-only';
    size: 'flexible';
    'response-field': false;
    callback: (token: string) => void;
    'expired-callback': () => void;
    'error-callback': () => void;
  }): string;
  remove(id: string): void;
};

type TurnstileWindow = Window & { turnstile?: TurnstileApi };
let scriptLoad: Promise<TurnstileApi> | undefined;

function loadTurnstile() {
  const browser = window as TurnstileWindow;
  if (!scriptLoad) {
    scriptLoad = new Promise<TurnstileApi>((resolve, reject) => {
      const script = document.createElement('script');
      const fail = () => {
        scriptLoad = undefined;
        script.remove();
        reject(new Error('Could not load the human check.'));
      };
      script.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
      script.async = true;
      script.onload = () => browser.turnstile ? resolve(browser.turnstile) : fail();
      script.onerror = fail;
      document.head.append(script);
    });
  }
  return scriptLoad;
}

export default function DemoTurnstile({ siteKey, onToken }: { siteKey: string; onToken: (token: string) => void }) {
  const host = useRef<HTMLDivElement>(null);
  const [error, setError] = useState('');
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    let remove: (() => void) | undefined;
    const container = host.current;
    if (!container) return;
    void loadTurnstile().then(widget => {
      if (!active) return;
      const id = widget.render(container, {
        sitekey: siteKey,
        action: 'omnis_live_demo',
        appearance: 'interaction-only',
        size: 'flexible',
        'response-field': false,
        callback: token => { if (active) { setError(''); onToken(token); } },
        'expired-callback': () => { if (active) onToken(''); },
        'error-callback': () => { if (active) { onToken(''); setError('The human check did not finish.'); } },
      });
      remove = () => widget.remove(id);
    }).catch(() => { if (active) setError('Could not load the human check.'); });
    return () => { active = false; remove?.(); };
  }, [siteKey, onToken, attempt]);

  return <div>
    <div ref={host} />
    {error && <div role="status">
      <p>{error}</p>
      <button type="button" className="button ghost" onClick={() => { setError(''); onToken(''); setAttempt(attempt + 1); }}>Retry human check</button>
    </div>}
  </div>;
}
