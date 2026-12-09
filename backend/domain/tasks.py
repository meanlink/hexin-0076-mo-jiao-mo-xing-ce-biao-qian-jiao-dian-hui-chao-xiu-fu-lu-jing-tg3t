from core.errors import DomainError
from domain.advice import make


def run(conn,kind,payload,job_id=None):
    if kind!="route-residue":
        raise DomainError(400,"Unsupported album label task")
    return make(conn,payload["case_id"],job_id)
