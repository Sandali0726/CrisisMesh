"""Gemini-backed report worker.

The worker is deliberately conservative: it preserves the model output as
evidence, creates a reviewable incident, and never auto-verifies or dispatches.
Semantic fusion can be added once a 384-dimensional embedding provider is
configured and evaluated against held-out reports.
"""
from __future__ import annotations

import base64
import json
import re
from typing import Any

import httpx
from sqlalchemy import text

from ..algorithms.contradiction import compare
from ..core.config import settings
from ..core.database import engine
from ..core.exceptions import BusinessError
from ..core.transactions import transaction
from ..repositories import job_repository as jobs
from ..services import storage_service as storage
from ..services.audit_service import record_audit
from .processing_worker import run_forever


PROMPT = """You are an emergency information extraction assistant. Return only valid JSON.
Do not invent facts. Use null or [] when unknown. The report is a citizen source, not verified.
Schema:
{
  \"language\": string|null,
  \"normalized_text\": string|null,
  \"incident_type\": string|null,
  \"people_count\": integer|null,
  \"resource_needs\": [{\"resource_code\": string, \"reason\": string}],
  \"urgency_signals\": [string],
  \"image_observations\": [{\"description\": string, \"source\": string}],
  \"evidence_refs\": [{\"source\": string, \"excerpt\": string}]
}
"""


def _json_text(value: str) -> dict[str, Any]:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", value.strip(), flags=re.IGNORECASE)
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise BusinessError(503, "AI_INVALID_JSON", "AI returned invalid structured output") from exc
    if not isinstance(parsed, dict):
        raise BusinessError(503, "AI_INVALID_JSON", "AI returned a non-object output")
    return parsed


def _normalize(value: dict[str, Any]) -> dict[str, Any]:
    def string_or_none(v):
        return v.strip() if isinstance(v, str) and v.strip() else None

    people = value.get("people_count")
    if type(people) is not int or people < 0:
        people = None
    needs = value.get("resource_needs") if isinstance(value.get("resource_needs"), list) else []
    observations = value.get("image_observations") if isinstance(value.get("image_observations"), list) else []
    refs = value.get("evidence_refs") if isinstance(value.get("evidence_refs"), list) else []
    return {
        "language": string_or_none(value.get("language")),
        "normalized_text": string_or_none(value.get("normalized_text")),
        "incident_type": string_or_none(value.get("incident_type")),
        "people_count": people,
        "resource_needs": [{"resource_code": str(x.get("resource_code", "unknown")), "reason": str(x.get("reason", ""))} for x in needs if isinstance(x, dict)],
        "urgency_signals": [str(x) for x in value.get("urgency_signals", []) if isinstance(x, str)],
        "image_observations": [{"description": str(x.get("description", "")), "source": str(x.get("source", "image"))} for x in observations if isinstance(x, dict)],
        "evidence_refs": [x for x in refs if isinstance(x, dict)],
    }


def _report_input(report_id):
    with engine().connect() as db:
        report = db.execute(text("SELECT id,description,reported_language,latitude,longitude FROM public.reports WHERE id=:id"), {"id": report_id}).mappings().one_or_none()
        if report is None:
            raise BusinessError(404, "REPORT_NOT_FOUND", "Report not found")
        media = db.execute(text("SELECT storage_path,mime_type FROM public.report_media WHERE report_id=:id ORDER BY created_at,id"), {"id": report_id}).mappings().all()
    return dict(report), [dict(x) for x in media]


def _gemini(report: dict, media: list[dict]) -> dict[str, Any]:
    cfg = settings()
    if cfg.gemini_api_key is None:
        raise BusinessError(503, "AI_UNCONFIGURED", "GEMINI_API_KEY is not configured")
    parts: list[dict[str, Any]] = [{"text": PROMPT + "\nCitizen report:\n" + report["description"]}]
    for item in media:
        response = storage.request("GET", "/object/report-evidence/" + item["storage_path"])
        parts.append({"inline_data": {"mime_type": item["mime_type"], "data": base64.b64encode(response.content).decode("ascii")}})
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{cfg.gemini_model}:generateContent"
    try:
        response = httpx.post(url, params={"key": cfg.gemini_api_key.get_secret_value()}, json={"contents": [{"parts": parts}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0}}, timeout=90, follow_redirects=False)
        response.raise_for_status()
        body = response.json()
        text_value = body["candidates"][0]["content"]["parts"][0]["text"]
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise BusinessError(503, "AI_UNAVAILABLE", "AI extraction service unavailable") from exc
    return _normalize(_json_text(text_value))


def prepare(job):
    report, media = _report_input(job.report_id)
    return {"report": report, "extraction": _gemini(report, media)}


def _claim(db, incident_id, report_id, field, value, observed_at):
    return db.execute(text("""
        INSERT INTO public.incident_claims(incident_id,report_id,field_name,value_json,observed_at)
        VALUES (:incident,:report,:field,CAST(:value AS jsonb),:observed)
        RETURNING id
    """), {"incident": incident_id, "report": report_id, "field": field, "value": json.dumps(value), "observed": observed_at}).scalar_one()


