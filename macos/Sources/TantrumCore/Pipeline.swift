import Foundation

public enum OutputMode: String, CaseIterable {
    case marked, plain, debug
}

public struct Configuration {
    public var mode: OutputMode = .marked
    public var summary = false
    public var thresholds = [1.0, 1.75, 2.5]
    public var loudnessWeight = 0.5
    public var pitchWeight = 0.3
    public var rateWeight = 0.2
    public var markingFraction = 0.25
    public var polarityThreshold = 0.4
    public var pauseSeconds = 0.7

    public init() {}
}

public struct Scores: Codable {
    public let loudness: Double
    public let pitch: Double?
    public let pitchRange: Double?
    public let rate: Double
    public let intensity: Double
}

public struct Span: Equatable {
    public let start: Int
    public let end: Int
    public let level: Int
}

public struct Result {
    public let words: [Word]
    public let features: [Features]
    public let scores: [Scores]
    public let spans: [Span]
    public let polarity: [Int: Double]
    public let tags: [Int: String]
    public let plain: String
    public let text: String
}

public enum Pipeline {
    public static func run(samples: [Float], words: [Word], baseline: SpeakerBaseline = .init(),
                           config: Configuration = .init()) -> Result {
        var prosody = Prosody()
        prosody.append(samples)
        return run(prosody: prosody, words: words, baseline: baseline, config: config)
    }

    public static func run(prosody: Prosody, words: [Word], baseline: SpeakerBaseline = .init(),
                           config: Configuration = .init()) -> Result {
        let features = prosody.features(for: words)
        let utterance = Profile(features.map(\.vector))
        let speaker = baseline.profile
        let scores = features.map { feature -> Scores in
            let z = feature.vector.enumerated().map { i, value -> Double? in
                guard let local = utterance?.z(value, at: i) else { return nil }
                return speaker?.z(value, at: i).map { (local + $0) / 2 } ?? local
            }
            let pitch = [z[1], z[2]].compactMap { $0 }.max() ?? 0
            let intensity = config.loudnessWeight * (z[0] ?? 0)
                + config.pitchWeight * pitch + config.rateWeight * (z[3] ?? 0)
            return Scores(loudness: z[0] ?? 0, pitch: z[1], pitchRange: z[2],
                          rate: z[3] ?? 0, intensity: intensity)
        }

        let spans = makeSpans(words, scores, config)
        let polarity = Dictionary(grouping: words, by: \.sentence).mapValues {
            Sentiment.score($0.map(\.text).joined(separator: " "))
        }
        var tags: [Int: String] = [:]
        for span in spans where span.level >= 2 {
            let sentence = words[span.start].sentence
            if let score = polarity[sentence] {
                if score <= -config.polarityThreshold { tags[sentence] = "frustrated" }
                if score >= config.polarityThreshold { tags[sentence] = "excited" }
            }
        }

        let plain = protectPrefix(words.map(\.text).joined(separator: " "))
        let text: String
        switch config.mode {
        case .plain:
            text = plain
        case .marked, .debug:
            text = render(words, features, spans, tags, config, scores)
        }
        return Result(words: words, features: features, scores: scores, spans: spans,
                      polarity: polarity, tags: tags, plain: plain, text: text)
    }

    private static func makeSpans(_ words: [Word], _ scores: [Scores], _ config: Configuration) -> [Span] {
        let thresholds = Array(config.thresholds.sorted().prefix(3))
        var levels: [Int: Int] = [:]
        for i in words.indices where !isCode(words[i].text) {
            let level = thresholds.filter { scores[i].intensity >= $0 }.count
            if level > 0 { levels[i] = level }
        }

        let fraction = config.markingFraction.isFinite ? min(0.25, max(0, config.markingFraction)) : 0.25
        let budget = Int(Double(words.count) * fraction)
        let ranked = levels.keys.sorted {
            let a = scores[$0].intensity, b = scores[$1].intensity
            return a == b ? $0 < $1 : a > b
        }
        var selected = Set(ranked.prefix(budget))
        for i in selected.sorted() where selected.count < budget {
            let gap = i + 1
            if selected.contains(i + 2), !selected.contains(gap), !isCode(words[gap].text),
               words[i].sentence == words[i + 2].sentence,
               scores[gap].intensity.isFinite {
                selected.insert(gap)
            }
        }
        var spans: [Span] = []
        for i in selected.sorted() {
            let level = levels[i] ?? 0
            if let last = spans.last, last.end == i - 1, words[last.end].sentence == words[i].sentence {
                spans[spans.count - 1] = Span(start: last.start, end: i, level: max(level, last.level))
            } else {
                spans.append(Span(start: i, end: i, level: level))
            }
        }
        return spans
    }

    private static func isCode(_ text: String) -> Bool {
        if ["/", "_", "::", "()"].contains(where: { text.contains($0) }) { return true }
        let suffix = text.reversed().prefix { ".?!…\"'”’)]".contains($0) }
        if text.dropLast(suffix.count).contains(".") { return true }
        return zip(text, text.dropFirst()).contains { $0.isLowercase && $1.isUppercase }
    }

    private static func render(_ words: [Word], _ features: [Features], _ spans: [Span],
                               _ tags: [Int: String], _ config: Configuration, _ scores: [Scores]) -> String {
        let starts = Dictionary(uniqueKeysWithValues: spans.map { ($0.start, $0) })
        var parts: [String] = []
        var span: Span?
        for i in words.indices {
            let sentence = words[i].sentence
            let pause = features[i].pause >= config.pauseSeconds && i > 0
            let begins = i == 0 || words[i - 1].sentence != sentence
            let ends = i == words.count - 1 || words[i + 1].sentence != sentence
            if pause && (span == nil || begins) { parts.append("…") }
            if begins, let tag = tags[sentence] { parts.append("[\(tag)]") }
            if let start = starts[i] { span = start }

            let content = span?.level == 3 ? words[i].text.uppercased() : words[i].text
            let escaped = content.replacingOccurrences(of: "*", with: "\\*")
            let marks = String(repeating: "*", count: span?.level ?? 0)
            if pause && span != nil && starts[i] == nil { parts.append("…") }
            parts.append((starts[i] == nil ? "" : marks) + escaped + (span?.end == i ? marks : ""))
            if span?.end == i { span = nil }
            if ends && tags[sentence] != nil { parts.append("[/]") }
        }
        if config.summary, let peak = spans.max(by: { $0.level < $1.level }) {
            let tone = tags[words[peak.start].sentence] ?? "neutral"
            parts.insert("(tone: \(tone), peak intensity \(peak.level)/3)", at: 0)
        }
        let text = protectPrefix(parts.joined(separator: " "))
        if config.mode == .debug, let data = try? JSONEncoder().encode(scores),
           let json = String(data: data, encoding: .utf8) {
            return text + "\n\n" + json
        }
        return text
    }

    private static func protectPrefix(_ text: String) -> String {
        guard let first = text.first, "/!#".contains(first) else { return text }
        return " " + text
    }
}
