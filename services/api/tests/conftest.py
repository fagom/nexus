import os
import shutil
import subprocess

import pytest

# Tests never send traces, whatever services/api/.env says.
os.environ["NEXUS_LANGFUSE_HOST"] = ""
# Nor do they pick up the sign-in secret from .env; tests that need sign-in set it up themselves.
os.environ["NEXUS_AUTH_SECRET"] = ""

from nexus.content import Content
from nexus.planner import Catalog
from nexus.settings import get_settings


def _docker_up() -> bool:
    if not shutil.which("docker"):
        return False
    return subprocess.run(["docker", "info"], capture_output=True).returncode == 0


def pytest_collection_modifyitems(config, items):
    if not _docker_up():
        skip = pytest.mark.skip(reason="Docker is not running")
        for it in items:
            if "docker" in it.keywords:
                it.add_marker(skip)


@pytest.fixture(scope="session")
def content() -> Content:
    return Content(get_settings().content_dir)


@pytest.fixture(scope="session")
def catalog(content) -> Catalog:
    mods = {}
    for t in content.tracks:
        for m in t.modules:
            mods[f"{t.id}/{m.slug}"] = [(f"{t.id}/{m.slug}/{s}", content.lessons[f"{t.id}/{m.slug}/{s}"].title,
                                         content.lessons[f"{t.id}/{m.slug}/{s}"].minutes) for s in m.lessons]
    probs = {k: (p.title, p.difficulty, list(p.topics)) for k, p in content.problems.items()}
    lists = {l.id: list(l.slugs) for l in content.lists}
    ints = {k: v.title for k, v in content.interviews.items()}
    labs = {k: (v["title"], v["minutes"]) for k, v in content.labs.items()}
    return Catalog(mods, probs, lists, ints, labs)
