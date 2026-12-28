fn main() {
    let nome = std::env::args().nth(1).unwrap_or_else(|| "Cargo".into());
    println!("{}", nucleo::saudar(&nome));
}
