from __future__ import annotations

import json
from uuid import UUID
from sqlalchemy import text

from ..core.exceptions import BusinessError
from ..core.security import Role
from ..core.transactions import transaction
from ..algorithms.demand import estimate
from ..algorithms.priority import assess
from .audit_service import record_audit


def _incident_sql() -> str:
    return """
        SELECT i.id, i.title, i.incident_type, i.status, i.priority,
               i.latitude, i.longitude, i.version,
               (SELECT count(*) FROM public.incident_reports ir WHERE ir.incident_id=i.id AND ir.review_status<>'rejected') AS report_count,
               (SELECT count(*) FROM public.incident_conflicts ic WHERE ic.incident_id=i.id AND ic.status='unresolved') AS unresolved_conflict_count,
               (SELECT min(CASE WHEN jsonb_typeof(ic.value_json)='object' THEN (ic.value_json->>'value')::int ELSE (ic.value_json #>> '{}')::int END) FROM public.incident_claims ic
                  WHERE ic.incident_id=i.id AND ic.field_name='people_count'
                    AND (jsonb_typeof(ic.value_json)='number' OR jsonb_typeof(ic.value_json->'value')='number')) AS minimum_reported,
               (SELECT max(CASE WHEN jsonb_typeof(ic.value_json)='object' THEN (ic.value_json->>'value')::int ELSE (ic.value_json #>> '{}')::int END) FROM public.incident_claims ic
                  WHERE ic.incident_id=i.id AND ic.field_name='people_count'
                    AND (jsonb_typeof(ic.value_json)='number' OR jsonb_typeof(ic.value_json->'value')='number')) AS maximum_reported,
               (SELECT (c.resolution_json->>'value')::int FROM public.incident_conflicts c
                  WHERE c.incident_id=i.id AND c.field_name='people_count' AND c.status='resolved'
                  ORDER BY c.resolved_at DESC NULLS LAST, c.id DESC LIMIT 1) AS confirmed
        FROM public.incidents i
    """


def _incident(db, incident_id: UUID, lock: bool = False) -> dict:
    query = _incident_sql() + " WHERE i.id=:id" + (" FOR UPDATE" if lock else "")
    row = db.execute(text(query), {"id": incident_id}).mappings().one_or_none()
    if row is None:
        raise BusinessError(404, "INCIDENT_NOT_FOUND", "Incident not found")
    result = dict(row)
    result["people_count_summary"] = {
        "minimum_reported": result.pop("minimum_reported"),
        "maximum_reported": result.pop("maximum_reported"),
        "confirmed": result.pop("confirmed"),
    }
    return result


def page(limit: int, offset: int):
    with transaction() as db:
        total = db.execute(text("SELECT count(*) FROM public.incidents")).scalar_one()
        rows = db.execute(text(_incident_sql() + " ORDER BY i.updated_at DESC, i.id DESC LIMIT :limit OFFSET :offset"), {"limit": limit, "offset": offset}).mappings().all()
        items = []
        for row in rows:
            r = dict(row)
            r["people_count_summary"] = {"minimum_reported": r.pop("minimum_reported"), "maximum_reported": r.pop("maximum_reported"), "confirmed": r.pop("confirmed")}
            items.append(r)
    return {"items": items, "total": total, "limit": limit, "offset": offset}


def detail(incident_id: UUID, user=None):
    with transaction() as db:
        if user is not None and user.role == Role.responder:
            assigned = db.execute(text("""
                SELECT 1 FROM public.assignments
                WHERE incident_id=:id AND assigned_to=:user AND status IN ('assigned','in_progress')
            """), {"id": incident_id, "user": user.id}).first()
            if assigned is None:
                raise BusinessError(404, "INCIDENT_NOT_FOUND", "Incident not found")
        return _incident(db, incident_id)


