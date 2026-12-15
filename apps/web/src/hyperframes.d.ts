import type { DetailedHTMLProps, HTMLAttributes } from "react";

declare module "react" {
  namespace JSX {
    interface IntrinsicElements {
      "hyperframes-player": DetailedHTMLProps<HTMLAttributes<HTMLElement>, HTMLElement> & {
        class?: string; src: string; width?: number; height?: number; controls?: boolean; autoplay?: boolean; muted?: boolean; "audio-locked"?: boolean;
      };
    }
  }
}
