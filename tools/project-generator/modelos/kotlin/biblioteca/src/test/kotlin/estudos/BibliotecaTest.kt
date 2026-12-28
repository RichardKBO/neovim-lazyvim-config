package estudos

import kotlin.test.Test
import kotlin.test.assertEquals

class BibliotecaTest {
    @Test
    fun somaTodosOsValores() {
        assertEquals(10, soma(listOf(2, 3, 5)))
    }
}
