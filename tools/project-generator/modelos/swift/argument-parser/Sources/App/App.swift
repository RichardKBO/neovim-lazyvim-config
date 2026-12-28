import ArgumentParser

@main
struct Greeting: ParsableCommand {
    @Argument(help: "Nome a cumprimentar.")
    var name: String = "Swift"

    func run() throws {
        print("Olá, \(name)!")
    }
}
