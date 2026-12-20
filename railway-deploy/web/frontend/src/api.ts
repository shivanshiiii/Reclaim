export type User={id:string,name:string,email:string,role:string,preferences?:Record<string,boolean>}
export type Listing={id:string,owner:string,title:string,type:'LOST'|'FOUND',category:string,description:string,brand:string,color:string,area:string,lat:number,lon:number,time:number,status:string,processing:string,images:string[],demo:boolean,expiresAt?:number}
export type Match={id:string,score:number,breakdown:{components:Record<string,number|null>,distanceKm:number,explanation:string},listing:Listing,lost:Listing,found:Listing}
export type Claim={id:string,listing_id:string,claimant:string,owner:string,title:string,status:string,evidence:string,files?:string[],riskScore?:number,riskReason?:string,lost_id?:string,unread?:number}
export type Notice={id:string,message:string,read:boolean,created_at:string}
export type Message={id:string,sender:string,body:string,created_at:string,read_at?:string|null}
let token='';let refreshPromise:Promise<{accessToken:string,user:User}>|null=null
export function setToken(t:string){token=t}
export function getToken(){return token}
export async function refresh(){if(!refreshPromise)refreshPromise=fetch('/api/v1/auth/refresh',{method:'POST',credentials:'same-origin'}).then(async r=>{if(!r.ok)throw new Error('Session expired');const data=await r.json();token=data.accessToken;return data}).finally(()=>{refreshPromise=null});return refreshPromise}
export async function api<T=any>(path:string, opt:RequestInit={},retry=true):Promise<T>{
 if(!navigator.onLine&&opt.method&&opt.method!=='GET')throw new Error('You are offline. Reconnect before submitting.')
 const headers=new Headers(opt.headers);if(token)headers.set('Authorization','Bearer '+token)
 if(opt.body&&!(opt.body instanceof FormData))headers.set('Content-Type','application/json')
 const r=await fetch('/api/v1'+path,{...opt,headers,credentials:'same-origin'})
 if(r.status===401&&retry&&!path.startsWith('/auth/')){await refresh();return api(path,opt,false)}
 const data=await r.json().catch(()=>({error:'Service unavailable'}));if(!r.ok)throw new Error(data.error||'Request failed')
 return data
}
export const post=(body:unknown):RequestInit=>({method:'POST',body:JSON.stringify(body)})
export const patch=(body:unknown):RequestInit=>({method:'PATCH',body:JSON.stringify(body)})
export const cats=['Electronics','Wallets & bags','Keys','Jewelry','Clothing','Books','Accessories','Other']

export async function evidenceBlob(path:string):Promise<Blob>{let r=await fetch(path,{headers:{Authorization:"Bearer "+getToken()},credentials:"same-origin"});if(r.status===401){await refresh();r=await fetch(path,{headers:{Authorization:"Bearer "+getToken()}})}if(!r.ok)throw new Error("Evidence unavailable");return r.blob()}
