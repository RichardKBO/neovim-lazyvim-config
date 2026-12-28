// swift-tools-version: 6.4
import PackageDescription

let package = Package(
    name: "@PROJETO@",
    products: [.executable(name: "@PROJETO@", targets: ["App"])],
    targets: [
        .target(name: "TaskCore"),
        .executableTarget(name: "App", dependencies: ["TaskCore"]),
        .testTarget(name: "TaskCoreTests", dependencies: ["TaskCore"]),
    ]
)
