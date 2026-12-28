pub fn saudar(nome: &str) -> String {
    format!("Olá, {nome}!")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sauda_pelo_nome() {
        assert_eq!(saudar("Lia"), "Olá, Lia!");
    }
}