def report_links(incident_id: UUID, limit: int, offset: int):
    with transaction() as db:
        _incident(db, incident_id)
        total = db.execute(text("SELECT count(*) FROM public.incident_reports WHERE incident_id=:id"), {"id": incident_id}).scalar_one()
        rows = db.execute(text("""
            SELECT incident_id, report_id, relationship, similarity_score, review_status
            FROM public.incident_reports WHERE incident_id=:id
            ORDER BY review_status, report_id LIMIT :limit OFFSET :offset
        """), {"id": incident_id, "limit": limit, "offset": offset}).mappings().all()
    return {"items": [dict(r) for r in rows], "total": total, "limit": limit, "offset": offset}


def claims(incident_id: UUID, limit: int, offset: int):
    with transaction() as db:
        _incident(db, incident_id)
        total = db.execute(text("SELECT count(*) FROM public.incident_claims WHERE incident_id=:id"), {"id": incident_id}).scalar_one()
        rows = db.execute(text("""
            SELECT id, report_id, field_name, value_json, observed_at, evidence_ref
            FROM public.incident_claims WHERE incident_id=:id
            ORDER BY field_name, observed_at NULLS LAST, id LIMIT :limit OFFSET :offset
        """), {"id": incident_id, "limit": limit, "offset": offset}).mappings().all()
    return {"items": [dict(r) for r in rows], "total": total, "limit": limit, "offset": offset}


def conflicts(incident_id: UUID, limit: int, offset: int):
    with transaction() as db:
        _incident(db, incident_id)
        total = db.execute(text("SELECT count(*) FROM public.incident_conflicts WHERE incident_id=:id"), {"id": incident_id}).scalar_one()
        rows = db.execute(text("""
            SELECT id, field_name, status, resolution_json, resolution_note
            FROM public.incident_conflicts WHERE incident_id=:id
            ORDER BY (status='unresolved') DESC, created_at DESC, id LIMIT :limit OFFSET :offset
        """), {"id": incident_id, "limit": limit, "offset": offset}).mappings().all()
        items = []
        for row in rows:
            r = dict(row)
            r["claims"] = [dict(c) for c in db.execute(text("""
                SELECT c.id, c.report_id, c.field_name, c.value_json, c.observed_at, c.evidence_ref
                FROM public.conflict_claims cc JOIN public.incident_claims c ON c.id=cc.claim_id AND c.incident_id=cc.incident_id
                WHERE cc.conflict_id=:id AND cc.incident_id=:incident_id ORDER BY c.observed_at NULLS LAST, c.id
            """), {"id": r["id"], "incident_id": incident_id}).mappings().all()]
            items.append(r)
    return {"items": items, "total": total, "limit": limit, "offset": offset}


def review_report(incident_id: UUID, report_id: UUID, body, user):
    with transaction() as db:
        incident = _incident(db, incident_id, lock=True)
        if incident["version"] != body.expected_version:
            raise BusinessError(409, "STALE_INCIDENT", "Incident changed; refresh before reviewing evidence")
        updated = db.execute(text("""
            UPDATE public.incident_reports SET review_status=:status, reviewed_by=:user, reviewed_at=now()
            WHERE incident_id=:incident_id AND report_id=:report_id AND review_status='pending'
            RETURNING incident_id, report_id, relationship, similarity_score, review_status
        """), {"status": body.review_status, "user": user.id, "incident_id": incident_id, "report_id": report_id}).mappings().one_or_none()
        if updated is None:
            raise BusinessError(404, "INCIDENT_REPORT_NOT_FOUND", "Incident report link not found")
        db.execute(text("UPDATE public.incidents SET version=version+1, updated_at=now() WHERE id=:id"), {"id": incident_id})
        record_audit(db, actor_id=user.id, action="incident_report_reviewed", entity_type="incident", entity_id=incident_id, details={"report_id": str(report_id), "review_status": body.review_status})
    return dict(updated)


