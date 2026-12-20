import http from 'k6/http'
import {check,sleep} from 'k6'
export const options={vus:Number(__ENV.VUS||10),duration:__ENV.DURATION||'30s',summaryTrendStats:['avg','med','p(95)','p(99)','max'],thresholds:{http_req_failed:['rate<0.05']}}
export default function(){let r=http.get((__ENV.BASE_URL||'http://localhost:8080')+'/api/v1/listings?size=30');check(r,{'HTTP 200':r=>r.status===200});sleep(.1)}
