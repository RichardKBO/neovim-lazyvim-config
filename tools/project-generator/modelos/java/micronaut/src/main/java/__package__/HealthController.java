package @JAVA_PACKAGE@;

import io.micronaut.http.MediaType;
import io.micronaut.http.annotation.Controller;
import io.micronaut.http.annotation.Get;

@Controller("/health")
public class HealthController {
    @Get(produces = MediaType.TEXT_PLAIN)
    public String health() {
        return "ok";
    }
}