def resolve_conflict(incident_id: UUID, conflict_id: UUID, body, user):
    with transaction() as db:
        incident = _incident(db, incident_id, lock=True)
        if incident["version"] != body.expected_version:
            raise BusinessError(409, "STALE_INCIDENT", "Incident changed; refresh before resolving the conflict")
        updated = db.execute(text("""
            UPDATE public.incident_conflicts SET status='resolved', resolution_json=CAST(:resolution AS jsonb),
              resolution_note=:note, resolved_by=:user, resolved_at=now()
            WHERE id=:id AND incident_id=:incident_id AND status='unresolved'
            RETURNING status, resolution_json
        """), {"id": conflict_id, "incident_id": incident_id, "resolution": json.dumps(body.resolution_json), "note": body.resolution_note, "user": user.id}).mappings().one_or_none()
        if updated is None:
            raise BusinessError(409, "CONFLICT_NOT_OPEN", "Conflict is missing or already resolved")
        db.execute(text("UPDATE public.incidents SET version=version+1, updated_at=now() WHERE id=:id"), {"id": incident_id})
        version = db.execute(text("SELECT version FROM public.incidents WHERE id=:id"), {"id": incident_id}).scalar_one()
        record_audit(db, actor_id=user.id, action="incident_conflict_resolved", entity_type="incident_conflict", entity_id=conflict_id, details={"incident_id": str(incident_id)})
    return {"status": "resolved", "incident_version": version, "resolution_json": updated["resolution_json"]}


def set_lifecycle(incident_id: UUID, body, user, status: str):
    with transaction() as db:
        current = _incident(db, incident_id, lock=True)
        if current["version"] != body.expected_version:
            raise BusinessError(409, "STALE_INCIDENT", "Incident changed; refresh before changing state")
        if current["status"] not in ("detected", "under_review"):
            raise BusinessError(409, "ALREADY_REVIEWED", "Incident already reviewed")
        if status == "verified" and db.execute(text("""
            SELECT EXISTS(SELECT 1 FROM public.incident_reports WHERE incident_id=:id AND review_status='pending')
                OR EXISTS(SELECT 1 FROM public.incident_conflicts WHERE incident_id=:id AND status='unresolved')
                OR NOT EXISTS(SELECT 1 FROM public.incident_reports WHERE incident_id=:id AND review_status='approved')
        """), {"id": incident_id}).scalar_one():
            raise BusinessError(409, "REVIEW_REQUIRED", "Approve evidence and resolve conflicts before verification")
        row = db.execute(text("""
            UPDATE public.incidents SET status=:status, verified_by=CASE WHEN :status='verified' THEN :user ELSE verified_by END,
              verified_at=CASE WHEN :status='verified' THEN now() ELSE verified_at END, version=version+1, updated_at=now()
            WHERE id=:id RETURNING id, title, incident_type, status, priority, latitude, longitude, version
        """), {"id": incident_id, "status": status, "user": user.id}).mappings().one()
        if status == "verified":
            db.execute(text("""
                UPDATE public.reports SET status='linked', updated_at=now()
                WHERE id IN (SELECT report_id FROM public.incident_reports WHERE incident_id=:id AND review_status='approved')
            """), {"id": incident_id})
        record_audit(db, actor_id=user.id, action=f"incident_{status}", entity_type="incident", entity_id=incident_id)
        result = _incident(db, incident_id)
    return result


def assessment(incident_id: UUID):
    with transaction() as db:
        _incident(db, incident_id)
        row = db.execute(text("""
            SELECT suggested_priority, confirmed_priority, rationale, evidence_refs
            FROM public.incident_assessments WHERE incident_id=:id ORDER BY created_at DESC, id DESC LIMIT 1
        """), {"id": incident_id}).mappings().one_or_none()
        if row is None:
            raise BusinessError(404, "ASSESSMENT_NOT_FOUND", "No assessment exists for this incident")
    return dict(row)


