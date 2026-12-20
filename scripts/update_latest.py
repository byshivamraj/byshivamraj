import json
import os
import re
import urllib.request

USERNAME = os.environ.get("GH_USERNAME", "byshivamraj").strip()
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
README_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "README.md")

SKIP_REPOS = {USERNAME.lower(), f"{USERNAME.lower()}.github.io"}
START_MARK = "<!-- LATEST-BUILD:START -->"
END_MARK = "<!-- LATEST-BUILD:END -->"

# Optional richer descriptions for flagship repos whose GitHub description is blank or brief.
CUSTOM_HIGHLIGHTS = {
    "xovix": (
        "Autonomous open-source Windows AI assistant with 3-API Genius Council "
        "(`Gemini` + `Groq` + `DeepSeek`), verified WhatsApp/Telegram/Discord messaging "
        "& voice notes, direct YouTube autoplay, `44.1 kHz` FFT mic clarity, 3D Core UI, "
        "hand gestures, auto-updater & PIN-protected WebRTC phone remote.",
        ["Python", "AI Agents", "UI Automation", "WebRTC", "MediaPipe"],
    ),
}


def fetch_latest_repo() -> dict | None:
    url = f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner&sort=created"
    headers = {
        "User-Agent": "byshivamraj-profile-updater/1.0",
        "Accept": "application/vnd.github+json",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        repos = json.loads(resp.read().decode("utf-8", errors="ignore"))
    if not isinstance(repos, list):
        return None
    candidates = [
        r for r in repos
        if isinstance(r, dict)
        and not r.get("fork")
        and not r.get("archived")
        and str(r.get("name") or "").lower() not in SKIP_REPOS
    ]
    if not candidates:
        return None
    candidates.sort(key=lambda r: str(r.get("created_at") or ""), reverse=True)
    return candidates[0]


def clean_md(text: str, limit: int = 280) -> str:
    s = re.sub(r"\s+", " ", (text or "")).strip().replace("|", "\\|")
    return s if len(s) <= limit else s[: limit - 3].rstrip() + "..."


def build_table(repo: dict) -> str:
    name = str(repo.get("name") or "Project")
    html_url = str(repo.get("html_url") or f"https://github.com/{USERNAME}/{name}")
    homepage = str(repo.get("homepage") or "").strip()
    key = name.lower()

    if key in CUSTOM_HIGHLIGHTS:
        desc, tags = CUSTOM_HIGHLIGHTS[key]
    else:
        raw_desc = str(repo.get("description") or "").strip()
        desc = clean_md(raw_desc) if raw_desc else "Recently published open-source project."
        tags = []
        if repo.get("language"):
            tags.append(str(repo["language"]))
        for t in (repo.get("topics") or [])[:4]:
            t_str = str(t).strip()
            if t_str and t_str.lower() not in {x.lower() for x in tags}:
                tags.append(t_str)
        if not tags:
            tags = ["Open Source"]

    stack_md = " ".join(f"`{clean_md(t, 28)}`" for t in tags[:5])
    links = []
    if homepage.startswith(("http://", "https://")):
        links.append(f"[Live Demo]({homepage})")
    links.append(f"[Repository]({html_url})")
    links_md = " · ".join(links)

    return "\n".join([
        "| Project | Highlights | Stack | Links |",
        "| :--- | :--- | :--- | :--- |",
        f"| **[{clean_md(name, 48)}]({html_url})** | {desc} | {stack_md} | {links_md} |",
    ])


def main():
    repo = fetch_latest_repo()
    if not repo:
        print("No eligible public repository found — leaving README unchanged.")
        return

    with open(README_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    if START_MARK not in content or END_MARK not in content:
        raise RuntimeError(f"Missing {START_MARK} / {END_MARK} markers in README.md")

    block = f"{START_MARK}\n{build_table(repo)}\n{END_MARK}"
    updated = re.sub(
        rf"{re.escape(START_MARK)}[\s\S]*?{re.escape(END_MARK)}",
        block,
        content,
        count=1,
    )
    if updated == content:
        print(f"Latest build already up to date: {repo['name']}")
        return

    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(updated)
    print(f"Updated Latest Build to: {repo['name']} ({repo.get('created_at', '')})")


if __name__ == "__main__":
    main()
