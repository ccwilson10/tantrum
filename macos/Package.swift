// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "Meltdown",
    platforms: [.macOS(.v13)],
    products: [
        .library(name: "MeltdownCore", targets: ["MeltdownCore"]),
        .executable(name: "Meltdown", targets: ["MeltdownApp"]),
        .executable(name: "meltdown-bench", targets: ["MeltdownBench"]),
    ],
    targets: [
        .target(name: "MeltdownCore"),
        .executableTarget(name: "MeltdownApp", dependencies: ["MeltdownCore"]),
        .executableTarget(name: "MeltdownBench", dependencies: ["MeltdownCore"]),
        .testTarget(name: "MeltdownCoreTests", dependencies: ["MeltdownCore"]),
    ]
)
