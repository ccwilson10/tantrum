// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "Tantrum",
    platforms: [.macOS(.v13)],
    products: [
        .library(name: "TantrumCore", targets: ["TantrumCore"]),
        .executable(name: "Tantrum", targets: ["TantrumApp"]),
        .executable(name: "tantrum-bench", targets: ["TantrumBench"]),
    ],
    targets: [
        .target(name: "TantrumCore"),
        .executableTarget(name: "TantrumApp", dependencies: ["TantrumCore"]),
        .executableTarget(name: "TantrumBench", dependencies: ["TantrumCore"]),
        .testTarget(name: "TantrumCoreTests", dependencies: ["TantrumCore"]),
    ]
)
