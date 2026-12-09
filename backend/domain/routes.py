from fastapi import APIRouter,Depends,Query

from core.access import allow
from core.db import transaction
from domain import album,cases,filing,observations,reads
from domain.contracts import Code,Filing,Reading

router=APIRouter()


@router.get("/labels/{ref}")
def original(ref:Code,_=Depends(allow())):
    with transaction() as conn:
        return album.label(conn,ref)


@router.post("/labels/{ref}/adhesive-cases",status_code=201)
def create(ref:Code,body:Reading,user=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return cases.create(conn,ref,body,user["id"])


@router.get("/albums/{album}/adhesive-cases")
def look_back(album:str,limit:int=Query(200,ge=1,le=200),_=Depends(allow())):
    with transaction() as conn:
        return reads.album_cases(conn,album,limit)


@router.get("/adhesive-cases/{key}")
def detail(key:int,_=Depends(allow())):
    with transaction() as conn:
        return reads.case(conn,key)


@router.post("/adhesive-cases/{key}/route",status_code=202)
def route(key:int,user=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return cases.queue(conn,key,user["id"])


@router.post("/adhesive-cases/{key}/observe")
def observe(key:int,body:Reading,user=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return observations.observe(conn,key,body,user["id"])


@router.post("/adhesive-cases/{key}/file",status_code=201)
def archive(key:int,body:Filing,user=Depends(allow("admin"))):
    with transaction() as conn:
        return filing.file(conn,key,body,user["id"])
