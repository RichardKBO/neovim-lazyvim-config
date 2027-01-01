package @JAVA_PACKAGE@;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class HealthResourceTest {
    @Test
    void reportsHealthy() {
        assertEquals("ok", new HealthResource().health());
    }
}
