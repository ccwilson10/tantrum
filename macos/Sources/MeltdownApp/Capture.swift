#if os(macOS)
import AVFoundation
import Foundation
import Speech
import MeltdownCore

enum CaptureError: LocalizedError {
    case microphone, offlineSpeech, noSpeech, timedOut

    var errorDescription: String? {
        switch self {
        case .microphone: return "No microphone input. Connect or enable a microphone in System Settings."
        case .offlineSpeech: return "Offline English recognition is unavailable. Enable English Dictation in Keyboard settings and try again."
        case .noSpeech: return "No speech was recognized. Speak while recording and try again."
        case .timedOut: return "On-device Speech did not finish. Try again with a shorter recording."
        }
    }
}

final class Capture {
    private let engine = AVAudioEngine()
    private let request = SFSpeechAudioBufferRecognitionRequest()
    private let audioLock = NSLock()
    private let analysis = DispatchQueue(label: "ai.meltdown.prosody", qos: .userInitiated)
    private var prosody = Prosody()
    private var task: SFSpeechRecognitionTask?
    private var converter: AVAudioConverter?
    private var armed = false
    private var ended = false
    private var didFinish = false
    private var didRelease = false
    private var finalWords: [Word]?
    private var timeout: DispatchWorkItem?
    private let completion: (Swift.Result<(Prosody, [Word]), Error>) -> Void

    init(completion: @escaping (Swift.Result<(Prosody, [Word]), Error>) -> Void) {
        self.completion = completion
    }

    func start(with recognizer: SFSpeechRecognizer) throws {
        guard recognizer.supportsOnDeviceRecognition, recognizer.isAvailable else { throw CaptureError.offlineSpeech }
        let input = engine.inputNode
        if input.isVoiceProcessingEnabled { try input.setVoiceProcessingEnabled(false) }
        let format = input.outputFormat(forBus: 0)
        guard format.channelCount > 0, format.sampleRate > 0,
              let mono = AVAudioFormat(standardFormatWithSampleRate: Double(Prosody.sampleRate), channels: 1),
              let converter = AVAudioConverter(from: format, to: mono) else { throw CaptureError.microphone }
        self.converter = converter

        request.requiresOnDeviceRecognition = true
        request.shouldReportPartialResults = true
        request.addsPunctuation = true
        task = recognizer.recognitionTask(with: request) { [weak self] result, error in
            DispatchQueue.main.async {
                if let result, result.isFinal {
                    let words = Self.timedWords(result.bestTranscription)
                    self?.acceptFinal(words)
                } else if let error {
                    self?.finish(.failure(error))
                }
            }
        }

        input.installTap(onBus: 0, bufferSize: AVAudioFrameCount(format.sampleRate * 0.02), format: format) {
            [weak self] buffer, _ in self?.receive(buffer)
        }
        armed = true
        do {
            try engine.start()
        } catch {
            cancel()
            throw error
        }
    }

    func stop() {
        didRelease = true
        closeAudio()
        guard !didFinish, timeout == nil else { return }
        if let finalWords {
            acceptFinal(finalWords)
            return
        }
        let timer = DispatchWorkItem { [weak self] in self?.finish(.failure(CaptureError.timedOut)) }
        timeout = timer
        DispatchQueue.main.asyncAfter(deadline: .now() + .seconds(5), execute: timer)
    }

    func cancel() {
        didFinish = true
        timeout?.cancel()
        closeAudio()
        task?.cancel()
        task = nil
    }

    private func receive(_ input: AVAudioPCMBuffer) {
        audioLock.lock()
        defer { audioLock.unlock() }
        guard !ended, let converter else { return }
        let capacity = AVAudioFrameCount(ceil(Double(input.frameLength) *
                                              converter.outputFormat.sampleRate / converter.inputFormat.sampleRate)) + 32
        guard let output = AVAudioPCMBuffer(pcmFormat: converter.outputFormat, frameCapacity: capacity) else { return }
        var supplied = false
        var error: NSError?
        let status = converter.convert(to: output, error: &error) { _, status in
            status.pointee = supplied ? .noDataNow : .haveData
            if supplied { return nil }
            supplied = true
            return input
        }
        guard status != .error, output.frameLength > 0, let data = output.floatChannelData?[0] else { return }
        request.append(output)
        let samples = Array(UnsafeBufferPointer(start: data, count: Int(output.frameLength)))
        analysis.async { [self] in prosody.append(samples) }
    }

    private func closeAudio() {
        if armed {
            engine.inputNode.removeTap(onBus: 0)
            engine.stop()
            armed = false
        }
        audioLock.lock()
        defer { audioLock.unlock() }
        if !ended {
            ended = true
            request.endAudio()
        }
    }

    private func finish(_ result: Swift.Result<[Word], Error>) {
        guard !didFinish else { return }
        cancel()
        switch result {
        case .success(let words):
            analysis.async { [self] in
                let snapshot = prosody
                DispatchQueue.main.async { self.completion(.success((snapshot, words))) }
            }
        case .failure(let error):
            completion(.failure(error))
        }
    }

    private func acceptFinal(_ words: [Word]) {
        guard !didFinish else { return }
        if didRelease {
            finish(words.isEmpty ? .failure(CaptureError.noSpeech) : .success(words))
        } else {
            finalWords = words
        }
    }

    private static func timedWords(_ transcription: SFTranscription) -> [Word] {
        let text = transcription.formattedString as NSString
        let segments = transcription.segments
        var sentence = 0
        var words: [Word] = []
        for (i, segment) in segments.enumerated() {
            let range = segment.substringRange
            let boundary = i + 1 < segments.count ? segments[i + 1].substringRange.location : text.length
            guard range.location <= text.length, range.length <= text.length - range.location,
                  boundary <= text.length, NSMaxRange(range) <= boundary else { continue }
            let start = i == 0 ? 0 : range.location
            let display = text.substring(with: NSRange(location: start, length: boundary - start))
            let tokens = display.split(whereSeparator: \.isWhitespace)
            for (index, token) in tokens.enumerated() {
                let step = segment.duration / Double(tokens.count)
                let begin = segment.timestamp + Double(index) * step
                words.append(Word(String(token), start: begin, end: begin + step, sentence: sentence))
                let bare = token.trimmingCharacters(in: CharacterSet(charactersIn: "\"'”’)]"))
                if let last = bare.last, ".?!".contains(last) { sentence += 1 }
            }
        }
        return words
    }
}
#endif
