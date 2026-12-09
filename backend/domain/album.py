from core.errors import DomainError


def label(conn,ref):
    row=conn.execute("SELECT * FROM album_labels WHERE ref=%s",(ref,)).fetchone()
    if row is None:
        raise DomainError(404,"Album label not found")
    return row


def reference(conn):
    return conn.execute(
        "SELECT state_before,action,state_after,repetitions FROM adhesive_trials ORDER BY state_before,action,state_after"
    ).fetchall()
