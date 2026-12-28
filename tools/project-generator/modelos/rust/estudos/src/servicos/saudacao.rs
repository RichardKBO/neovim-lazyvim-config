use crate::modelos::Pessoa;

pub fn saudar(pessoa: &Pessoa) -> String {
    format!("Olá, {}!", pessoa.nome)
}
