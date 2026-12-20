package reclaim;
import java.io.*;
import java.nio.file.*;
import java.net.URI;
import java.net.http.*;
import java.time.Duration;
final class Storage {
 private static final boolean REMOTE=Db.env("STORAGE_MODE","local").equals("s3");
 private static final Path ROOT=Path.of(Db.env("IMAGE_DIR","data/images"));
 static HttpResponse<byte[]> remote(String key,String method,byte[] data)throws Exception {
  if(!key.matches("[a-f0-9-]{36}\\.jpg"))throw new IllegalArgumentException("invalid image key");
  var b=HttpRequest.newBuilder(URI.create(Db.env("MATCH_URL","http://127.0.0.1:8000")+"/objects/"+key)).timeout(Duration.ofSeconds(25)).header("X-Service-Token",Jobs.SERVICE);
  var req=b.method(method,data==null?HttpRequest.BodyPublishers.noBody():HttpRequest.BodyPublishers.ofByteArray(data)).build();
  var r=Jobs.HTTP.send(req,HttpResponse.BodyHandlers.ofByteArray());if(r.statusCode()>=300)throw new IOException("Object storage returned "+r.statusCode());return r;
 }
 static void put(String key,byte[] data)throws Exception{if(REMOTE)remote(key,"PUT",data);else{Files.createDirectories(ROOT);Files.write(ROOT.resolve(key),data);}}
 static byte[] get(String key)throws Exception{return REMOTE?remote(key,"GET",null).body():Files.readAllBytes(ROOT.resolve(key));}
 static void delete(String key){try{if(REMOTE)remote(key,"DELETE",null);else Files.deleteIfExists(ROOT.resolve(key));}catch(Exception e){System.err.println("Object cleanup failed for "+key);}}
}
