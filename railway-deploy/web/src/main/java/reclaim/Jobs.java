package reclaim;
import static reclaim.Db.*;
import static reclaim.Api.*;
import java.util.*;
import java.sql.Connection;
import java.nio.file.*;
import java.net.URI;
import java.net.http.*;
import java.time.Duration;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.web.bind.annotation.*;

@RestController
class Jobs {
 static final String SERVICE=env("SERVICE_TOKEN","dev-internal-change-me");
 static final HttpClient HTTP=HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).connectTimeout(Duration.ofSeconds(5)).build();
 static final boolean RABBIT=Boolean.parseBoolean(env("RABBIT_ENABLED","false"));
 static void internal(HttpServletRequest r){require(MessageDigest.isEqual(SERVICE.getBytes(StandardCharsets.UTF_8),Objects.toString(r.getHeader("X-Service-Token"),"").getBytes(StandardCharsets.UTF_8)),403,"Internal service only");}
 static String request(String path,Object data)throws Exception{var req=HttpRequest.newBuilder(URI.create(env("MATCH_URL","http://127.0.0.1:8000")+path)).timeout(Duration.ofSeconds(180)).header("Content-Type","application/json").header("X-Service-Token",SERVICE).POST(HttpRequest.BodyPublishers.ofString(json(data))).build();var res=HTTP.send(req,HttpResponse.BodyHandlers.ofString());if(res.statusCode()!=200)throw new IOException("Matching service returned "+res.statusCode());return res.body();}
 static class IOException extends RuntimeException{IOException(String s){super(s);}}
 @Scheduled(fixedDelay=60000) public void expiry(){try{tx(c->{Api.expire(c);return null;});}catch(Exception e){System.err.println("Expiration task failed");}}
 @Scheduled(fixedDelay=300000,initialDelay=30000) public void reindex(){try{
  var response=HTTP.send(HttpRequest.newBuilder(URI.create(env("MATCH_URL","http://127.0.0.1:8000")+"/health")).timeout(Duration.ofSeconds(5)).GET().build(),HttpResponse.BodyHandlers.ofString());if(response.statusCode()!=200)return;Object model=parse(response.body()).get("model");if(!(model instanceof String))return;
  tx(c->{for(var l:rows(c,"SELECT l.id,l.revision FROM listings l LEFT JOIN listing_embeddings e ON e.listing_id=l.id WHERE l.status IN ('ACTIVE','MATCH_FOUND','CLAIM_PENDING') AND l.processing='READY' AND (e.model IS DISTINCT FROM ? OR e.revision IS DISTINCT FROM l.revision) LIMIT 20 FOR UPDATE OF l SKIP LOCKED",model)){String id=l.get("id").toString();int rev=((Number)l.get("revision")).intValue()+1;exec(c,"UPDATE listings SET revision=?,processing='QUEUED' WHERE id=?",rev,id);enqueue(c,id,rev);}return null;});
 }catch(Exception e){System.err.println("Reindex check failed");}}
 @Scheduled(fixedDelay=1500)
 public void tick(){try{
  var jobs=tx(c->rows(c,"SELECT id FROM outbox_events WHERE state='PENDING' AND next_at<=now() ORDER BY next_at LIMIT 6"));
  if(RABBIT&&!jobs.isEmpty()){var factory=new com.rabbitmq.client.ConnectionFactory();factory.setUri(env("RABBIT_URL","amqp://reclaim:reclaim@rabbitmq:5672"));try(var conn=factory.newConnection();var ch=conn.createChannel()){
    ch.queueDeclare("reclaim.dead",true,false,false,null);ch.queueDeclare("reclaim.jobs",true,false,false,Map.of("x-dead-letter-exchange","","x-dead-letter-routing-key","reclaim.dead"));ch.confirmSelect();
    for(var job:jobs){String id=job.get("id").toString();ch.basicPublish("","reclaim.jobs",com.rabbitmq.client.MessageProperties.PERSISTENT_TEXT_PLAIN,id.getBytes(StandardCharsets.UTF_8));ch.waitForConfirmsOrDie(5000);tx(c->exec(c,"UPDATE outbox_events SET next_at=now()+interval '2 minutes' WHERE id=? AND state='PENDING'",id));}
  }}else for(var job:jobs)process(job.get("id").toString());
  // Reclaim stale leases; duplicate delivery is safe.
  tx(c->exec(c,"UPDATE outbox_events SET state='PENDING',next_at=now() WHERE state='RUNNING' AND next_at<now()"));
 }catch(Exception e){System.err.println("Outbox: "+e.getMessage());}}
 @PostMapping("/internal/jobs/{id}") Map<String,Object> run(@PathVariable String id,HttpServletRequest req){internal(req);return obj("outcome",process(id));}
 static String process(String jobId){
  long jobStarted=System.nanoTime();var job=tx(c->one(c,"UPDATE outbox_events SET state='RUNNING', attempts=attempts+1,next_at=now()+interval '10 minutes' WHERE id=? AND state='PENDING' RETURNING *",jobId));if(job==null)return "ignored";
  String lid=job.get("listing_id").toString();int rev=((Number)job.get("revision")).intValue(),attempts=((Number)job.get("attempts")).intValue();
  try{
   var snapshot=tx(c->{var l=listing(c,lid);if(((Number)l.get("revision")).intValue()!=rev||!Set.of("ACTIVE","MATCH_FOUND","CLAIM_PENDING").contains(l.get("status")))return null;var m=pub(c,l);var imgs=new ArrayList<String>();for(var i:rows(c,"SELECT object_key FROM listing_images WHERE listing_id=? ORDER BY id",lid))imgs.add(Base64.getEncoder().encodeToString(Storage.get(i.get("object_key").toString())));return obj("listing",m,"images",imgs);});
   if(snapshot==null){tx(c->exec(c,"UPDATE outbox_events SET state='DONE' WHERE id=?",jobId));return "stale";}
   @SuppressWarnings("unchecked") var a=(Map<String,Object>)snapshot.get("listing");
   String text=List.of("title","description","brand","color","category").stream().map(k->Objects.toString(a.get(k),"")).reduce("",(x,y)->x+" "+y);
   var embedding=parse(request("/embed",obj("text",text,"images",snapshot.get("images"))));validate(embedding);a.put("embedding",embedding);
   // Store embedding before retrieval, with revision guard. Re-rank both image and text candidates.
   boolean saved=tx(c->{var l=must(one(c,"SELECT * FROM listings WHERE id=? FOR UPDATE",lid));if(((Number)l.get("revision")).intValue()!=rev)return false;exec(c,"INSERT INTO listing_embeddings(listing_id,model,data,revision) VALUES(?,?,CAST(? AS jsonb),?) ON CONFLICT(listing_id) DO UPDATE SET model=EXCLUDED.model,data=EXCLUDED.data,revision=EXCLUDED.revision",lid,embedding.get("model"),json(embedding),rev);
    if(vectors()){var images=(List<?>)embedding.get("images");exec(c,"UPDATE listing_embeddings SET text_vector=CAST(? AS vector),image_vector=CAST(? AS vector) WHERE listing_id=?",json(embedding.get("text")),images.isEmpty()?null:json(images.getFirst()),lid);exec(c,"DELETE FROM listing_image_vectors WHERE listing_id=?",lid);for(int i=0;i<images.size();i++)exec(c,"INSERT INTO listing_image_vectors(listing_id,image_index,embedding) VALUES(?,?,CAST(? AS vector))",lid,i,json(images.get(i)));}return true;});
   if(!saved){tx(c->exec(c,"UPDATE outbox_events SET state='DONE' WHERE id=?",jobId));return "stale";}
   var candidates=tx(c->candidateRows(c,a,embedding));var revisions=new HashMap<String,Integer>();for(var candidate:candidates)revisions.put(candidate.get("id").toString(),((Number)candidate.get("revision")).intValue());
   var ranked=JSON.readValue(request("/rank",obj("source",a,"candidates",candidates)),new com.fasterxml.jackson.core.type.TypeReference<List<Map<String,Object>>>(){});
   tx(c->{var l=must(one(c,"SELECT * FROM listings WHERE id=? FOR UPDATE",lid));if(((Number)l.get("revision")).intValue()!=rev||!Set.of("ACTIVE","MATCH_FOUND","CLAIM_PENDING").contains(l.get("status"))){exec(c,"UPDATE outbox_events SET state='DONE' WHERE id=?",jobId);return null;}
    exec(c,"DELETE FROM potential_matches WHERE lost=? OR found=?",lid,lid);
    for(var r:ranked){double score=((Number)r.get("score")).doubleValue();if(score<.42)continue;String other=r.get("id").toString();var b=one(c,"SELECT id,owner,kind,status,revision FROM listings WHERE id=?",other);if(b==null||!Set.of("ACTIVE","MATCH_FOUND","CLAIM_PENDING").contains(b.get("status"))||!Objects.equals(revisions.get(other),((Number)b.get("revision")).intValue()))continue;
     String lost=a.get("type").equals("LOST")?lid:other,found=lost.equals(lid)?other:lid,mid=UUID.nameUUIDFromBytes((lost+":"+found).getBytes(StandardCharsets.UTF_8)).toString();
     exec(c,"INSERT INTO potential_matches(id,lost,found,score,data,lost_revision,found_revision) VALUES(?,?,?,?,CAST(? AS jsonb),?,?) ON CONFLICT(lost,found) DO UPDATE SET score=EXCLUDED.score,data=EXCLUDED.data,lost_revision=EXCLUDED.lost_revision,found_revision=EXCLUDED.found_revision",mid,lost,found,score,json(r),lost.equals(lid)?rev:revisions.get(other),found.equals(lid)?rev:revisions.get(other));
     Api.notify(c,l.get("owner").toString(),"match:"+mid,"New suggested match for "+a.get("title"));Api.notify(c,b.get("owner").toString(),"match:"+mid,"A potential match was found for your listing");
     exec(c,"UPDATE listings SET status='MATCH_FOUND' WHERE id IN (?,?) AND status='ACTIVE'",lid,other);
    }
    exec(c,"UPDATE listings SET processing='READY' WHERE id=?",lid);exec(c,"UPDATE outbox_events SET state='DONE' WHERE id=?",jobId);return null;});io.micrometer.core.instrument.Metrics.timer("reclaim.matching.job").record(System.nanoTime()-jobStarted,java.util.concurrent.TimeUnit.NANOSECONDS);return "done";
  }catch(Exception e){io.micrometer.core.instrument.Metrics.counter("reclaim.processing.failures").increment();System.err.println("Job "+jobId+" failed: "+e.getMessage());tx(c->{exec(c,"UPDATE outbox_events SET state=?,next_at=now()+ (? * interval '1 second') WHERE id=?",attempts>=5?"DEAD":"PENDING",(1<<Math.min(attempts,8))+new Random().nextInt(4),jobId);if(attempts>=5)exec(c,"UPDATE listings SET processing='FAILED' WHERE id=? AND revision=?",lid,rev);return null;});return attempts>=5?"dead":"retry";}
 }
 static void validate(Map<String,Object> e){require(e.get("model") instanceof String && e.get("text") instanceof List && ((List<?>)e.get("text")).size()==384,500,"Invalid text vector");require(e.get("images") instanceof List,500,"Invalid image vectors");for(Object im:(List<?>)e.get("images"))require(im instanceof List&&((List<?>)im).size()==512,500,"Invalid image vector");}
 static List<Map<String,Object>> candidateRows(Connection c,Map<String,Object>a,Map<String,Object> embedding)throws Exception{
  String other=a.get("type").equals("LOST")?"FOUND":"LOST";double lat=((Number)a.get("lat")).doubleValue(),lon=((Number)a.get("lon")).doubleValue();long time=((Number)a.get("time")).longValue();
  var base="SELECT l.*,e.data AS embedding FROM listings l JOIN listing_embeddings e ON e.listing_id=l.id WHERE l.kind=? AND l.category=? AND l.owner<>? AND l.status IN ('ACTIVE','MATCH_FOUND','CLAIM_PENDING') AND e.model=? AND e.revision=l.revision AND l.expires_at>(extract(epoch from now())*1000)::bigint AND l.event_time BETWEEN ? AND ?";
  var args=new ArrayList<Object>(List.of(other,a.get("category"),a.get("owner"),embedding.get("model"),time-90L*86400000,time+90L*86400000));var matched=new LinkedHashMap<String,Map<String,Object>>();
  if(vectors()){
   base+=" AND ST_DWithin(ST_SetSRID(ST_MakePoint(l.lon,l.lat),4326)::geography,ST_SetSRID(ST_MakePoint(?,?),4326)::geography,?)";args.add(lon);args.add(lat);args.add(Double.parseDouble(env("MATCH_RADIUS_KM","25"))*1000);
   var textArgs=new ArrayList<>(args);textArgs.add(json(embedding.get("text")));for(var r:rows(c,base+" AND e.text_vector IS NOT NULL ORDER BY e.text_vector <=> CAST(? AS vector) LIMIT 120",textArgs.toArray()))matched.put(r.get("id").toString(),r);
   var visual=new HashMap<String,Map<String,Object>>();for(Object img:(List<?>)embedding.get("images")){var ar=new ArrayList<Object>();ar.add(json(img));ar.addAll(args);ar.add(json(img));String query=base.replace("SELECT l.*,e.data AS embedding FROM listings l JOIN listing_embeddings e ON e.listing_id=l.id","SELECT l.*,e.data AS embedding,v.embedding <=> CAST(? AS vector) AS distance FROM listing_image_vectors v JOIN listings l ON l.id=v.listing_id JOIN listing_embeddings e ON e.listing_id=l.id")+" ORDER BY v.embedding <=> CAST(? AS vector) LIMIT 120";for(var r:rows(c,query,ar.toArray())){String id=r.get("id").toString();var old=visual.get(id);if(old==null||((Number)r.get("distance")).doubleValue()<((Number)old.get("distance")).doubleValue())visual.put(id,r);}}
   visual.values().stream().sorted(Comparator.comparingDouble(x->((Number)x.get("distance")).doubleValue())).limit(120).forEach(r->matched.put(r.get("id").toString(),r));
  }else{double span=Double.parseDouble(env("MATCH_RADIUS_KM","25"))/111.0;double longitudeSpan=Math.min(180,span/Math.max(.001,Math.cos(Math.toRadians(lat))));base+=" AND l.lat BETWEEN ? AND ? AND (abs(l.lon-?)<=? OR abs(l.lon-?)>=?)";args.addAll(List.of(lat-span,lat+span,lon,longitudeSpan,lon,360-longitudeSpan));for(var r:rows(c,base+" ORDER BY l.created_at DESC LIMIT 240",args.toArray()))matched.put(r.get("id").toString(),r);}
  var out=new ArrayList<Map<String,Object>>();for(var r:matched.values()){var p=pub(c,r);p.put("embedding",r.get("embedding"));p.put("revision",r.get("revision"));out.add(p);}return out;
 }
}
