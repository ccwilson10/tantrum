import Foundation

public enum Sentiment {
    private static let lexicon: [String: Double] = [
        "amazing": 2.8, "awesome": 3.1, "beautiful": 2.6, "best": 3.2, "better": 1.9,
        "excellent": 2.7, "excited": 2.6, "fantastic": 3, "finally": 0.3, "fun": 2.3,
        "glad": 2, "good": 1.9, "great": 3.1, "happy": 2.7, "helpful": 1.8, "love": 3.2,
        "nice": 1.8, "perfect": 2.7, "success": 2.7, "thanks": 1.9, "wonderful": 2.7,
        "works": 1.4, "working": 0.8, "yes": 1.5,
        "angry": -2.3, "annoyed": -1.8, "awful": -2.5, "bad": -2.5, "broke": -1.8,
        "broken": -2.1, "disappointed": -2.1, "fail": -2.4, "failed": -2.3, "failing": -2.3,
        "failure": -2.3, "frustrated": -2.4, "hate": -2.9, "horrible": -2.5, "impossible": -1.8,
        "ridiculous": -2.3, "ruined": -2.5, "stupid": -2.3, "terrible": -2.6, "useless": -2.5,
        "worst": -3.1, "wrong": -2.1,
    ]
    private static let negators: Set<String> = ["no", "not", "never", "neither", "without", "cannot"]
    private static let boosters: [String: Double] = [
        "really": 0.29, "very": 0.29, "extremely": 0.29, "absolutely": 0.29,
        "totally": 0.29, "so": 0.29, "too": 0.29, "slightly": -0.29, "barely": -0.29,
    ]

    public static func score(_ sentence: String) -> Double {
        let tokens = sentence.replacingOccurrences(of: "’", with: "'")
            .split { !$0.isLetter && $0 != "'" }.map(String.init)
        let lower = tokens.map { $0.lowercased() }
        let mixedCase = tokens.contains { $0.uppercased() != $0 }
        let contrast = lower.lastIndex(of: "but")
        var total = 0.0
        for (i, token) in lower.enumerated() {
            guard var valence = lexicon[token] else { continue }
            let sign = valence > 0 ? 1.0 : -1.0
            if mixedCase && tokens[i].uppercased() == tokens[i] { valence += sign * 0.73 }
            for prior in max(0, i - 3)..<i {
                if let contrast, prior <= contrast, i > contrast { continue }
                if let booster = boosters[lower[prior]] {
                    valence += sign * booster * (1 - Double(i - prior - 1) * 0.05)
                }
            }
            if (max(0, i - 3)..<i).contains(where: { prior in
                if let contrast, prior <= contrast, i > contrast { return false }
                return negators.contains(lower[prior]) || lower[prior].hasSuffix("n't")
            }) {
                valence *= -0.74
            }
            if let contrast { valence *= i < contrast ? 0.5 : 1.5 }
            total += valence
        }
        let emphasis = Double(min(4, sentence.filter { $0 == "!" }.count)) * 0.292
        if total != 0 { total += total > 0 ? emphasis : -emphasis }
        return total / sqrt(total * total + 15)
    }
}
