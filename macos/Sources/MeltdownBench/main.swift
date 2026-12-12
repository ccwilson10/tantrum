import Foundation
import MeltdownCore

let words = "okay why is the login test still failing I asked you to fix that an hour ago just revert the whole thing"
    .split(separator: " ").enumerated().map { i, word in
        Word(String(word), start: Double(i) * 0.25, end: Double(i + 1) * 0.25)
    }
let samples = (0..<(words.count * 4_000)).map { i -> Float in
    let loud = (6...7).contains(i / 4_000)
    let amplitude = loud ? 0.35 : 0.088
    return Float(amplitude * sin(2 * .pi * (loud ? 200 : 160) * Double(i) / 16_000))
}
let clock = ContinuousClock()
let runs = 20
var streaming = Duration.zero
var finishing = Duration.zero
for _ in 0..<runs {
    var prosody = Prosody()
    streaming += clock.measure {
        for start in stride(from: 0, to: samples.count, by: 320) {
            prosody.append(Array(samples[start..<start + 320]))
        }
    }
    finishing += clock.measure {
        _ = Pipeline.run(prosody: prosody, words: words)
    }
}
func milliseconds(_ duration: Duration) -> Double {
    let parts = duration.components
    return (Double(parts.seconds) * 1000 + Double(parts.attoseconds) / 1e15) / Double(runs)
}
print(String(format: "Synthetic %.2f s clip, %d runs", Double(samples.count) / 16_000, runs))
print(String(format: "Streaming feature extraction: %.2f ms/clip", milliseconds(streaming)))
print(String(format: "Post-capture alignment, fusion and render: %.2f ms/clip", milliseconds(finishing)))
print("ASR and native paste are not included.")
