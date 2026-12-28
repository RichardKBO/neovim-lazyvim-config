package web

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Test

class HealthTest {
    @Test
    fun healthResponds() {
        assertEquals(mapOf("status" to "ok"), HealthController().health())
    }
}
