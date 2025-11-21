from fastapi import FastAPI, HTTPException, Request, Header,Depends,UploadFile
import asyncio
import httpx
import time
from pydantic import BaseModel, Field, HttpUrl
from typing import Dict, Any
import logging
from fastapi.responses import RedirectResponse, StreamingResponse
import string, random 



app = FastAPI()


class URLItem(BaseModel):
    url: HttpUrl

class Item(BaseModel):
    name:str = Field(...,min_length=1,max_length=50)
    price:float = Field(..., gt=0)
    quantity:int = Field(..., gt=0)

class NodeInput(BaseModel):
    node_id:str
    data: Dict[str,Any]

class NodeOutput(BaseModel):
    node_id:str
    result: Dict[str,Any]







logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

db={}

def generate_short_id(length=6):
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))






max_requests = 5


async def rate_limiter(request: Request):
    client_ip = request.client.host
    current_time = time.time()
    window_size = 60  
    if not hasattr(rate_limiter, "requests"):
        rate_limiter.requests = {}
    
    requests = rate_limiter.requests.get(client_ip, [])
    requests = [req_time for req_time in requests if current_time - req_time < window_size]
    requests.append(current_time)
    rate_limiter.requests[client_ip] = requests

    if len(requests) > max_requests:
        from fastapi import HTTPException
        raise HTTPException(detail="Exceeded Limits, Try after some time", status_code=429)



@app.middleware("http")
async def api_request_time(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration = (time.time() - start) * 1000 
    logger.info(f"{request.method} {request.url.path} - {duration:.2f} ms")
    
    return response


API_KEY="mysecret123"
HEADER="X-API-KEY"

def verify_api(x_api_key:str = Header(...)):
    if x_api_key != API_KEY:
        from fastapi import HTTPException
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    return True

@app.get('/protected-data', dependencies=[Depends(verify_api),Depends(rate_limiter)]) # we can also give boolean value to Depends i.e auth: bool = Depends(verify_api)
def protected_data():
    return {"message": "This is protected data"}

@app.get('/')
def read():
    return {"message": "yess dude"}




async def fetch(url:str): 
    async with httpx.AsyncClient() as client:
        response = await client.get(url) 
        response.raise_for_status()
        return response.json()

cache = {}

def set_cache(key:str):
    item = cache.get(key)
    if not item:
       return None 
    if time.time() > item['expired']:
        del cache[key]
        return None
    return item['value']

async def get_cache(url:str):
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.json()
    


@app.get('/get-cached-posts')
async def get_cached_posts():
    url="https://jsonplaceholder.typicode.com/posts"
    cache_key="posts_data"
    cached_data= set_cache(cache_key)
    if cached_data:
        return {"data": cached_data, "source": "cache"}
    
    data= await get_cache(url)
    cache[cache_key] = {
        "value": data,
        "expired": time.time() + 60  
    }
    return {"data": data, "source": "api"}




@app.post('/shorten-url', dependencies=[Depends(rate_limiter)])
def shorten_url(item: URLItem):
    short_id = generate_short_id()
    while short_id in db:
        short_id = generate_short_id()
    db[short_id] = item.url
    return {"short_url": f"http://127.0.0.1:8000/{short_id}"}

@app.get("/{short_id}")
def redirect_url(short_id: str):
    url = db.get(short_id)
    if not url:
        raise HTTPException(status_code=404, detail="URL not found")
    return RedirectResponse(url)



@app.get('/data')
async def get_data():
    endpoints=["https://jsonplaceholder.typicode.com/comments", "https://jsonplaceholder.typicode.com/photos"]
    fetch_data= await asyncio.gather(*(fetch(url) for url in endpoints))
    return {
        "comments": fetch_data[0],
        "photos": fetch_data[1]
    }


@app.get('/get-photos')
async def get_photos(cursor: int = 0, limit: int = 10):
    url="https://jsonplaceholder.typicode.com/photos"
    photos= await fetch(url)
    filtered_photos= [p for p in photos if p['id'] >= cursor] 
    paginated_photos= filtered_photos[:limit]
    next_cursor = paginated_photos[-1]["id"] if paginated_photos else None

    return {
        "limit": limit,
        "cursor": cursor,
        "next_cursor": next_cursor,
        "results": paginated_photos
    }

@app.get('/comments')
async def get_comments(limit: int = 10, offset: int = 0):
    url="https://jsonplaceholder.typicode.com/comments"
    comments= await fetch(url)
    paginated_comments= comments[offset: offset + limit]  
    
    previous_offset= offset - limit if offset - limit >= 0 else None
    next_offset= offset + limit if offset + limit < len(comments) else None

   
    return {
        "total": len(comments),
        "limit": limit,
        "offset": offset,
        "previous": previous_offset,
        "next": next_offset,
        "results": paginated_comments
    }
 
@app.post('/transform')
def transform(item: Item):
    #function param item -> passing value Item (pydantic model)
    total_cost= item.price * item.quantity

    return{
        "original_item": item.dict(),
        "transformed":{
           "upper_name": item.name.upper(), 
            "total_cost": total_cost

        }
    }




async def get_streaming_data():
    for i in range(1, 11):
        await asyncio.sleep(1)
        yield f"signal chunk {i}"

@app.get('/stream')
async def stream_data():
    async def event_generator():
        async for chunk in get_streaming_data():
            yield f"data: {chunk}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")



@app.post('/uploadfile')
async def upload_file(file: UploadFile):
    content = await file.read()
    file_size = len(content)

    return {
        "filename": file.filename,
        "content_type": file.content_type,
        "size_in_bytes": file_size
    }


@app.post("/langraph/node", response_model=NodeOutput)
def process_node(input: NodeInput):
    result = {"processed_data": input.data}
    return NodeOutput(node_id=input.node_id, result=result)
