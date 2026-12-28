// swift-tools-version: 6.4
import PackageDescription

let package = Package(
    name: "@PROJETO@",
    products: [.executable(name: "@PROJETO@", targets: ["App"])],
    targets: [
        .target(name: "Nucleo"),
        .executableTarget(name: "App", dependencies: ["Nucleo"]),
        .testTarget(name: "NucleoTests", dependencies: ["Nucleo"]),
    ]
)
