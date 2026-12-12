import Foundation
import XCTest
@testable import MeltdownCore

final class PipelineTests: XCTestCase {
    private let labels = ["this", "test", "still", "will", "not", "work", "for", "us"]

    func testTwelveDecibelJumpMarksExactlyOneWord() {
        let result = fixture(amplitude: { $0 == 3 ? 0.4 : 0.1 })
        XCTAssertEqual(result.spans, [Span(start: 3, end: 3, level: 3)])
        XCTAssertTrue(result.text.contains("+++will+++"))
    }

    func testPitchShiftRaisesPitchLevelOnlyOnShiftedWord() {
        let result = fixture(frequency: { $0 == 3 ? 240 : 160 })
        XCTAssertGreaterThan(result.scores[3].pitch ?? 0, 5)
        for i in labels.indices where i != 3 {
            XCTAssertEqual(result.scores[i].pitch ?? .nan, 0, accuracy: 0.05)
        }
    }

    func testBudgetCodeAndEscapes() {
        let tokens = ["auth_service.py", "getUser()!", "TestCase", "src/foo", "Foo::Bar", "x*y+z", "work,", "now^\\!..."]
        let amplitudes = [0.8, 0.8, 0.8, 0.8, 0.8, 0.3, 0.25, 0.1]
        let result = fixture(tokens, amplitude: { amplitudes[$0] }, config: {
            $0.thresholds = [-20, -15, -10]
            $0.rateWeight = 0
        })
        XCTAssertEqual(result.spans, [Span(start: 5, end: 6, level: 3)])
        XCTAssertEqual(result.text, #"auth_service.py getUser()! TestCase src/foo Foo::Bar +++x*y\+z work+++, now\^\\\!\..."#)

        let short = fixture(["one", "two", "three"], config: { $0.thresholds = [-3, -2, -1] })
        XCTAssertTrue(short.spans.isEmpty)
    }

    func testPauseAndCommandSafety() {
        let samples = tone(count: 8) { i in i == 3 ? 0.4 : 0.1 }
        let words = ["!why", "is", "it", "broken", "hate", "it", "try", "again"].enumerated().map { i, word in
            let start = Double(i) * 0.5 + (i >= 6 ? 0.8 : 0)
            return Word(word, start: start, end: start + 0.5, sentence: i >= 6 ? 1 : 0)
        }
        let result = Pipeline.run(samples: samples, words: words)
        XCTAssertLessThanOrEqual(result.polarity[0] ?? 0, -0.4)
        XCTAssertEqual(result.text, "\\!why is it ^^^broken^^^ hate it ... try again")
        XCTAssertTrue(result.plain.hasPrefix(" !"))
    }

    func testSentenceFinalPeriodDoesNotBlockEmphasisOrTone() {
        let tokens = ["I", "hate", "that", "the", "login", "is", "still", "broken."]
        let result = fixture(tokens, amplitude: { $0 == 7 ? 0.4 : 0.1 })
        XCTAssertEqual(result.spans, [Span(start: 7, end: 7, level: 3)])
        XCTAssertEqual(result.text, "I hate that the login is still ^^^broken^^^.")
    }

    func testToneSelectsWrappingFamilyAtEveryIntensity() {
        for (tone, ending, symbol) in [("check", "today.", "+"), ("love", "today!", "!"), ("hate", "today?", "^")] {
            let tokens = ["I", tone, "what", "you", "did", "in", "here", ending]
            for level in 1...3 {
                let result = fixture(tokens, amplitude: { $0 == 7 ? 0.4 : 0.1 }, config: {
                    $0.thresholds = Array([1.0, 1.75, 2.5].prefix(level))
                })
                let punctuation = ending.hasSuffix("!") ? "\\!" : String(ending.suffix(1))
                XCTAssertEqual(result.spans, [Span(start: 7, end: 7, level: level)])
                let marks = String(repeating: symbol, count: level)
                XCTAssertEqual(result.text, "I \(tone) what you did in here \(marks)today\(marks)\(punctuation)")
            }
        }
    }

    func testPolaritySignsAndNegation() {
        for text in ["This is awesome!", "I absolutely love what you did", "That's not terrible"] {
            XCTAssertGreaterThan(Sentiment.score(text), 0, text)
        }
        for text in ["This is broken and awful", "I hate it!", "That is not good"] {
            XCTAssertLessThan(Sentiment.score(text), 0, text)
        }
        XCTAssertEqual(Sentiment.score("List the files"), 0)
        XCTAssertLessThan(Sentiment.score("It was good but it's failing"), 0)
    }

    func testStreamingMatchesBatchAcrossIrregularChunks() {
        let samples = tone(count: labels.count) { $0 == 3 ? 0.4 : 0.1 }
        let words = wordTimings(labels)
        let expected = Pipeline.run(samples: samples, words: words)
        var prosody = Prosody()
        for start in stride(from: 0, to: samples.count, by: 313) {
            prosody.append(Array(samples[start..<min(start + 313, samples.count)]))
        }
        let streamed = Pipeline.run(prosody: prosody, words: words)
        XCTAssertEqual(streamed.scores.map(\.intensity), expected.scores.map(\.intensity))
        XCTAssertEqual(streamed.text, expected.text)
    }

    func testCalibrationScoresWholeUtteranceAndSurvivesPersistence() throws {
        let flat = fixture()
        XCTAssertTrue(flat.spans.isEmpty)
        var baseline = SpeakerBaseline()
        for _ in 0..<19 { baseline.observe(flat.features) }
        let loud = tone(count: labels.count) { _ in 0.65 }
        let words = wordTimings(labels)
        XCTAssertTrue(Pipeline.run(samples: loud, words: words, baseline: baseline).spans.isEmpty)
        baseline.observe(flat.features)
        XCTAssertFalse(Pipeline.run(samples: loud, words: words, baseline: baseline).spans.isEmpty)
        baseline.calibrate(with: flat.features)
        let restored = try JSONDecoder().decode(SpeakerBaseline.self, from: JSONEncoder().encode(baseline))
        let result = Pipeline.run(samples: loud, words: words, baseline: restored)
        XCTAssertEqual(result.scores[0].loudness, 4.06, accuracy: 0.03)
        XCTAssertEqual(result.spans.reduce(0) { $0 + $1.end - $1.start + 1 }, 2)
    }

    private func fixture(_ tokens: [String]? = nil, amplitude: (Int) -> Double = { _ in 0.1 },
                         frequency: (Int) -> Double = { _ in 160 },
                         config: (inout Configuration) -> Void = { _ in }) -> MeltdownCore.Result {
        let words = tokens ?? labels
        var settings = Configuration()
        config(&settings)
        return Pipeline.run(samples: tone(count: words.count, amplitude: amplitude, frequency: frequency),
                            words: wordTimings(words), config: settings)
    }

    private func wordTimings(_ words: [String]) -> [Word] {
        words.enumerated().map { i, word in
            Word(word, start: Double(i) * 0.5, end: Double(i + 1) * 0.5)
        }
    }

    private func tone(count: Int, amplitude: (Int) -> Double, frequency: (Int) -> Double = { _ in 160 }) -> [Float] {
        (0..<count).flatMap { word in
            let amplitude = amplitude(word)
            let step = 2 * Double.pi * frequency(word) / 16_000
            return (0..<8_000).map { Float(amplitude * sin(Double($0) * step)) }
        }
    }
}