def generate_assessment(incident_id: UUID, expected_version: int, user):
    with transaction() as db:
        incident = _incident(db, incident_id, lock=True)
        if incident["version"] != expected_version:
            raise BusinessError(409, "STALE_INCIDENT", "Incident changed; refresh before assessing")
        rows = db.execute(text("""
            SELECT CASE WHEN jsonb_typeof(c.value_json)='object' THEN c.value_json->>'value' ELSE c.value_json #>> '{}' END AS value,
                   c.report_id
            FROM public.incident_claims c
            JOIN public.incident_reports r ON r.incident_id=c.incident_id AND r.report_id=c.report_id
            WHERE c.incident_id=:id AND c.field_name='people_count' AND r.review_status='approved'
              AND (jsonb_typeof(c.value_json)='number' OR jsonb_typeof(c.value_json->'value')='number')
        """), {"id": incident_id}).mappings().all()
        counts = [int(r["value"]) for r in rows]
        if counts:
            factors = {"life_threat": (0.3, 0.8) if max(counts) >= 10 else (0.1, 0.5), "people": (min(1, max(counts) / 50), min(1, max(counts) / 20)), "hazard": (0.2, 0.7), "vulnerability": (0.1, 0.5), "waiting": (0.0, 0.5)}
        else:
            factors = {"life_threat": None, "people": None, "hazard": None, "vulnerability": None, "waiting": None}
        result = assess(factors)
        evidence = result.evidence_refs + [{"claim_report_id": str(r["report_id"])} for r in rows]
        db.execute(text("INSERT INTO public.incident_assessments(incident_id,suggested_priority,rationale,evidence_refs,assessed_by) VALUES (:id,:priority,:rationale,CAST(:refs AS jsonb),:user)"), {"id": incident_id, "priority": result.suggested_priority, "rationale": result.rationale, "refs": json.dumps(evidence), "user": user.id})
        demand = estimate(counts, expected_version=expected_version)
        if demand is not None:
            db.execute(text("""
                INSERT INTO public.incident_demands(incident_id,resource_type_id,low_quantity,expected_quantity,high_quantity,source)
                SELECT :id,id,:low,:expected,:high,'unverified_estimate'
                FROM public.resource_types WHERE code='BOAT' AND unit='persons'
                ON CONFLICT(incident_id,resource_type_id) DO UPDATE SET
                    low_quantity=EXCLUDED.low_quantity, expected_quantity=EXCLUDED.expected_quantity,
                    high_quantity=EXCLUDED.high_quantity, source=EXCLUDED.source
                WHERE incident_demands.verified_by IS NULL
            """), {"id": incident_id, "low": demand.low_quantity, "expected": demand.expected_quantity, "high": demand.high_quantity})
        db.execute(text("UPDATE public.incidents SET version=version+1, updated_at=now() WHERE id=:id"), {"id": incident_id})
        record_audit(db, actor_id=user.id, action="incident_assessment_generated", entity_type="incident", entity_id=incident_id)
    return {"suggested_priority": result.suggested_priority, "confirmed_priority": None, "rationale": result.rationale, "evidence_refs": evidence}


def confirm_assessment(incident_id: UUID, body, user):
    with transaction() as db:
        incident = _incident(db, incident_id, lock=True)
        if incident["version"] != body.expected_version:
            raise BusinessError(409, "STALE_INCIDENT", "Incident changed; refresh before confirming")
        latest = db.execute(text("""
            SELECT suggested_priority, evidence_refs FROM public.incident_assessments
            WHERE incident_id=:id ORDER BY created_at DESC,id DESC LIMIT 1
        """), {"id": incident_id}).mappings().one_or_none()
        if latest is None:
            raise BusinessError(404, "ASSESSMENT_NOT_FOUND", "Generate an assessment before confirming it")
        row = db.execute(text("""
            INSERT INTO public.incident_assessments
              (incident_id,suggested_priority,confirmed_priority,rationale,evidence_refs,assessed_by)
            VALUES (:id,:suggested,:confirmed,:rationale,CAST(:evidence AS jsonb),:user)
            RETURNING suggested_priority,confirmed_priority,rationale,evidence_refs
        """), {
            "id": incident_id,
            "suggested": latest["suggested_priority"],
            "confirmed": body.confirmed_priority.value,
            "rationale": body.rationale,
            "evidence": json.dumps(latest["evidence_refs"]),
            "user": user.id,
        }).mappings().one()
        db.execute(text("UPDATE public.incidents SET priority=:priority, version=version+1, updated_at=now() WHERE id=:id"), {"id": incident_id, "priority": body.confirmed_priority.value})
        record_audit(db, actor_id=user.id, action="incident_assessment_confirmed", entity_type="incident", entity_id=incident_id, details={"priority": body.confirmed_priority})
    return dict(row)


