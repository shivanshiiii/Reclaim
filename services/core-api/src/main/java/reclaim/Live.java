package reclaim;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.socket.*;
import org.springframework.web.socket.config.annotation.*;
import org.springframework.web.socket.handler.TextWebSocketHandler;
import org.springframework.scheduling.annotation.Scheduled;
import java.util.concurrent.*;
import java.util.*;
@Configuration @EnableWebSocket
public class Live implements WebSocketConfigurer {
 private static final ConcurrentMap<String,Client> clients=new ConcurrentHashMap<>();
 private record Client(WebSocketSession session,String user,long expires){}
 public void registerWebSocketHandlers(WebSocketHandlerRegistry registry){registry.addHandler(new Handler(),"/ws");}
 private static class Handler extends TextWebSocketHandler {
  @Override public void afterConnectionEstablished(WebSocketSession s)throws Exception{if(clients.size()>=500){s.close(CloseStatus.POLICY_VIOLATION);return;}s.setTextMessageSizeLimit(4096);clients.put(s.getId(),new Client(s,null,System.currentTimeMillis()+10000));}
  @Override protected void handleTextMessage(WebSocketSession s,TextMessage m)throws Exception{
   Client c=clients.get(s.getId());if(c==null||c.user()!=null){s.close(CloseStatus.POLICY_VIOLATION);return;}
   try{String token=m.getPayload();String user=Auth.verify(token);long exp=com.nimbusds.jwt.SignedJWT.parse(token).getJWTClaimsSet().getExpirationTime().getTime();clients.put(s.getId(),new Client(s,user,exp));synchronized(s){s.sendMessage(new TextMessage("ready"));}}catch(Exception e){s.close(CloseStatus.POLICY_VIOLATION);}
  }
  @Override public void afterConnectionClosed(WebSocketSession s,CloseStatus status){clients.remove(s.getId());}
 }
 // Only a generic invalidate signal, and only to explicitly identified authorized account sessions.
 static void changed(String user){clients.values().forEach(c->{if(user.equals(c.user())&&c.expires()>System.currentTimeMillis())try{synchronized(c.session()){if(c.session().isOpen())c.session().sendMessage(new TextMessage("sync"));}}catch(Exception ignored){}});}
 @Scheduled(fixedDelay=10000) void expire(){clients.values().forEach(c->{if(c.expires()<System.currentTimeMillis())try{c.session().close();clients.remove(c.session().getId());}catch(Exception ignored){}});}
}
