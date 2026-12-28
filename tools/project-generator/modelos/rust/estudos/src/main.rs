use nucleo::{modelos::Pessoa, servicos::saudar};

fn main() {
    let nome = std::env::args().nth(1).unwrap_or_else(|| "Rust".into());
    let pessoa = Pessoa { nome };
    println!("{}", saudar(&pessoa));
}
