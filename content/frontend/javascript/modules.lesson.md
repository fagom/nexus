---
title: Modules and what a bundler does
level: intermediate
minutes: 12
summary: import and export divide code into files. A bundler puts it back together again so that browsers get it quickly. What's in there decides how fast your page starts.
outcomes:
  - Use import and export, and know what a module guarantees
  - Explain tree shaking, code splitting and hashes in file names
  - Look into a bundle and find what's too large
key_points:
  - A module runs once, however often it's imported.
  - Named exports are easier to rename, find and leave out.
  - import() loads a part only when it's needed.
  - Every dependency is paid for by your users, with each visit.
references:
  - {kind: docs, title: JavaScript modules, url: "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Modules", source: MDN, minutes: 33, why: "What the browser can do with modules on its own, without any tools."}
  - {kind: article, title: Modules, url: "https://javascript.info/modules", source: javascript.info, why: "Three short chapters with exercises."}
  - {kind: video, title: "Tree Shaking and Code Splitting Explained", url: "https://www.youtube.com/watch?v=_0ZFrMWsWZY", source: Syntax, minutes: 6, why: "The two terms that get mixed up most, in under six minutes."}
interview:
  - q: What's the difference between tree shaking and code splitting?
    level: intermediate
    a: Tree shaking leaves out what nobody uses. Code splitting divides what's used into several files, so that a page only loads what it needs at the moment. The first makes the total smaller, and the second the beginning. You need both.
  - q: What's the difference between CommonJS and ES modules?
    level: intermediate
    a: CommonJS with require comes from Node, loads at run time and can stand anywhere, in an if for instance. ES modules have fixed imports at the top that can be analysed without running the code. That's why tree shaking works with them. They're live bindings, load asynchronously, and are the standard in browsers and in Node today.
---
A cookery book with 400 recipes. Today you want to make pancakes. Do you carry the whole book into the kitchen? You tear out the page (please not really). And if you need the recipe for the sauce later, you go and get it.

For a long time, web pages carried in the whole book, every time.

## Import and export

```js
// price.js
export const VAT = 0.2
export function gross(net) { return Math.round(net * (1 + VAT)) }

// cart.js
import { gross } from './price.js'
```

What a module guarantees:

- **Its own scope.** Nothing leaks out unless you export it.
- **It runs once**, at the first import. After that, everyone gets the same one. So a `const cache = new Map()` in a module is shared by all. Handy, and dangerous on a server, where all the **users** share it.
- **Imports are at the top and are fixed.** So a tool can see who needs what, without running anything.

Named exports (`export function gross`) are usually better than `export default`. With default, everyone gives it a different name, your editor can't rename it reliably, and nobody finds it when searching.

:::note
kind: warning
title: In a circle
text: |
  A imports B, and B imports A. Often that works, and then after a harmless change it says "Cannot access 'x' before initialization". While B was being started, A wasn't finished yet. Put the shared part in a third file. A linter finds such circles (`import/no-cycle`).
:::

## What the bundler does

Browsers can use modules directly. But 800 small files mean waiting 800 times, and each only says after loading what **it** needs. So tools like Vite (with Rolldown underneath), Next.js or esbuild put them together:

:::slides
title: From 800 files to 4
nodes:
  s: doc 0,1.6 Source | 800 files
  g: worker 4.6,1.6 Bundler
  a: doc 9.4,0 index | always
  b: doc 9.4,1.6 cart | on its page
  c: doc 9.4,3.2 chart | on click
  u: client 14,1.6 Browser
frames:
  - title: Follow the imports
    text: "The bundler begins with your start file and follows every import. So it knows the whole tree, including what nobody ever imports."
    links: ["s ~> g"]
    hot: [g]
  - title: Put together and split up
    text: "What's always needed goes into one file. Pages and heavy parts get files of their own."
    links: ["s -> g", "g ~> a", "g ~> b", "g ~> c"]
  - title: The start page
    text: "Only loads index. The cart and the chart don't cost anything yet."
    links: ["a ~> u"]
    hot: [a]
  - title: Later
    text: "A click on \"Statistics\", and only now does the chart come."
    links: ["c ~> u"]
    hot: [c]
:::