def demands(incident_id: UUID, limit: int, offset: int):
    with transaction() as db:
        incident = _incident(db, incident_id)
        total = db.execute(text("SELECT count(*) FROM public.incident_demands WHERE incident_id=:id"), {"id": incident_id}).scalar_one()
        rows = db.execute(text("""
            SELECT d.low_quantity,d.expected_quantity,d.high_quantity,d.resource_type_id,rt.code AS resource_code,
                   rt.unit,d.source,d.created_at, :version AS incident_version
            FROM public.incident_demands d JOIN public.resource_types rt ON rt.id=d.resource_type_id
            WHERE d.incident_id=:id ORDER BY rt.code LIMIT :limit OFFSET :offset
        """), {"id": incident_id, "limit": limit, "offset": offset, "version": incident["version"]}).mappings().all()
    return {"items": [dict(r) for r in rows], "total": total, "limit": limit, "offset": offset}


def upsert_demand(incident_id: UUID, resource_type_id: UUID, body, user):
    with transaction() as db:
        incident = _incident(db, incident_id, lock=True)
        if incident["version"] != body.expected_version:
            raise BusinessError(409, "STALE_INCIDENT", "Incident changed; refresh before updating demand")
        rt = db.execute(text("SELECT code,unit FROM public.resource_types WHERE id=:id"), {"id": resource_type_id}).mappings().one_or_none()
        if rt is None:
            raise BusinessError(404, "RESOURCE_TYPE_NOT_FOUND", "Resource type not found")
        db.execute(text("""
            INSERT INTO public.incident_demands(incident_id,resource_type_id,low_quantity,expected_quantity,high_quantity,source,verified_by)
            VALUES (:incident,:resource_type,:low,:expected,:high,'coordinator_verified',:user)
            ON CONFLICT (incident_id,resource_type_id) DO UPDATE SET low_quantity=EXCLUDED.low_quantity,
              expected_quantity=EXCLUDED.expected_quantity,high_quantity=EXCLUDED.high_quantity,source=EXCLUDED.source,verified_by=EXCLUDED.verified_by
        """), {"incident": incident_id, "resource_type": resource_type_id, "low": body.low_quantity, "expected": body.expected_quantity, "high": body.high_quantity, "user": user.id})
        db.execute(text("UPDATE public.incidents SET version=version+1, updated_at=now() WHERE id=:id"), {"id": incident_id})
        version = db.execute(text("SELECT version FROM public.incidents WHERE id=:id"), {"id": incident_id}).scalar_one()
        record_audit(db, actor_id=user.id, action="incident_demand_verified", entity_type="incident", entity_id=incident_id, details={"resource_type_id": str(resource_type_id)})
        row = db.execute(text("""
          SELECT d.low_quantity,d.expected_quantity,d.high_quantity,d.resource_type_id,rt.code AS resource_code,rt.unit,d.source,:version AS incident_version
          FROM public.incident_demands d JOIN public.resource_types rt ON rt.id=d.resource_type_id
          WHERE d.incident_id=:incident AND d.resource_type_id=:resource_type
        """), {"incident": incident_id, "resource_type": resource_type_id, "version": version}).mappings().one()
    return dict(row)
