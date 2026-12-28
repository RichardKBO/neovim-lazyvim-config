import Vapor

struct Health: Content {
    let status: String
}

func configure(_ app: Application) throws {
    app.get("health") { _ in
        Health(status: "ok")
    }
}

@main
struct Server {
    static func main() async throws {
        let app = try await Application.make(.detect())
        do {
            try configure(app)
            try await app.execute()
        } catch {
            try await app.asyncShutdown()
            throw error
        }
        try await app.asyncShutdown()
    }
}
