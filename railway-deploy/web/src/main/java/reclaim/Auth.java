package reclaim;
import static reclaim.Db.*;
import java.util.*;
import java.time.Instant;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.nio.charset.StandardCharsets;
import com.nimbusds.jwt.*;
import com.nimbusds.jose.*;
import com.nimbusds.jose.crypto.*;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.stereotype.Component;
@Component
class Auth {
 static final BCryptPasswordEncoder bcrypt=new BCryptPasswordEncoder(12);
 static final byte[] KEY=env("JWT_SECRET","local-only-development-secret-change-me-123456").getBytes(StandardCharsets.UTF_8);
 static String digest(String s){try{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(s.getBytes(StandardCharsets.UTF_8)));}catch(Exception e){throw new IllegalStateException(e);}}
 static String jwt(String id){try{var token=new SignedJWT(new JWSHeader(JWSAlgorithm.HS256),new JWTClaimsSet.Builder().subject(id).issuer("reclaim").expirationTime(Date.from(Instant.now().plusSeconds(900))).build());token.sign(new MACSigner(KEY));return token.serialize();}catch(Exception e){throw new IllegalStateException(e);}}
 static String user(HttpServletRequest r){String h=r.getHeader("Authorization");if(h==null||!h.startsWith("Bearer "))throw new Api.Failure(401,"Sign in required");return verify(h.substring(7));}
 static String verify(String raw){try{var t=SignedJWT.parse(raw);var cl=t.getJWTClaimsSet();if(!t.getHeader().getAlgorithm().equals(JWSAlgorithm.HS256)||!t.verify(new MACVerifier(KEY))||!"reclaim".equals(cl.getIssuer())||cl.getExpirationTime().before(new Date()))throw new Exception();String id=cl.getSubject();if(tx(c->one(c,"SELECT id FROM users WHERE id=?",id))==null)throw new Exception();return id;}catch(Exception e){throw new Api.Failure(401,"Sign in required");}}
 static String cookie(HttpServletRequest r){if(r.getCookies()!=null)for(var c:r.getCookies())if(c.getName().equals("reclaim_refresh"))return c.getValue();return "";}
 static void setCookie(HttpServletResponse r,String v,int seconds){r.addHeader("Set-Cookie","reclaim_refresh="+v+"; Path=/api/v1/auth; Max-Age="+seconds+"; HttpOnly; SameSite=Strict"+(Boolean.parseBoolean(env("COOKIE_SECURE","false"))?"; Secure":""));}
 static Map<String,Object> issue(java.sql.Connection c,Map<String,Object> u,HttpServletResponse res)throws Exception{String id=u.get("id").toString();byte[] b=new byte[32];new SecureRandom().nextBytes(b);String refresh=Base64.getUrlEncoder().withoutPadding().encodeToString(b);exec(c,"INSERT INTO refresh_tokens VALUES(?,?,?)",digest(refresh),id,System.currentTimeMillis()+604800000L);setCookie(res,refresh,604800);return obj("accessToken",jwt(id),"user",obj("id",id,"name",u.get("name"),"email",u.get("email"),"role",u.get("role")));}
}
