"""Python- and Java-track lessons, authored as one file per module: storyboard, write-up and lab together.

    === slug
    title: / level: / minutes: / summary:      goal: …   kp: …   qa: question || answer
    ref: title | url | source
    flow: kind:Label|caption > kind:Label > …      the lesson's diagram, revealed left to right
    > short | chapter | Title                      steps: following lines are paragraphs
    --- md                                         the written explanation
    --- lab                                        the .lab.py (or .lab.java) file

Sources are scripts/<track>/<module>.txt. Writes scripts/steps/<track>_<module>.txt and
content/<track>/<module>/<slug>.md and .lab.<ext>. Run this, then scripts/steps/build.py for the YAML.
"""

from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]


def lesson(track: str, module: str, block: str) -> tuple[str, str, str, str]:
    slug, _, rest = block.partition("\n")
    slug = slug.strip()
    story, _, rest = rest.partition("\n--- md\n")
    md, _, lab = rest.partition("\n--- lab\n")
    assert md.strip() and lab.strip(), slug
    header, steps = [], []
    nodes = []
    for line in story.splitlines():
        if line.startswith("flow: "):
            for i, part in enumerate(line[6:].split(" > ")):
                kind, _, label = part.partition(":")
                nodes.append((f"n{i}", kind, label))
        elif line.startswith("> "):
            steps.append([line])
        elif steps:
            steps[-1].append(line)
        elif line.strip():
            header.append(line)
    out = [f"@{track}/{module}/{slug}", *header]
    gap = 12 / max(1, len(nodes) - 1)
    for i, (nid, kind, label) in enumerate(nodes):
        out.append(f"e {nid} {kind} {round(i * gap, 1)} {1 + (i % 2) * 1.6} {label}")
    out += [f"l l{i} n{i} n{i + 1}" for i in range(len(nodes) - 1)]
    shown = 0
    for k, step in enumerate(steps):
        out.append(step[0])
        want = len(nodes) if k == len(steps) - 1 else max(1, round((k + 1) * len(nodes) / len(steps)))
        new = [n[0] for n in nodes[shown:want]]
        if new:
            out.append("+ " + " ".join(new))
            shown = want
        else:
            out.append(f"hot: n{min(k, shown - 1)}")
        if shown > 1:
            out.append(f"f: l{shown - 2}")
        out += [s for s in step[1:] if s.strip()]
    return slug, "\n".join(out), md.strip() + "\n", lab.strip() + "\n"


def main() -> None:
    for track, ext in (("python", "py"), ("java", "java"), ("git", "py"), ("claude", "py"), ("plugins", "py"), ("neovim", "py")):
        for source in sorted((HERE.parent / track).glob("*.txt")) if (HERE.parent / track).exists() else []:
            module = source.stem
            folder = ROOT / "content" / track / module
            folder.mkdir(parents=True, exist_ok=True)
            stories = []
            for block in source.read_text().split("\n=== ")[1:]:
                slug, story, md, lab = lesson(track, module, block)
                stories.append(story)
                (folder / f"{slug}.md").write_text(md)
                (folder / f"{slug}.lab.{ext}").write_text(lab)
            (ROOT / "scripts" / "steps" / f"{track}_{module}.txt").write_text("\n\n".join(stories) + "\n")
            print(track, module, len(stories))


if __name__ == "__main__":
    main()
