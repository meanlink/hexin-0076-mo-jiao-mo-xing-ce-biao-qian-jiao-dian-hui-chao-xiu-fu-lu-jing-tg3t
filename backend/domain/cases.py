from core.errors import DomainError
from core.jobs import enqueue
from domain.album import label


def find(conn,key,*,lock=False):
    q="SELECT * FROM adhesive_cases WHERE id=%s"+(" FOR UPDATE" if lock else "")
    row=conn.execute(q,(key,)).fetchone()
    if row is None:
        raise DomainError(404,"Restoration case not found")
    return row


def create(conn,ref,body,actor):
    label(conn,ref)
    if body.state=="dry":
        raise DomainError(409,"A dry label does not need a humidity rework case")
    return conn.execute(
        "INSERT INTO adhesive_cases(ref,current_state,operator_id,last_minute) VALUES (%s,%s,%s,%s) RETURNING *",
        (ref,body.state,actor,body.minute),
    ).fetchone()


def queue(conn,key,actor):
    item=find(conn,key,lock=True)
    if item["state"]!="observing" or item["operator_id"]!=actor:
        raise DomainError(409,"Only the operator may compute a route for the last observed state")
    count=conn.execute("SELECT count(*) AS n FROM rework_steps WHERE case_id=%s",(key,)).fetchone()["n"]
    if count>=12:
        raise DomainError(409,"Use a separate recovery file after twelve corrective steps")
    job=enqueue(conn,"route-residue",{"case_id":key})
    conn.execute("UPDATE adhesive_cases SET state='queued' WHERE id=%s",(key,))
    return job
