from core.errors import DomainError
from domain import album,cases


def file(conn,key,body,actor):
    context=cases.find(conn,key,lock=True)
    if context["state"]!="ready" or context["operator_id"]==actor:
        raise DomainError(409,"A different archivist may reclip only a dry label")
    destination=album.label(conn,context["ref"])
    if body.pocket != destination["pocket"]:
        raise DomainError(409,"This card goes only into its original album pocket")
    entry=conn.execute(
        "INSERT INTO pocket_entries(case_id,album,pocket,archive_ticket,clerk) VALUES (%s,%s,%s,%s,%s) RETURNING *",
        (key,destination["album"],body.pocket,body.archive_ticket,actor),
    ).fetchone()
    conn.execute("UPDATE adhesive_cases SET state='filed',filed_by=%s WHERE id=%s",(actor,key))
    return entry
