"""Write the Swagger/OpenAPI schema to docs/openapi.json (import it into Postman, Insomnia or an API gateway).

Run:  python export_openapi.py
The same schema is served live at /openapi.json, and browsable at /docs (Swagger UI) and /redoc.
"""
import json
import tempfile
from pathlib import Path

from app import create_app

app = create_app(audit_file=Path(tempfile.gettempdir()) / "openapi_export_audit.jsonl").inner  # the FastAPI app
out = Path(__file__).parent / "docs/openapi.json"
out.write_text(json.dumps(app.openapi(), indent=2), encoding="utf-8")
print(f"wrote {out}")
