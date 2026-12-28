import Nucleo

@main
struct App {
    static func main() {
        let pessoa = Pessoa(nome: CommandLine.arguments.dropFirst().first ?? "Swift")
        let mensagem = saudar(pessoa)
        print(mensagem)
    }
}