:::compare
tabs:
  - label: Tree shaking
    text: |
      You import `gross`, and nobody uses the other 40 functions in the file? They're left out.

      Only works with `import`, not with `require`. And only if the bundler can be certain that leaving something out has no consequences. Libraries promise that with `"sideEffects": false` in their package.json.
  - label: Code splitting
    text: |
      ```js
      const { drawChart } = await import('./chart.js')
      ```
      With brackets, `import()` is a function that returns a promise. The bundler makes a **file of its own** out of it. Whoever never opens the chart never loads it.

      The most natural border is the **route**: one file per page.
  - label: Minify
    text: |
      `calculateTotalPrice` becomes `a`, comments and spaces disappear. The server then also compresses it (Brotli). Together, it's often less than a quarter of the original.
:::

At the end there are files such as `index-B7fK2x.js`. The random-looking part is a **hash** of the contents. If anything changes, the name changes too. So the browser may keep the old file for ever, and still never shows an old version. Only the HTML is always fetched fresh, as it says which files belong together.

## What's in it?

:::bars
title: Median web page, July 2025
unit: " KB"
caption: "Source: HTTP Archive, Web Almanac 2025, home pages. In 2015 the mobile page was at 845 KB. Phones in ordinary people's pockets haven't become that much faster."
items:
  - {label: Mobile, value: 2362}
  - {label: "Mobile, 2015", value: 845}
:::

JavaScript is the most expensive kind of byte. A picture of 200 KB is simply shown. 200 KB of script has to be loaded, unpacked, read, compiled and **run**, on the main thread, during which nothing else works.

A look inside (`rollup-plugin-visualizer`, or the bundle analyser of your framework) nearly always turns up something:

:::sort
prompt: What do you do?
buckets: [Replace or remove, Load later, Leave it]
items:
  - {text: "A date library with all the languages, for one single format", into: Replace or remove, why: "Intl.DateTimeFormat is already in the browser."}
  - {text: "An editor with 900 KB on a page that 3 percent use", into: Load later, why: "import() on the first click."}
  - {text: "React itself", into: Leave it, why: "Needed everywhere, and it's in the cache."}
  - {text: "Two versions of the same library", into: Replace or remove, why: "npm ls shows who's bringing in the second."}
  - {text: "All 1,500 icons, though 20 are used", into: Replace or remove, why: "Import them individually, so that tree shaking works."}
:::

## Too many pieces?

If page A loads file B, which then says that it needs C, that's a **waterfall**: each step costs a round trip. Good bundlers write in the HTML what will be needed straight away (`modulepreload`). When you split something yourself, load it a little ahead, for instance when the pointer moves over the link.

And split at real borders. A hundred pieces of 2 KB are worse than ten of 20.

:::quiz
questions:
  - q: "Ten files import settings.js, in which there's a console.log at the top. How often does it appear?"
    options: ["Once", "Ten times", "Never", "Depends on the order"]
    answer: 1
    why: A module runs at its first import. The rest get the finished one.
  - q: "Why is there a hash in index-B7fK2x.js?"
    options: ["For encryption", "Against copying", "So that a new content gets a new name, and the old one may be cached for ever", "To make it shorter"]
    answer: 3
    why: That way fast and up to date aren't in contradiction.
  - q: "Which one makes the first loading of the start page smaller, without a feature being lost?"
    options: ["export default instead of names", "Loading the admin area with import()", "require instead of import", "More comments"]
    answer: 2
    why: It ends up in a file of its own that only administrators fetch.
:::

:::video
youtube_id: _0ZFrMWsWZY
title: Tree Shaking and Code Splitting Explained | Syntax STUMP'D
channel: Syntax
minutes: 6
why: "Two experienced developers explain both terms to each other, as in an interview."
:::

:::think
prompt: |
  After a deployment some users report: "Loading chunk failed." It only affects people who had the page open for a while. What's happened, and what are two ways of dealing with it?
answer: |
  Their open page is the **old** version. It knows that the chart is in `chart-a81.js`. With the deployment, that file was replaced by `chart-c44.js`. When they click on it now, there's a 404. (Even nastier: some servers answer every unknown path with `index.html` and status 200. Then there's an error about a "wrong MIME type".) First way: **keep** old files for some days. With a CDN or storage, you simply don't delete. It costs next to nothing. Second way: catch the error at `import()`, and reload the page once, with a marker, so that it doesn't end in a loop. Best do both. And the same thing applies to APIs: for some hours after each deployment, old frontends talk to your new backend.
:::
