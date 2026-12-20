package reclaim;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.scheduling.annotation.EnableScheduling;

@SpringBootApplication @EnableScheduling
public class Application {
 public static void main(String[] args){SpringApplication.run(Application.class,args);}
 @Bean SecurityFilterChain security(HttpSecurity http)throws Exception {
  // Authentication is explicit at resource boundaries in Api. No session authentication.
  return http.csrf(c->c.disable()).authorizeHttpRequests(a->a.anyRequest().permitAll())
   .headers(h->h.frameOptions(f->f.deny())).build();
 }
}
