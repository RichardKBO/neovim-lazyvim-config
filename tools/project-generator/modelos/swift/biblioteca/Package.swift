// swift-tools-version: 6.4
import PackageDescription

let package = Package(
    name: "@PROJETO@",
    products: [
        .library(name: "Nucleo", targets: ["Nucleo"]),
        .executable(name: "@PROJETO@-exemplo", targets: ["Exemplo"]),
    ],
    targets: [
        .target(name: "Nucleo"),
        .executableTarget(name: "Exemplo", dependencies: ["Nucleo"]),
        .testTarget(name: "NucleoTests", dependencies: ["Nucleo"]),
    ]
)
