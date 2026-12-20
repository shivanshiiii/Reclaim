package reclaim;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.GetMapping;
@Controller
class WebUi {
 @GetMapping({"/login","/register","/forgot","/reset","/explore","/map","/report","/my","/claims","/messages","/notifications","/profile","/admin","/listing/{id}","/edit/{id}","/matches/{id}","/compare/{id}"})
 String app(){return "forward:/index.html";}
}
