import Foundation
import Speech
import AVFoundation
import Combine
 
final class SpeechRecognizer: NSObject, ObservableObject {
    @Published var transcript: String = ""
    @Published var isRecording = false
    @Published var problem: String?
    private let recognizer = SFSpeechRecognizer()
    private var request: SFSpeechAudioBufferRecognitionRequest?
    private var task: SFSpeechRecognitionTask?
    private let audioEngine = AVAudioEngine()

    /// Asks for both permissions the first time, then records.
    func start() {
        problem = nil
        SFSpeechRecognizer.requestAuthorization { speech in
            AVAudioApplication.requestRecordPermission { microphone in
                DispatchQueue.main.async {
                    guard speech == .authorized, microphone else {
                        self.problem = "Allow the microphone and speech recognition in Settings, or use Chat to Order."
                        return
                    }
                    do { try self.record() } catch {
                        self.stop()
                        self.problem = "Recording could not start. Try Chat to Order instead."
                    }
                }
            }
        }
    }

    private func record() throws {
        guard !isRecording else { return }
        guard recognizer?.isAvailable == true else { throw CocoaError(.featureUnsupported) }
        let session = AVAudioSession.sharedInstance()
        try? session.setCategory(.record, mode: .measurement, options: .duckOthers)
        try? session.setActive(true, options: .notifyOthersOnDeactivation)

        request = SFSpeechAudioBufferRecognitionRequest()
        guard let request = request else { return }
        let inputNode = audioEngine.inputNode
        let recordingFormat = inputNode.outputFormat(forBus: 0)
        // Without a usable microphone the format is empty and installTap would crash.
        guard recordingFormat.sampleRate > 0, recordingFormat.channelCount > 0 else { throw CocoaError(.featureUnsupported) }
        inputNode.installTap(onBus: 0, bufferSize: 1024, format: recordingFormat) { buffer, _ in
            request.append(buffer)
        }
        audioEngine.prepare()
        try audioEngine.start()
        isRecording = true

        task = recognizer?.recognitionTask(with: request) { [weak self] result, error in
            if let result = result {
                DispatchQueue.main.async { self?.transcript = result.bestTranscription.formattedString }
            }
            if error != nil || (result?.isFinal ?? false) {
                DispatchQueue.main.async { self?.stop() }
            }
        }
    }

    func stop() {
        isRecording = false
        audioEngine.stop()
        audioEngine.inputNode.removeTap(onBus: 0)
        request?.endAudio()
        task?.cancel()
        task = nil
    }
}
