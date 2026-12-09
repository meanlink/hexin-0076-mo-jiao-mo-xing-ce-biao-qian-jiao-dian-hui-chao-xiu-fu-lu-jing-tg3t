from core.errors import DomainError


def label(conn,ref):
    row=conn.execute("SELECT * FROM album_labels WHERE ref=%s",(ref,)).fetchone()
    if row is None:
        raise DomainError(404,"Album label not found")
    return row
