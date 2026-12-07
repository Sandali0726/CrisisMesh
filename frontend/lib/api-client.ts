import {supabase} from './supabase';import {ApiError} from './errors';
export async function api<T>(path:string, options:RequestInit & {public?:boolean}={}):Promise<T>{
 if(!path.startsWith('/')||path.startsWith('//')||path.includes('\\')||path.split('/').some(p=>p==='..'||p==='.'||/%2e/i.test(p)))throw new Error('Invalid API path');
 const {public:anonymous=false,...init}=options;const headers=new Headers(init.headers);headers.delete('Authorization');
 if(!anonymous){const {data,error}=await supabase().auth.getSession();if(error||!data.session)throw new ApiError(401,'Sign in required');headers.set('Authorization',`Bearer ${data.session.access_token}`);}
 if(typeof init.body==='string'&&!headers.has('Content-Type'))headers.set('Content-Type','application/json');
 const base=(process.env.NEXT_PUBLIC_API_BASE_URL||'http://localhost:8001/api/v1').replace(/\/$/,'');
 const res=await fetch(base+path,{...init,headers,cache:'no-store',redirect:'error'});const body=await res.text();let parsed: any;try{parsed=body?JSON.parse(body):undefined}catch{parsed=undefined}
 if(!res.ok)throw new ApiError(res.status,parsed?.detail??`HTTP ${res.status}`);if(body&&parsed===undefined)throw new Error('Invalid API response');return parsed as T;
}
