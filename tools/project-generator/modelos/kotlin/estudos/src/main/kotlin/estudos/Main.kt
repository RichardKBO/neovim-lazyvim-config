package estudos

import estudos.modelos.Pessoa
import estudos.servicos.saudar

fun main(args: Array<String>) {
    val pessoa = Pessoa(args.firstOrNull() ?: "Kotlin")
    println(saudar(pessoa))
}
