package reclaim;
import java.sql.*;
import java.util.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import org.springframework.stereotype.Component;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.core.type.TypeReference;

@Component
public class Db {
 public static final ObjectMapper JSON=new ObjectMapper();
 static String env(String k,String d){return System.getenv().getOrDefault(k,d);}
 static Map<String,Object> obj(Object... kv){Map<String,Object> m=new LinkedHashMap<>();for(int i=0;i<kv.length;i+=2)m.put((String)kv[i],kv[i+1]);return m;}
 static String json(Object o){try{return JSON.writeValueAsString(o);}catch(Exception e){throw new IllegalStateException(e);}}
 static Map<String,Object> parse(String o){try{return JSON.readValue(o,new TypeReference<Map<String,Object>>(){});}catch(Exception e){throw new IllegalStateException(e);}}
 static Connection open()throws SQLException{return DriverManager.getConnection(env("DB_URL","jdbc:postgresql://localhost:5432/reclaim"),env("DB_USER","reclaim"),env("DB_PASSWORD","reclaim"));}
 public interface Tx<T>{T apply(Connection c)throws Exception;}
 static <T>T tx(Tx<T> f){try(Connection c=open()){c.setAutoCommit(false);try{T t=f.apply(c);c.commit();return t;}catch(Exception e){c.rollback();throw e;}}catch(Api.Failure e){throw e;}catch(Exception e){throw new IllegalStateException(e);}}
 static PreparedStatement stmt(Connection c,String s,Object... args)throws SQLException{PreparedStatement p=c.prepareStatement(s);for(int i=0;i<args.length;i++)p.setObject(i+1,args[i]);return p;}
 static int exec(Connection c,String s,Object... args)throws SQLException{try(var p=stmt(c,s,args)){return p.executeUpdate();}}
 static List<Map<String,Object>> rows(Connection c,String s,Object... args)throws SQLException{
  try(var p=stmt(c,s,args);var r=p.executeQuery()){List<Map<String,Object>> out=new ArrayList<>();var md=r.getMetaData();while(r.next()){var m=new LinkedHashMap<String,Object>();for(int i=1;i<=md.getColumnCount();i++){Object v=r.getObject(i);if(v instanceof org.postgresql.util.PGobject pg&&pg.getType().equals("jsonb"))v=parse(pg.getValue());if(v instanceof Timestamp)v=v.toString();m.put(md.getColumnLabel(i),v);}out.add(m);}return out;}
 }
 static Map<String,Object> one(Connection c,String s,Object... a)throws SQLException{var l=rows(c,s,a);return l.isEmpty()?null:l.getFirst();}
 static String id(){return UUID.randomUUID().toString();}
 static boolean vectors(){return Boolean.parseBoolean(env("VECTOR_DB","false"));}
 public Db(){boolean flyway=env("MIGRATION_MODE","direct").equals("flyway");if(flyway)org.flywaydb.core.Flyway.configure().dataSource(env("DB_URL","jdbc:postgresql://localhost:5432/reclaim"),env("DB_USER","reclaim"),env("DB_PASSWORD","reclaim")).load().migrate();tx(c->{String[] files=flyway?(vectors()?new String[]{"/db/vector.sql"}:new String[]{}):(vectors()?new String[]{"/db/migration/V1__core.sql","/db/migration/V2__reset.sql","/db/migration/V3__community_workflows.sql","/db/vector.sql"}:new String[]{"/db/migration/V1__core.sql","/db/migration/V2__reset.sql","/db/migration/V3__community_workflows.sql"});for(String file:files){try(InputStream in=Db.class.getResourceAsStream(file)){String sql=new String(Objects.requireNonNull(in).readAllBytes(),StandardCharsets.UTF_8);for(String q:sql.split(";"))if(!q.isBlank())exec(c,q);}}return null;});}
}
