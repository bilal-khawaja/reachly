import { useState } from 'react';
import { ScrollArea, ScrollBar } from '@/components/ui/scroll-area';

// Table scroller with fading shadows at the top / bottom while there are more rows that way.
export default function FadeScroll({ children, onElement }) {
  const [fade, setFade] = useState({ top: false, bottom: false });
  const update = (el) => {
    const top = el.scrollTop > 2, bottom = el.scrollTop + el.clientHeight < el.scrollHeight - 2;
    setFade((f) => (f.top === top && f.bottom === bottom ? f : { top, bottom }));
  };
  return (
    <div className="relative" onScrollCapture={(e) => update(e.target)}
      ref={(el) => { onElement?.(el); const vp = el?.querySelector('[data-slot=scroll-area-viewport]'); if (vp) update(vp); }}>
      <ScrollArea className="max-h-[70vh] [&>[data-slot=scroll-area-viewport]]:max-h-[70vh]">
        {children}
        <ScrollBar orientation="horizontal" />
      </ScrollArea>
      <div aria-hidden className={`pointer-events-none absolute inset-x-0 top-10 z-20 h-8 bg-gradient-to-b from-card to-transparent transition-opacity ${fade.top ? 'opacity-100' : 'opacity-0'}`} />
      <div aria-hidden className={`pointer-events-none absolute inset-x-0 bottom-0 z-20 h-8 rounded-b-lg bg-gradient-to-t from-card to-transparent transition-opacity ${fade.bottom ? 'opacity-100' : 'opacity-0'}`} />
    </div>
  );
}
