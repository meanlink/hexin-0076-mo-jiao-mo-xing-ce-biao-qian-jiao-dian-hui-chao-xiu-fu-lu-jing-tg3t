from fastapi import APIRouter, Depends
from psycopg.errors import UniqueViolation
from psycopg.types.json import Jsonb

from core.access import allow
from core.db import transaction
from core.errors import DomainError

router = APIRouter(tags=["Worker"])
JOB_FIELDS = "id, kind, status, result, error, created_at, completed_at"


def enqueue(conn, kind: str, payload: dict) -> dict:
    # A repeat request for the same route reuses the already-queued job so a
    # retried or resumed client cannot create duplicate corrective steps. The
    # partial unique index on (payload->>'case_id') closes the concurrent race;
    # here we simply resolve the row it would have collided with.
    if kind == "route-residue":
        existing = conn.execute(
            "SELECT id, kind, status FROM jobs WHERE kind=%s AND status='queued' "
            "AND payload->>'case_id'=%s ORDER BY id LIMIT 1",
            (kind, str(payload["case_id"])),
        ).fetchone()
        if existing is not None:
            return existing
    try:
        with conn.transaction():
            return conn.execute(
                "INSERT INTO jobs (kind,payload) VALUES (%s,%s) RETURNING id, kind, status",
                (kind, Jsonb(payload)),
            ).fetchone()
    except UniqueViolation:
        return conn.execute(
            "SELECT id, kind, status FROM jobs WHERE kind=%s AND status='queued' "
            "AND payload->>'case_id'=%s ORDER BY id LIMIT 1",
            (kind, str(payload["case_id"])),
        ).fetchone()


@router.get("/jobs/{job_id}")
def detail(job_id: int, _user=Depends(allow())):
    with transaction() as conn:
        row = conn.execute(
            f"SELECT {JOB_FIELDS} FROM jobs WHERE id=%s", (job_id,)
        ).fetchone()
    if row is None:
        raise DomainError(404, "Job not found")
    return row
