import Foundation

public struct SpeakerBaseline: Codable {
    private var calibration: Profile?
    private var history: [[Double?]] = []

    public init() {}

    public mutating func calibrate(with features: [Features]) {
        calibration = Profile(features.map(\.vector))
        history.removeAll()
    }

    public mutating func observe(_ features: [Features]) {
        guard let profile = Profile(features.map(\.vector)) else { return }
        history.append(profile.metrics.map { $0?.center })
        if history.count > 200 { history.removeFirst(history.count - 200) }
    }

    var profile: Profile? {
        history.count >= 20 ? Profile(history) : calibration
    }
}

struct Profile: Codable {
    struct Metric: Codable {
        let center: Double
        let mad: Double
    }

    let metrics: [Metric?]
    private static let floors = [2.0, 1.0, 1.0, 1.0]

    init?(_ rows: [[Double?]]) {
        guard !rows.isEmpty, rows.allSatisfy({ $0.count == Self.floors.count }) else { return nil }
        metrics = Self.floors.indices.map { index in
            let values = rows.compactMap { $0[index] }
            guard let center = median(values) else { return nil }
            let mad = median(values.map { abs($0 - center) }) ?? 0
            return Metric(center: center, mad: max(Self.floors[index], mad))
        }
    }

    func z(_ value: Double?, at index: Int) -> Double? {
        guard let value, index < metrics.count, let metric = metrics[index], metric.mad > 0 else { return nil }
        return (value - metric.center) / metric.mad
    }
}

extension Features {
    var vector: [Double?] { [loudness, pitch, pitchRange, rate] }
}
