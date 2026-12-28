use clap::Parser;

#[derive(Parser)]
#[command(version, about = "Cumprimenta quem executa o programa.")]
struct Args {
    #[arg(short, long, default_value = "Rust")]
    name: String,
}

fn main() {
    let args = Args::parse();
    println!("Olá, {}!", args.name);
}
