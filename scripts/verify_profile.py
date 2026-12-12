"""Read-only, offline validation of the public profile content and assets."""

from pathlib import Path
from urllib.parse import unquote, urlparse
import re

ROOT = Path(__file__).resolve().parents[1]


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

    images = re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', readme)
    assert len(images) == 2
    for src in images:
        if src.startswith("https://"):
            assert urlparse(src.replace("&amp;", "&")).hostname == (
                "github-profile-summary-cards.vercel.app"
            )
        else:
            path = Path(unquote(src))
            assert not path.is_absolute() and ".." not in path.parts
            assert (ROOT / path).is_file(), f"Missing image: {src}"
    assert not re.search(r"<img\b(?![^>]*\balt=)[^>]*>", readme, re.S)

    # Pin the approved animated image bytes to prevent silent substitutions.
    import hashlib
    animation = ROOT / "documents" / "cyberpunk-rainy-platform.gif"
    assert animation.is_file(), "Selected animated banner missing"
    assert animation.stat().st_size == 677967, "Selected GIF size changed"
    assert hashlib.sha256(animation.read_bytes()).hexdigest() == (
        "9c9ae0776eeac904ad5b25d74ce19446b6a7f0bdb50cc2dff0a9b8c6aadbd399"
    ), "Selected GIF bytes have changed"

    banner = (ROOT / "documents" / "Aditya Sreevatsa K.svg").read_text(encoding="utf-8")
    assert "Senior AI Engineer" in banner and "prefers-reduced-motion" in banner
    generator = (ROOT / "documents" / "Aditya Sreevatsa K.txt").read_text(encoding="utf-8")
    assert "Senior%20AI%20Engineer" in generator
    assert "AI/ML%20Engineer" not in generator


if __name__ == "__main__":
    verify()
    print("Public profile validation passed.")
