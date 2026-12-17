import Cocoa
import WebKit
import Darwin

final class AppDelegate: NSObject, NSApplicationDelegate, NSWindowDelegate, WKNavigationDelegate, WKUIDelegate, WKDownloadDelegate {
    var window: NSWindow!
    var web: WKWebView!
    var status: NSTextField!
    var server: Process?
    var timer: Timer?
    var started = Date()
    var loading = false
    var shuttingDown = false
    var port = 0
    var root = ""
    var logURL: URL!
    var lastHealthError = ""

    func log(_ message: String) {
        guard !root.isEmpty else { return }
        let folder = URL(fileURLWithPath: root).appendingPathComponent(".tools/desktop")
        try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let url = folder.appendingPathComponent("launcher.log")
        if !FileManager.default.fileExists(atPath: url.path) { FileManager.default.createFile(atPath: url.path, contents: Data()) }
        if let handle = try? FileHandle(forWritingTo: url) {
            defer { try? handle.close() }; try? handle.seekToEnd()
            try? handle.write(contentsOf: Data("\(Date()) \(message)\n".utf8))
        }
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        root = Bundle.main.object(forInfoDictionaryKey: "AutoSparkProjectRoot") as? String ?? ""
        let menu = NSMenu()
        let appMenu = NSMenu(); let item = NSMenuItem(); item.submenu = appMenu; menu.addItem(item)
        appMenu.addItem(withTitle: "Reload Dashboard", action: #selector(reload), keyEquivalent: "r").target = self
        appMenu.addItem(.separator())
        appMenu.addItem(withTitle: "Quit AutoSpark Analytics", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        let editMenu = NSMenu(title: "Edit"); let edit = NSMenuItem(); edit.submenu = editMenu; menu.addItem(edit)
        editMenu.addItem(withTitle: "Copy", action: #selector(NSText.copy(_:)), keyEquivalent: "c")
        editMenu.addItem(withTitle: "Paste", action: #selector(NSText.paste(_:)), keyEquivalent: "v")
        editMenu.addItem(withTitle: "Select All", action: #selector(NSText.selectAll(_:)), keyEquivalent: "a")
        NSApp.mainMenu = menu
        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1160, height: 800), styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        window.title = "AutoSpark Analytics"; window.minSize = NSSize(width: 740, height: 560)
        window.delegate = self; window.center(); window.setFrameAutosaveName("AutoSparkMainWindow")
        web = WKWebView(frame: window.contentView!.bounds)
        web.autoresizingMask = [.width, .height]; web.navigationDelegate = self; web.uiDelegate = self
        window.contentView!.addSubview(web)
        status = NSTextField(labelWithString: "Starting AutoSpark Analytics…")
        status.font = .systemFont(ofSize: 22, weight: .medium); status.alignment = .center
        status.frame = NSRect(x: 20, y: window.contentView!.bounds.midY, width: window.contentView!.bounds.width - 40, height: 36)
        status.autoresizingMask = [.width, .minYMargin, .maxYMargin]; window.contentView!.addSubview(status)
        window.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true)
        log("Starting native app")
        startServer()
    }
    func freePort() throws -> Int {
        let fd = socket(AF_INET, SOCK_STREAM, 0)
        guard fd >= 0 else { throw NSError(domain: "AutoSpark", code: 1) }
        defer { close(fd) }
        var address = sockaddr_in(); address.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
        address.sin_family = sa_family_t(AF_INET); address.sin_addr.s_addr = inet_addr("127.0.0.1")
        let bound = withUnsafePointer(to: &address) { ptr in ptr.withMemoryRebound(to: sockaddr.self, capacity: 1) { Darwin.bind(fd, $0, socklen_t(MemoryLayout<sockaddr_in>.size)) } }
        guard bound == 0 else { throw NSError(domain: "AutoSpark", code: 2) }
        var size = socklen_t(MemoryLayout<sockaddr_in>.size)
        let result = withUnsafeMutablePointer(to: &address) { ptr in ptr.withMemoryRebound(to: sockaddr.self, capacity: 1) { getsockname(fd, $0, &size) } }
        guard result == 0 else { throw NSError(domain: "AutoSpark", code: 3) }
        return Int(UInt16(bigEndian: address.sin_port))
    }
    func startServer() {
        let fm = FileManager.default
        guard fm.isExecutableFile(atPath: root + "/.venv/bin/python"), fm.fileExists(atPath: root + "/app.py") else {
            fail("The AutoSpark project or Python environment is missing. Keep the project in its original folder, or rebuild this launcher after moving it."); return
        }
        do {
            let folder = URL(fileURLWithPath: root).appendingPathComponent(".tools/desktop")
            try fm.createDirectory(at: folder, withIntermediateDirectories: true)
            logURL = folder.appendingPathComponent("server.log")
            fm.createFile(atPath: logURL.path, contents: Data())
            let log = try FileHandle(forWritingTo: logURL)
            port = try freePort()
            let process = Process(); process.executableURL = URL(fileURLWithPath: root + "/.venv/bin/python")
            process.arguments = [root + "/scripts/desktop_server.py", String(port)]
            process.currentDirectoryURL = URL(fileURLWithPath: root)
            process.standardOutput = log; process.standardError = log
            process.terminationHandler = { [weak self] _ in
                DispatchQueue.main.async {
                    guard let self = self, !self.shuttingDown else { return }
                    self.fail("The local analytics server stopped. Quit and reopen AutoSpark. Startup details are saved in the project’s .tools/desktop/server.log file.")
                }
            }
            server = process; try process.run(); try log.close()
            self.log("Server process \(process.processIdentifier), port \(port)")
            started = Date()
            timer = Timer.scheduledTimer(withTimeInterval: 0.5, repeats: true) { [weak self] _ in self?.checkReady() }
        } catch { fail("AutoSpark could not start: \(error.localizedDescription)") }
    }
    func checkReady() {
        guard !loading, !shuttingDown else { return }
        if Date().timeIntervalSince(started) > 60 { fail("The server did not become ready within a minute. Quit and reopen the app. See .tools/desktop/server.log in the project folder."); return }
        guard server?.isRunning == true else { return }
        var request = URLRequest(url: URL(string: "http://127.0.0.1:\(port)/_stcore/health")!)
        request.timeoutInterval = 1
        URLSession.shared.dataTask(with: request) { [weak self] data, response, error in
            guard error == nil, (response as? HTTPURLResponse)?.statusCode == 200, String(data: data ?? Data(), encoding: .utf8) == "ok" else {
                let message = error?.localizedDescription ?? "HTTP \((response as? HTTPURLResponse)?.statusCode ?? 0), response \(String(data: data ?? Data(), encoding: .utf8) ?? "unreadable")"
                DispatchQueue.main.async { if self?.lastHealthError != message { self?.lastHealthError = message; self?.log("Health check: " + message) } }
                return
            }
            DispatchQueue.main.async {
                guard let self = self, !self.loading, !self.shuttingDown else { return }
                self.loading = true; self.timer?.invalidate(); self.status.isHidden = true
                self.log("Server ready; loading dashboard")
                self.web.load(URLRequest(url: URL(string: "http://127.0.0.1:\(self.port)/")!))
            }
        }.resume()
    }
    func fail(_ message: String) {
        guard !shuttingDown else { return }
        log("Failure: " + message)
        shuttingDown = true; timer?.invalidate()
        let alert = NSAlert(); alert.messageText = "AutoSpark could not continue"; alert.informativeText = message
        alert.addButton(withTitle: "Quit"); alert.runModal(); NSApp.terminate(nil)
    }
    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) { log("Dashboard page loaded") }
    @objc func reload() { web?.reload() }
    func windowWillClose(_ notification: Notification) { NSApp.terminate(nil) }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
    func applicationWillTerminate(_ notification: Notification) {
        log("Application quitting; stopping its server")
        shuttingDown = true; timer?.invalidate()
        if let process = server, process.isRunning {
            let pid = process.processIdentifier
            if getpgid(pid) == pid { kill(-pid, SIGTERM) } else { process.terminate() }
        }
    }
    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = action.request.url else { decisionHandler(.cancel); return }
        if action.shouldPerformDownload { decisionHandler(.download); return }
        if url.scheme == "about" || url.scheme == "blob" || (url.host == "127.0.0.1" && url.port == port) { decisionHandler(.allow) }
        else { if action.navigationType == .linkActivated { NSWorkspace.shared.open(url) }; decisionHandler(.cancel) }
    }
    func webView(_ webView: WKWebView, decidePolicyFor response: WKNavigationResponse, decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        decisionHandler(response.canShowMIMEType ? .allow : .download)
    }
    func webView(_ webView: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload) { download.delegate = self }
    func webView(_ webView: WKWebView, navigationResponse: WKNavigationResponse, didBecome download: WKDownload) { download.delegate = self }
    func download(_ download: WKDownload, decideDestinationUsing response: URLResponse, suggestedFilename: String, completionHandler: @escaping (URL?) -> Void) {
        let panel = NSSavePanel(); panel.nameFieldStringValue = suggestedFilename
        panel.beginSheetModal(for: window) { result in completionHandler(result == .OK ? panel.url : nil) }
    }
    func webView(_ webView: WKWebView, runOpenPanelWith parameters: WKOpenPanelParameters, initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping ([URL]?) -> Void) {
        let panel = NSOpenPanel(); panel.allowsMultipleSelection = parameters.allowsMultipleSelection
        panel.canChooseDirectories = parameters.allowsDirectories; panel.canChooseFiles = true
        panel.beginSheetModal(for: window) { result in completionHandler(result == .OK ? panel.urls : nil) }
    }
}

let app = NSApplication.shared
app.setActivationPolicy(.regular)
let delegate = AppDelegate(); app.delegate = delegate; app.run()
