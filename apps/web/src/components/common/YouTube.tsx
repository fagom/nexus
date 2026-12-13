import { Play } from "lucide-react";
import { useState } from "react";

import type { Video } from "@/api/client";

/** Lite embed: a thumbnail until clicked, then the privacy-enhanced (youtube-nocookie) player. */
export function YouTube({ v }: { v: Video }) {
  const [on, setOn] = useState(false);
  const src = `https://www.youtube-nocookie.com/embed/${v.youtube_id}?autoplay=1&rel=0${v.start ? `&start=${v.start}` : ""}`;
  return (
    <figure className="overflow-hidden rounded-lg border border-border bg-card">
      <div className="relative aspect-video bg-black">
        {on ? (
          <iframe src={src} title={v.title} className="absolute inset-0 size-full" allow="autoplay; encrypted-media; picture-in-picture" allowFullScreen />
        ) : (
          <button type="button" onClick={() => setOn(true)} className="group absolute inset-0" aria-label={`Play ${v.title}`}>
            <img src={`https://i.ytimg.com/vi/${v.youtube_id}/hqdefault.jpg`} alt="" loading="lazy" className="size-full object-cover opacity-90 transition group-hover:opacity-100" />
            <span className="absolute inset-0 grid place-items-center">
              <span className="grid size-14 place-items-center rounded-full bg-black/70 text-white transition group-hover:scale-110"><Play className="size-6 fill-white" /></span>
            </span>
          </button>
        )}
      </div>
      <figcaption className="px-3 py-2">
        <p className="text-sm font-medium leading-snug">{v.title}</p>
        <p className="text-xs text-muted-foreground">{v.channel}{v.why ? ` — ${v.why}` : ""}</p>
      </figcaption>
    </figure>
  );
}
