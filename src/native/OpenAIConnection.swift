import AppKit
import Foundation
import Security

let service = "Legal Opinion IR.OpenAI"
let account = "school-project"
let query: [String: Any] = [
    kSecClass as String: kSecClassGenericPassword,
    kSecAttrService as String: service,
    kSecAttrAccount as String: account,
]

func emit(_ value: [String: Any], code: Int32 = 0) -> Never {
    let data = try! JSONSerialization.data(withJSONObject: value)
    FileHandle.standardOutput.write(data + Data([0x0A]))
    exit(code)
}

func getKey() -> (OSStatus, Data?) {
    var request = query
    request[kSecReturnData as String] = true
    request[kSecMatchLimit as String] = kSecMatchLimitOne
    var result: CFTypeRef?
    let status = SecItemCopyMatching(request as CFDictionary, &result)
    return (status, result as? Data)
}

func storeKey(_ key: Data) -> OSStatus {
    var item = query
    item[kSecValueData as String] = key
    let status = SecItemAdd(item as CFDictionary, nil)
    if status != errSecDuplicateItem { return status }
    return SecItemUpdate(query as CFDictionary, [kSecValueData as String: key] as CFDictionary)
}

func authorizeEntry() -> String? {
    let app = NSApplication.shared
    app.setActivationPolicy(.accessory)
    app.activate(ignoringOtherApps: true)

    let alert = NSAlert()
    alert.messageText = "Connect your school OpenAI project"
    alert.informativeText = "Enter an existing project API key from your school-funded project. The key will be saved to macOS Keychain. The connection check only lists available models."
    let entry = NSSecureTextField(frame: NSRect(x: 0, y: 0, width: 390, height: 24))
    entry.placeholderString = "Project API key"
    entry.setAccessibilityLabel("OpenAI project API key")
    alert.accessoryView = entry
    alert.addButton(withTitle: "Save to Keychain and Check")
    alert.addButton(withTitle: "Cancel").keyEquivalent = "\u{1b}"
    alert.window.initialFirstResponder = entry
    let chosen = alert.runModal()
    let value = entry.stringValue.trimmingCharacters(in: .whitespacesAndNewlines)
    entry.stringValue = ""
    return chosen == .alertFirstButtonReturn ? value : nil
}

final class ModelList: NSObject, URLSessionTaskDelegate, @unchecked Sendable {
    func urlSession(_ session: URLSession, task: URLSessionTask,
                    willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest,
                    completionHandler: @escaping (URLRequest?) -> Void) {
        completionHandler(nil)
    }

    func check(_ key: String) {
        let config = URLSessionConfiguration.ephemeral
        config.timeoutIntervalForRequest = 15
        config.timeoutIntervalForResource = 20
        config.requestCachePolicy = .reloadIgnoringLocalCacheData
        let session = URLSession(configuration: config, delegate: self, delegateQueue: nil)
        var request = URLRequest(url: URL(string: "https://api.openai.com/v1/models")!)
        request.setValue("Bearer " + key, forHTTPHeaderField: "Authorization")
        session.dataTask(with: request) { data, response, error in
            defer { session.finishTasksAndInvalidate() }
            guard error == nil, let http = response as? HTTPURLResponse else {
                emit(["status": "network_error", "message": "Could not reach the OpenAI API."], code: 1)
            }
            guard http.statusCode == 200 else {
                let message: String
                switch http.statusCode {
                case 401: message = "The OpenAI API did not authenticate the saved key."
                case 403: message = "The project key cannot list models. Check the key’s read permission for Models."
                case 429: message = "The OpenAI API rate-limited the model check. Try again later."
                default: message = "OpenAI returned HTTP \(http.statusCode) during the model check."
                }
                emit(["status": "api_error", "httpStatus": http.statusCode, "message": message], code: 1)
            }
            guard let data,
                  let payload = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
                  let entries = payload["data"] as? [[String: Any]] else {
                emit(["status": "api_error", "message": "The model list could not be read."], code: 1)
            }
            let allowed = CharacterSet(charactersIn: "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.:")
            let ids = entries.compactMap { $0["id"] as? String }
                .filter { !$0.isEmpty && $0.count <= 200 && $0.rangeOfCharacter(from: allowed.inverted) == nil }
            emit(["status": "verified", "models": Array(Set(ids)).sorted()])
        }.resume()
        dispatchMain()
    }

