package estudos.servicos

import estudos.modelos.Pessoa

fun saudar(pessoa: Pessoa): String = "Olá, ${pessoa.nome}!"