def _preserve_conflict(db, incident_id, field):
    rows = db.execute(text("SELECT id,value_json FROM public.incident_claims WHERE incident_id=:id AND field_name=:field ORDER BY created_at,id"), {"id": incident_id, "field": field}).mappings().all()
    values = [r["value_json"] for r in rows]
    conflict = False
    if field == "people_count" and len(values) >= 2:
        ints = [v.get("value") if isinstance(v, dict) else v for v in values]
        ints = [v for v in ints if type(v) is int]
        conflict = len(ints) >= 2 and compare(field, ints[0], ints[-1], comparable=True)["status"] == "conflict"
    if not conflict:
        return
    existing = db.execute(text("SELECT id FROM public.incident_conflicts WHERE incident_id=:incident AND field_name=:field AND status='unresolved'"), {"incident": incident_id, "field": field}).scalar_one_or_none()
    conflict_id = existing or db.execute(text("INSERT INTO public.incident_conflicts(incident_id,field_name) VALUES (:incident,:field) RETURNING id"), {"incident": incident_id, "field": field}).scalar_one()
    for row in rows:
        db.execute(text("INSERT INTO public.conflict_claims(conflict_id,incident_id,claim_id) VALUES (:conflict,:incident,:claim) ON CONFLICT DO NOTHING"), {"conflict": conflict_id, "incident": incident_id, "claim": row["id"]})


def persist(db, job, result):
    report = result["report"]
    extraction = result["extraction"]
    db.execute(text("""
        INSERT INTO public.report_extractions(report_id,model_name,language,normalized_text,incident_type,people_count,resource_needs,urgency_signals,image_observations,evidence_refs)
        VALUES (:report,:model,:language,:normalized,:type,:people,CAST(:needs AS jsonb),CAST(:urgency AS jsonb),CAST(:observations AS jsonb),CAST(:refs AS jsonb))
        ON CONFLICT (report_id) DO UPDATE SET model_name=EXCLUDED.model_name,language=EXCLUDED.language,normalized_text=EXCLUDED.normalized_text,
          incident_type=EXCLUDED.incident_type,people_count=EXCLUDED.people_count,resource_needs=EXCLUDED.resource_needs,
          urgency_signals=EXCLUDED.urgency_signals,image_observations=EXCLUDED.image_observations,evidence_refs=EXCLUDED.evidence_refs,extracted_at=now()
    """), {"report": report["id"], "model": settings().gemini_model, "language": extraction["language"], "normalized": extraction["normalized_text"], "type": extraction["incident_type"], "people": extraction["people_count"], "needs": json.dumps(extraction["resource_needs"]), "urgency": json.dumps(extraction["urgency_signals"]), "observations": json.dumps(extraction["image_observations"]), "refs": json.dumps(extraction["evidence_refs"])})
    incident_id = db.execute(text("SELECT incident_id FROM public.incident_reports WHERE report_id=:report ORDER BY incident_id LIMIT 1"), {"report": report["id"]}).scalar_one_or_none()
    if incident_id is None:
        incident_id = db.execute(text("""
          INSERT INTO public.incidents(title,incident_type,status,priority,latitude,longitude)
          VALUES (:title,:type,'under_review','unknown',:latitude,:longitude) RETURNING id
        """), {"title": (extraction["incident_type"] or "Unclassified incident").title(), "type": extraction["incident_type"] or "unknown", "latitude": report["latitude"], "longitude": report["longitude"]}).scalar_one()
        db.execute(text("INSERT INTO public.incident_reports(incident_id,report_id,relationship,similarity_score,review_status) VALUES (:incident,:report,'supporting',NULL,'pending')"), {"incident": incident_id, "report": report["id"]})
    else:
        db.execute(text("UPDATE public.incident_reports SET review_status='pending' WHERE incident_id=:incident AND report_id=:report"), {"incident": incident_id, "report": report["id"]})
    if extraction["people_count"] is not None:
        _claim(db, incident_id, report["id"], "people_count", extraction["people_count"], None)
        _preserve_conflict(db, incident_id, "people_count")
    if extraction["incident_type"]:
        _claim(db, incident_id, report["id"], "incident_type", extraction["incident_type"], None)
    db.execute(text("UPDATE public.reports SET status='pending_review',updated_at=now() WHERE id=:id"), {"id": report["id"]})
    record_audit(db, actor_id=None, action="report_processed", entity_type="report", entity_id=report["id"], details={"model": settings().gemini_model, "incident_id": str(incident_id)})


def main():
    cfg = settings()
    if cfg.gemini_api_key is None:
        raise SystemExit("GEMINI_API_KEY is required to run the AI worker")
    run_forever(prepare, persist, poll_seconds=cfg.processing_poll_seconds)


if __name__ == "__main__":
    main()
