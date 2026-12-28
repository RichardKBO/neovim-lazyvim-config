// swift-tools-version: 6.4
import PackageDescription

let package = Package(
    name: "@PROJETO@",
    products: [.executable(name: "@PROJETO@", targets: ["App"])],
    dependencies: [
        .package(url: "https://github.com/apple/swift-argument-parser.git", from: "1.8.2"),
    ],
    targets: [
        .executableTarget(
            name: "App",
            dependencies: [.product(name: "ArgumentParser", package: "swift-argument-parser")]
        ),
    ]
)
