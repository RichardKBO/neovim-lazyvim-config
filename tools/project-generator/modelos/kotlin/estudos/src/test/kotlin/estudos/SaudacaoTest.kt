package estudos

import estudos.modelos.Pessoa
import estudos.servicos.saudar
import kotlin.test.Test
import kotlin.test.assertEquals

class SaudacaoTest {
    @Test
    fun saudaPeloNome() {
        assertEquals("Olá, Lia!", saudar(Pessoa("Lia")))
    }
}
