/** A lesson's HyperFrames animation. The player is loaded only when someone opens it. */
import { useEffect, useState } from "react";

import { useTheme } from "@/lib/theme";

export function Animation({ id, title, className }: { id: string; title: string; className?: string }) {
  const [theme] = useTheme();
  const [ready, setReady] = useState(false);
  useEffect(() => {
    let live = true;
    void import("@hyperframes/player").then(() => live && setReady(true));
    return () => void (live = false);
  }, []);
  if (!ready) return <div className={className} />;
  return (
    <hyperframes-player key={`${id}-${theme}`} class={className} src={`/anim/${id}.html?theme=${theme}`} aria-label={`${title} animation`}
                        width={1280} height={720} controls autoplay muted audio-locked />
  );
}
