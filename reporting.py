from pathlib import Path
from typing import Dict, Any
from jinja2 import Environment, FileSystemLoader, select_autoescape

from .config import REPORTS_DIR

env = Environment(
    loader=FileSystemLoader(str(Path(__file__).parent / "templates")),
    autoescape=select_autoescape(["html", "xml"]),
)

def render_report(report_id: int, payload: Dict[str, Any]) -> str:
    template = env.get_template("report.html")
    html = template.render(report=payload)
    path = REPORTS_DIR / f"report_{report_id}.html"
    path.write_text(html, encoding="utf-8")
    return str(path)
