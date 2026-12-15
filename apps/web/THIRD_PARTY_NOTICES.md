# Third-party notices

## Paperclip (MIT)

The design tokens in `src/index.css` (marked section), `src/motion-tokens.css`, and the primitives in
`src/components/ui/` are copied from [Paperclip](https://github.com/paperclipai/paperclip)
(`ui/src/`), Copyright (c) 2025 Paperclip AI, under the MIT License. The full license text is in
`PAPERCLIP_LICENSE.txt`. Nexus's changes: its own accent and chapter colours appended to `index.css`; the
analytics import in `input.tsx` replaced with a local constant.

## Fonts (SIL Open Font License 1.1)

`public/fonts/` contains Inter (Rasmus Andersson) and Paper Mono, redistributed from Paperclip under
the OFL. See `public/fonts/NOTICE.md` and `public/fonts/PaperMono-OFL.txt`.

## HyperFrames (Apache 2.0)

The lesson animations are played by [`@hyperframes/player`](https://github.com/heygen-com/hyperframes),
and its runtime is copied into each built site under `anim/_/`. The animations themselves
(`content/**/*.anim.js`) and the kit in `anim-kit/` are Nexus's own.
