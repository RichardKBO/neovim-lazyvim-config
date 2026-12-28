// swift-tools-version: 6.4
import PackageDescription

let package = Package(
    name: "@PROJETO@",
    platforms: [.macOS(.v15)],
    products: [.executable(name: "@PROJETO@", targets: ["App"])],
    dependencies: [
        .package(url: "https://github.com/hummingbird-project/hummingbird.git", from: "2.29.0"),
    ],
    targets: [
        .executableTarget(
            name: "App",
            dependencies: [.product(name: "Hummingbird", package: "hummingbird")]
        ),
    ]
)
