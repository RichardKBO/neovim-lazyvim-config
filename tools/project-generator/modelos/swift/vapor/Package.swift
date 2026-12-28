// swift-tools-version: 6.4
import PackageDescription

let package = Package(
    name: "@PROJETO@",
    platforms: [.macOS(.v15)],
    products: [.executable(name: "@PROJETO@", targets: ["App"])],
    dependencies: [.package(url: "https://github.com/vapor/vapor.git", from: "4.115.0")],
    targets: [
        .executableTarget(name: "App", dependencies: [.product(name: "Vapor", package: "vapor")]),
        .testTarget(
            name: "AppTests",
            dependencies: ["App", .product(name: "VaporTesting", package: "vapor")]
        ),
    ]
)
