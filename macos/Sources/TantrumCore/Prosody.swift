import Foundation

public struct Word {
    public let text: String
    public let start: Double
    public let end: Double
    public let sentence: Int

    public init(_ text: String, start: Double, end: Double, sentence: Int = 0) {
        self.text = text
        self.start = start
        self.end = end
        self.sentence = sentence
    }
}

public struct Features: Codable {
    public let loudness: Double
    public let peakLoudness: Double
    public let pitch: Double?
    public let pitchRange: Double?
    public let rate: Double
    public let pause: Double
}

public struct Prosody {
    public static let sampleRate = 16_000
    private static let window = 640
    private static let hop = 160
    private var pending: [Float] = []
    private var frames: [Frame] = []
    private var processed = 0
    private var differences = [Double](repeating: 1, count: 108)

    private struct Frame {
        let time: Double
        let db: Double
        let pitch: Double?
    }

    public init() {}

    public mutating func append(_ samples: [Float]) {
        pending.append(contentsOf: samples)
        var offset = 0
        while offset + Self.window <= pending.count {
            var power = 0.0
            for sample in pending[offset..<(offset + Self.window)] {
                power += Double(sample * sample)
            }
            let db = 10 * log10(max(1e-10, power / Double(Self.window)))
            let time = Double(processed + offset + Self.window / 2) / Double(Self.sampleRate)
            let pitch = db > -55 ? yin(at: offset) : nil
            frames.append(Frame(time: time, db: db, pitch: pitch))
            offset += Self.hop
        }
        if offset > 0 {
            pending.removeFirst(offset)
            processed += offset
        }
    }

    public func features(for words: [Word]) -> [Features] {
        words.enumerated().map { i, word in
            let start = max(0, word.start - 0.03)
            let end = word.end + 0.03
            var index = frames.partitionPoint { $0.time < start }
            var loudness: [Double] = []
            var pitches: [Double] = []
            while index < frames.count, frames[index].time <= end {
                loudness.append(frames[index].db)
                if let pitch = frames[index].pitch { pitches.append(pitch) }
                index += 1
            }
            let pitchRange = pitches.min().flatMap { low in pitches.max().map { $0 - low } }
            return Features(
                loudness: loudness.isEmpty ? -100 : loudness.reduce(0, +) / Double(loudness.count),
                peakLoudness: loudness.max() ?? -100,
                pitch: median(pitches),
                pitchRange: pitchRange,
                rate: Double(Self.syllables(word.text)) / max(0.05, word.end - word.start),
                pause: i == 0 ? 0 : max(0, word.start - words[i - 1].end)
            )
        }
    }

    private mutating func yin(at offset: Int) -> Double? {
        // Compare at 8 kHz with a fixed-length reference window and paired-sample averaging.
        let minLag = 16
        let maxLag = 107
        let count = 320 - maxLag
        var total = 0.0
        for lag in 1...maxLag {
            var difference: Float = 0
            for i in 0..<count {
                let a = offset + 2 * i
                let b = a + 2 * lag
                let d = pending[a] + pending[a + 1] - pending[b] - pending[b + 1]
                difference += d * d
            }
            total += Double(difference)
            differences[lag] = total > 0 ? Double(difference) * Double(lag) / total : 1
        }
        var lag = minLag
        while lag <= maxLag, differences[lag] >= 0.15 { lag += 1 }
        guard lag <= maxLag else { return nil }
        while lag < maxLag, differences[lag + 1] < differences[lag] { lag += 1 }
        var period = Double(lag)
        if lag < maxLag {
            let left = differences[lag - 1], middle = differences[lag], right = differences[lag + 1]
            let curve = left + right - 2 * middle
            if curve > 0 { period += 0.5 * (left - right) / curve }
        }
        let hz = 8000 / period
        guard (74.5...501).contains(hz) else { return nil }
        return 12 * log2(min(500, max(75, hz)) / 100)
    }

    private static func syllables(_ text: String) -> Int {
        var groups = 0
        var previousWasVowel = false
        for character in text.lowercased() {
            let vowel = "aeiouy".contains(character)
            if vowel && !previousWasVowel { groups += 1 }
            previousWasVowel = vowel
        }
        return max(1, groups)
    }
}

func median(_ values: [Double]) -> Double? {
    guard !values.isEmpty else { return nil }
    let sorted = values.sorted()
    return (sorted[(sorted.count - 1) / 2] + sorted[sorted.count / 2]) / 2
}

private extension Array {
    func partitionPoint(while predicate: (Element) -> Bool) -> Int {
        var lower = 0
        var upper = count
        while lower < upper {
            let mid = lower + (upper - lower) / 2
            if predicate(self[mid]) { lower = mid + 1 } else { upper = mid }
        }
        return lower
    }
}
