import httpx
from ..core.config import settings
from ..core.exceptions import BusinessError
MAX_BYTES=10*1024*1024
MIMES={'image/jpeg':'jpg','image/png':'png','image/webp':'webp'}
def validate(data,mime):
    if len(data)>MAX_BYTES: raise BusinessError(413,'IMAGE_TOO_LARGE','Image exceeds 10 MiB')
    valid={'image/jpeg':data.startswith(b'\xff\xd8\xff') and data.endswith(b'\xff\xd9'),'image/png':data.startswith(b'\x89PNG\r\n\x1a\n'),'image/webp':data[:4]==b'RIFF' and data[8:12]==b'WEBP'}
    if not valid.get(mime): raise BusinessError(415,'INVALID_IMAGE','Unsupported image content')
def request(method,path,**kwargs):
    configured=settings().supabase_storage_service_role_key
    key=configured.get_secret_value() if configured else None
    if not key: raise BusinessError(503,'STORAGE_UNCONFIGURED','Evidence storage unavailable')
    base=str(settings().supabase_url).rstrip('/')+'/storage/v1'
    headers={'apikey':key,'Authorization':'Bearer '+key,**kwargs.pop('headers',{})}
    try:
        r=httpx.request(method,base+path,headers=headers,timeout=15,follow_redirects=False,**kwargs)
        r.raise_for_status()
        return r
    except httpx.HTTPError: raise BusinessError(503,'STORAGE_UNAVAILABLE','Evidence storage unavailable') from None
def upload(path,data,mime):
    request('POST','/object/report-evidence/'+path,content=data,headers={'Content-Type':mime,'x-upsert':'true'})
def signed(path):
    r=request('POST','/object/sign/report-evidence/'+path,json={'expiresIn':300})
    try:
        url=r.json()['signedURL']
        if not url.startswith('/object/sign/report-evidence/'): raise ValueError()
        return str(settings().supabase_url).rstrip('/')+'/storage/v1'+url
    except (ValueError,KeyError,TypeError,AttributeError): raise BusinessError(503,'STORAGE_RESPONSE','Invalid storage response') from None
