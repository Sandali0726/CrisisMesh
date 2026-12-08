from uuid import UUID
from fastapi import APIRouter, Depends, Header, Query, Request
from starlette.concurrency import run_in_threadpool
from ...core.security import Role, require_roles
from ...core.exceptions import BusinessError
from ...schemas.report import ReportCreate, ReportCreated, Report, ReportPage, Media, MediaPage, ReportProgress
from ...services import report_service as svc, storage_service as storage
router=APIRouter(tags=['reports'])
citizen=require_roles(Role.citizen)
reader=require_roles(Role.citizen,Role.coordinator)
@router.post('/reports',response_model=ReportCreated,status_code=201,operation_id='post_reports')
def create(body:ReportCreate,user=Depends(citizen),key:str|None=Header(None,alias='Idempotency-Key',max_length=200)):
    return svc.create(user,body,key)
@router.get('/reports/me',response_model=ReportPage,operation_id='get_reports_me')
def mine(user=Depends(citizen),limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0)):
    return svc.listing(user,limit,offset)
@router.get('/reports',response_model=ReportPage,operation_id='get_reports')
def listing(user=Depends(require_roles(Role.coordinator)),limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0)):
    return svc.listing(user,limit,offset)
@router.get('/reports/{id}',response_model=Report,operation_id='get_reports_id')
def detail(id:UUID,user=Depends(reader)): return svc.detail(user,id)
@router.get('/reports/{id}/status',response_model=ReportProgress,operation_id='get_reports_id_status')
def progress(id:UUID,user=Depends(reader)): return svc.progress(user,id)
@router.post('/reports/{id}/submit',response_model=ReportProgress,status_code=202,operation_id='post_reports_id_submit')
def submit(id:UUID,user=Depends(citizen)): return svc.progress(user,id,True)
@router.get('/reports/{id}/media',response_model=MediaPage,operation_id='get_reports_id_media')
def media(id:UUID,user=Depends(reader),limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0)):
    return svc.media(user,id,limit,offset)
@router.post('/reports/{id}/media',response_model=Media,status_code=201,operation_id='post_reports_id_media',openapi_extra={'requestBody':{'required':True,'content':{'multipart/form-data':{'schema':{'type':'object','properties':{'file':{'type':'string','format':'binary'}},'required':['file']}}}}})
async def upload(id:UUID,request:Request,user=Depends(citizen)):
    # Bound the entire multipart request before parsing.
    from email.parser import BytesParser
    from email.policy import default
    ct=request.headers.get('content-type','')
    if not ct.lower().startswith('multipart/form-data;') or '\r' in ct or '\n' in ct: raise BusinessError(415,'MULTIPART_REQUIRED','Multipart file required')
    raw=bytearray()
    async for chunk in request.stream():
        if len(raw)+len(chunk)>storage.MAX_BYTES+65536: raise BusinessError(413,'IMAGE_TOO_LARGE','Request too large')
        raw.extend(chunk)
    msg=BytesParser(policy=default).parsebytes(b'Content-Type: '+ct.encode()+b'\r\n\r\n'+raw)
    parts=list(msg.iter_parts())
    if len(parts)!=1 or parts[0].get_param('name',header='content-disposition')!='file' or parts[0].is_multipart(): raise BusinessError(422,'FILE_REQUIRED','Exactly one file required')
    data=parts[0].get_payload(decode=True)
    if not isinstance(data,bytes): raise BusinessError(422,'FILE_REQUIRED','File required')
    return await run_in_threadpool(svc.add_media,user,id,data,parts[0].get_content_type())
