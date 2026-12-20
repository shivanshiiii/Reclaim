package reclaim;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
final class RateLimit {
 static final String HOST=Db.env("REDIS_HOST","");
 static void redis(String key,int cap){
  try(Socket socket=new Socket()){
   socket.connect(new InetSocketAddress(HOST,Integer.parseInt(Db.env("REDIS_PORT","6379"))),1000);socket.setSoTimeout(1200);
   var in=new BufferedReader(new InputStreamReader(socket.getInputStream(),StandardCharsets.UTF_8));var out=socket.getOutputStream();
   String password=Db.env("REDIS_PASSWORD","");if(!password.isEmpty()){command(out,"AUTH",password);if(!in.readLine().startsWith("+"))throw new IOException("Redis authentication failed");}
   command(out,"EVAL","local n=redis.call('INCR',KEYS[1]);if n==1 then redis.call('EXPIRE',KEYS[1],60) end;return n","1","reclaim:rate:"+key);
   String result=in.readLine();if(result==null||!result.startsWith(":"))throw new IOException("Redis error");
   Api.require(Integer.parseInt(result.substring(1))<=cap,429,"Slow down and retry in a minute");
  }catch(Api.Failure e){throw e;}catch(Exception e){throw new Api.Failure(503,"Rate limiter unavailable; retry shortly");}
 }
 private static void command(OutputStream out,String... args)throws IOException{out.write(("*"+args.length+"\r\n").getBytes(StandardCharsets.UTF_8));for(String arg:args){byte[] b=arg.getBytes(StandardCharsets.UTF_8);out.write(("$"+b.length+"\r\n").getBytes(StandardCharsets.UTF_8));out.write(b);out.write("\r\n".getBytes(StandardCharsets.UTF_8));}out.flush();}
}
