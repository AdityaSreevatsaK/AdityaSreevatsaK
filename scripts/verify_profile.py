"""Read-only, offline validation of the public profile content and assets."""

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse
import re

ROOT = Path(__file__).resolve().parents[1]
COMET_BASE = (
    "https://raw.githubusercontent.com/AdityaSreevatsaK/GitHub-Constellation/"
    "master/assets/real/AdityaSreevatsaK/"
)
REMOTE_IMAGES = {
    COMET_BASE + "comet-night-animated.svg",
    COMET_BASE + "comet-paper-animated.svg",
    COMET_BASE + "comet-night-still.svg",
    COMET_BASE + "comet-paper-still.svg",
}


class TagCollector(HTMLParser):
    """Collect start tags; names are lowercased and any quoting is accepted."""

    def __init__(self) -> None:
        super().__init__()
        self.tags: list[tuple[str, list[tuple[str, str | None]]]] = []

    def handle_starttag(self, tag, attrs) -> None:
        self.tags.append((tag, attrs))


def verify_images(readme: str) -> None:
    collector = TagCollector()
    collector.feed(readme)
    collector.close()
    images = [dict(attrs) for tag, attrs in collector.tags if tag == "img"]
    assert len(images) == 2, f"Expected two images, found {len(images)}"
    for image in images:
        assert image.get("src"), "Image without src"
        assert image.get("alt"), f"Image without alt text: {image['src']}"

    # Comments and raw-text elements can hide tags from the parser.
    parsed = [tag for tag, _ in collector.tags if tag in ("img", "source")]
    raw = re.findall(r"<(?:img|source)\b", readme, re.I)
    assert len(parsed) == len(raw), "Image markup hidden from the parser"
    assert "![" not in readme, "Markdown images bypass the image checks"

    remote = set()
    for _, attrs in collector.tags:
        for name, value in attrs:
            if name not in ("src", "srcset"):
                continue
            if value in REMOTE_IMAGES:
                remote.add(value)
                continue
            assert name == "src" and value, f"Unapproved srcset: {value}"
            # Anything not approved above must be a local file, so other URLs fail.
            path = Path(unquote(value))
            assert not path.is_absolute() and ".." not in path.parts, value
            assert (ROOT / path).is_file(), f"Unapproved or missing image: {value}"
    assert remote == REMOTE_IMAGES, f"Missing: {REMOTE_IMAGES - remote}"


def verify() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for title in [
        "Selected Engineering Projects",
        "Engineering Focus",
        "Core Expertise",
        "Tools & Technologies",
        "Research & Prototypes",
        "GitHub Activity",
    ]:
        assert readme.count("## " + title) == 0 or readme.count(title) == 1, title
        assert readme.count(title) == 1, f"Missing or repeated section: {title}"

    assert "Senior AI Engineer" in readme
    assert "engineering-accelerator/tree/dev" in readme
    assert "not a production release" in readme
    assert "BEGIN:PROFILE_UPSTREAM" not in readme
    assert "http://" not in readme
    assert "netlify.app" not in readme, "Protected portfolio must not be linked publicly"
    assert "ghp_" not in readme and "github_pat_" not in readme

    links = re.findall(r"\]\((https?://[^)\s]+)\)", readme)
    assert len(links) >= 10
    for link in links:
        assert urlparse(link).scheme == "https", link
        assert urlparse(link).hostname == "github.com", link

    verify_images(readme)

    # Pin the approved animated image bytes to prevent silent substitutions.
    import hashlib
    animation = ROOT / "documents" / "cyberpunk-rainy-platform.gif"
    assert animation.is_file(), "Selected animated banner missing"
    assert animation.stat().st_size == 677967, "Selected GIF size changed"
    assert hashlib.sha256(animation.read_bytes()).hexdigest() == (
        "9c9ae0776eeac904ad5b25d74ce19446b6a7f0bdb50cc2dff0a9b8c6aadbd399"
    ), "Selected GIF bytes have changed"


if __name__ == "__main__":
    verify()
    print("Public profile validation passed.")
