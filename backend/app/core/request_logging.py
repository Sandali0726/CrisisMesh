"""Request metadata only: never log URLs, bodies, headers or exception text."""
import json
import logging
from time import monotonic
from uuid import uuid4

logger = logging.getLogger('uvicorn.error')

class RequestLogging:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        request_id = uuid4().hex
        start = monotonic()
        status = 500
        async def wrapped(message):
            nonlocal status
            if message['type'] == 'http.response.start':
                status = message['status']
                message = dict(message, headers=[(k,v) for k,v in message.get('headers',[]) if k.lower()!=b'x-request-id'] + [(b'x-request-id',request_id.encode())])
            await send(message)
        try:
            await self.app(scope, receive, wrapped)
        finally:
            logger.info(json.dumps({'event':'http_request','request_id':request_id,'status':status,'duration_ms':round((monotonic()-start)*1000,2)}))
