import Testing
import VaporTesting

@testable import App

@Test
func healthResponds() async throws {
    try await withApp { app in
        try configure(app)
        try await app.testing().test(.GET, "health") { response in
            #expect(response.status == .ok)
            let health = try response.content.decode(Health.self)
            #expect(health.status == "ok")
        }
    }
}
