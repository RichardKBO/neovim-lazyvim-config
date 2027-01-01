package @JAVA_PACKAGE@;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;
import org.springframework.ui.ExtendedModelMap;

class HomeControllerTest {
    @Test
    void selectsTheIndexView() {
        var model = new ExtendedModelMap();
        assertEquals("index", new HomeController().index(model));
        assertEquals("Hello, Spring MVC!", model.get("heading"));
    }
}
