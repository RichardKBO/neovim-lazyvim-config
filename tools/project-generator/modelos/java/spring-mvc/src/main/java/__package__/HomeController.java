package @JAVA_PACKAGE@;

import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;

@Controller
class HomeController {
    @GetMapping("/")
    String index(Model model) {
        model.addAttribute("heading", "Hello, Spring MVC!");
        return "index";
    }
}