    func respond(_ key: String) {
        let input = FileHandle.standardInput.readDataToEndOfFile()
        guard input.count <= 8_000_000,
              let payload = try? JSONSerialization.jsonObject(with: input) as? [String: Any],
              payload["store"] as? Bool == false else {
            emit(["status": "invalid_input"], code: 1)
        }
        let config = URLSessionConfiguration.ephemeral
        config.timeoutIntervalForRequest = 360
        config.timeoutIntervalForResource = 600
        let session = URLSession(configuration: config, delegate: self, delegateQueue: nil)
        var request = URLRequest(url: URL(string: "https://api.openai.com/v1/responses")!)
        request.httpMethod = "POST"
        request.httpBody = input
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue("Bearer " + key, forHTTPHeaderField: "Authorization")
        session.dataTask(with: request) { data, response, error in
            guard error == nil, let http = response as? HTTPURLResponse, let data else {
                emit(["status": "network_error"], code: 1)
            }
            guard http.statusCode == 200 else {
                let body = try? JSONSerialization.jsonObject(with: data) as? [String: Any]
                let error = body?["error"] as? [String: Any]
                let code = error?["code"] as? String
                let parameter = error?["param"] as? String
                let allowedParameters = ["model", "reasoning", "reasoning.effort", "text", "text.format",
                                         "text.format.type", "input", "store", "max_output_tokens"]
                let detail = (error?["message"] as? String ?? "")
                    .replacingOccurrences(of: key, with: "[redacted]")
                    .replacingOccurrences(of: #"sk-[a-zA-Z0-9_-]+"#, with: "[redacted]", options: .regularExpression)
                let safeCodes = ["insufficient_quota", "model_not_found", "rate_limit_exceeded", "invalid_api_key",
                                 "unsupported_value", "invalid_request_error", "context_length_exceeded"]
                emit(["status": "api_error", "httpStatus": http.statusCode,
                      "code": safeCodes.contains(code ?? "") ? code! : "provider_error",
                      "parameter": allowedParameters.contains(parameter ?? "") ? parameter! : "",
                      "detail": String(detail.prefix(400))], code: 1)
            }
            FileHandle.standardOutput.write(data)
            exit(0)
        }.resume()
        dispatchMain()
    }
}

let command = CommandLine.arguments.dropFirst().first
switch command {
case "status":
    let status = SecItemCopyMatching(query as CFDictionary, nil)
    if status == errSecItemNotFound { emit(["status": "missing"]) }
    if status != errSecSuccess { emit(["status": "keychain_error", "message": "macOS Keychain is unavailable."], code: 1) }
    emit(["status": "saved"])
case "configure":
    guard let value = authorizeEntry() else { emit(["status": "cancelled"]) }
    guard value.hasPrefix("sk-proj-"), value.count > 20,
          value.unicodeScalars.allSatisfy({ $0.isASCII && !CharacterSet.whitespacesAndNewlines.contains($0) }) else {
        emit(["status": "invalid_input", "message": "Enter an existing project API key."], code: 1)
    }
    guard storeKey(Data(value.utf8)) == errSecSuccess else {
        emit(["status": "keychain_error", "message": "macOS could not save the key to Keychain."], code: 1)
    }
    ModelList().check(value)
case "check", "responses":
    let (status, data) = getKey()
    if status == errSecItemNotFound { emit(["status": "missing"], code: 1) }
    guard status == errSecSuccess, let data, let key = String(data: data, encoding: .utf8) else {
        emit(["status": "keychain_error", "message": "macOS Keychain did not release the school project key."], code: 1)
    }
    if command == "responses" { ModelList().respond(key) }
    ModelList().check(key)
default:
    emit(["status": "invalid_command", "message": "Use status, configure, or check."], code: 2)
}
