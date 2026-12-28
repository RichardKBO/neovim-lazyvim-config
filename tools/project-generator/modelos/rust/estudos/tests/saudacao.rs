use nucleo::{modelos::Pessoa, servicos::saudar};

#[test]
fn sauda_pelo_nome() {
    let pessoa = Pessoa { nome: "Lia".into() };
    assert_eq!(saudar(&pessoa), "Olá, Lia!");
}
