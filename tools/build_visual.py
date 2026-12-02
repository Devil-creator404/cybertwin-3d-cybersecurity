from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web3d"
OUTPUT = Path("/workspace/cybertwin-shield-x.html")


def main() -> None:
    template = (WEB / "fragment-template.html").read_text(encoding="utf-8")
    styles = (WEB / "styles.css").read_text(encoding="utf-8")
    model = (WEB / "model-data.js").read_text(encoding="utf-8")
    app = (WEB / "app.js").read_text(encoding="utf-8")
    fragment = (
        template.replace("/*__CYBERTWIN_STYLES__*/", styles)
        .replace("/*__CYBERTWIN_MODEL__*/", model)
        .replace("/*__CYBERTWIN_APP__*/", app)
    )
    if any(
        marker in fragment
        for marker in (
            "/*__CYBERTWIN_STYLES__*/",
            "/*__CYBERTWIN_MODEL__*/",
            "/*__CYBERTWIN_APP__*/",
        )
    ):
        raise RuntimeError("Visual template contains an unresolved build marker.")
    OUTPUT.write_text(fragment, encoding="utf-8")
    print(f"Wrote {OUTPUT} ({OUTPUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
