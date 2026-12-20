import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { ShaderBackground } from '@/components/ui/shader-background';

const FADE = 500;

export default function SplashScreen({ onStart }) {
  const [leaving, setLeaving] = useState(false);
  const [about, setAbout] = useState(false);
  const [dark] = useState(() => document.documentElement.classList.contains('dark'));

  function start() {
    setLeaving(true);
    setTimeout(onStart, FADE);
  }

  return (
    <div style={{ transitionDuration: `${FADE}ms` }}
      className={`fixed inset-0 z-[9999] flex items-end overflow-y-auto bg-white transition-opacity dark:bg-black ${leaving ? 'pointer-events-none opacity-0' : 'opacity-100'}`}>
      <ShaderBackground className="pointer-events-none fixed inset-0" light={!dark} />
      <div className="relative flex flex-col items-start gap-6 p-8 pb-24 text-black sm:p-14 sm:pb-36 dark:text-white">
        {about && (
          <p id="about" className="max-w-md text-base leading-relaxed">
            Reachly is a small CRM for cold outreach. Keep track of the businesses you contact, move them
            through your pipeline, schedule meetings and export your leads.
          </p>
        )}
        <h1 className="grain-text -ml-[0.07em] select-none text-[clamp(4.5rem,15vw,12rem)] font-semibold leading-none tracking-tight" style={{ fontFamily: "'Geist Brand', sans-serif" }}>Reachly</h1>
        <p className="-mt-2 select-none text-sm text-black/70 sm:text-base dark:text-white/70">Every lead, from first contact to closed deal.</p>
        <div className="mt-6 flex gap-3">
          <Button variant="outline" className="h-11 px-6 text-base" aria-expanded={about} aria-controls="about" onClick={() => setAbout((v) => !v)}>About</Button>
          <Button autoFocus className="h-11 px-6 text-base" onClick={start}>Get started</Button>
        </div>
      </div>
    </div>
  );
}
