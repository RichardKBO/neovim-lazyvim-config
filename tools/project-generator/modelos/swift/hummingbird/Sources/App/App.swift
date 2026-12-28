import Foundation
import Hummingbird

struct Health: ResponseCodable {
    let status: String
}

@main
struct Server {
    static func main() async throws {
        let router = Router()
        router.get("health") { _, _ in Health(status: "ok") }

        let port = ProcessInfo.processInfo.environment["PORT"].flatMap(Int.init) ?? 8080
        let app = Application(
            router: router,
            configuration: .init(address: .hostname("127.0.0.1", port: port))
        )
        try await app.runService()
    }
}
