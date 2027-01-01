import AVKit
import AppKit
import Sparkle
import UniformTypeIdentifiers
import WebKit

/// AVKit seeks in the original local file. WebKit never receives a movie path
/// or a copy of a potentially very large video through the JSON bridge.
@MainActor private final class MovieSheet: NSPanel {
    override var canBecomeKey: Bool { true }

    init(asset: AVURLAsset, parent: NSWindow) {
        let size = NSSize(width: min(960, parent.frame.width - 28), height: min(660, parent.frame.height - 64))
        super.init(
            contentRect: NSRect(origin: .zero, size: size), styleMask: [.borderless], backing: .buffered, defer: false)
        backgroundColor = .black
        isRestorable = false
        isReleasedWhenClosed = false
        let viewer = AVPlayerView(frame: NSRect(x: 0, y: 0, width: size.width, height: size.height - 44))
        viewer.controlsStyle = .floating
        viewer.showsFullScreenToggleButton = true
        viewer.allowsPictureInPicturePlayback = false
        viewer.player = AVPlayer(playerItem: AVPlayerItem(asset: asset))
        viewer.player?.allowsExternalPlayback = false
        contentView?.addSubview(viewer)
        let done = NSButton(title: "Done", target: self, action: #selector(finish))
        done.frame = NSRect(x: size.width - 83, y: size.height - 37, width: 75, height: 30)
        done.keyEquivalent = "\u{1b}"
        done.appearance = NSAppearance(named: .darkAqua)
        contentView?.addSubview(done)
        let name = NSTextField(labelWithString: asset.url.lastPathComponent)
        name.frame = NSRect(x: 17, y: size.height - 31, width: size.width - 110, height: 19)
        name.lineBreakMode = .byTruncatingMiddle
        name.textColor = .white
        contentView?.addSubview(name)
        parent.beginSheet(self) { _ in
            viewer.player?.pause()
            viewer.player = nil
        }
        makeFirstResponder(viewer)
        viewer.player?.play()
    }

    @objc private func finish() { sheetParent?.endSheet(self) }
    override func cancelOperation(_ sender: Any?) { finish() }
    override func performClose(_ sender: Any?) { finish() }
}

@MainActor
final class Threadline: NSObject, NSApplicationDelegate, WKNavigationDelegate,
    WKScriptMessageHandlerWithReply, SPUUpdaterDelegate, NSMenuItemValidation
{
    private lazy var updates = SPUStandardUpdaterController(
        startingUpdater: false, updaterDelegate: self, userDriverDelegate: nil)
    private var pendingInstall: (() -> Void)?
    private let welcome = NSSize(width: 720, height: 424)
    private let page = Bundle.main.url(forResource: "index", withExtension: "html", subdirectory: "Viewer")!
    private var window: NSWindow!
    private var view: WKWebView!
    private var reader: Reader?
    private let portraits = ContactPortraits()
    private var library: String?
    private let messagesFolder = FileManager.default.homeDirectoryForCurrentUser
        .appendingPathComponent("Library/Messages", isDirectory: true)
    private var scopedSource: URL?
    private var attachmentsFolder: URL?
    private var scopedAttachments: URL?
    private var previousFrame: NSRect?
    private var saving = false {
        didSet {
            if !saving, let install = pendingInstall {
                pendingInstall = nil
                install()
            }
        }
    }
    private var stopMediaExport = false
    private var lastMediaFolder: URL?

    func applicationDidFinishLaunching(_ notification: Notification) {
        signal(SIGPIPE, SIG_IGN)
        makeMenu()
        updates.startUpdater()
        let config = WKWebViewConfiguration()
        config.websiteDataStore = .nonPersistent()
        config.setURLSchemeHandler(portraits, forURLScheme: "threadline-contact")
        config.userContentController.addScriptMessageHandler(self, contentWorld: .page, name: "threadline")
        view = WKWebView(frame: .zero, configuration: config)
        view.navigationDelegate = self
        window = NSWindow(
            contentRect: NSRect(origin: .zero, size: welcome),
            styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView],
            backing: .buffered, defer: false)
        window.title = "Threadline"
        window.isReleasedWhenClosed = false
        window.isRestorable = false
        window.toolbarStyle = .unified
        let toolbar = NSToolbar(identifier: "Threadline")
        toolbar.showsBaselineSeparator = false
        window.toolbar = toolbar
        window.contentView = view
        resize(libraryOpen: false)
        view.loadFileURL(page, allowingReadAccessTo: page.deletingLastPathComponent())
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    private func resize(libraryOpen: Bool) {
        window.titleVisibility = .hidden
        window.titlebarAppearsTransparent = true
        window.contentMinSize = libraryOpen ? NSSize(width: 390, height: 465) : welcome
        if libraryOpen, let frame = previousFrame {
            window.setFrame(frame, display: true)
        } else {
            let screen = window.screen?.visibleFrame.size ?? NSSize(width: 1280, height: 900)
            let size = NSSize(width: min(1220, screen.width - 60), height: min(810, screen.height - 82))
            window.setContentSize(libraryOpen ? size : welcome)
            window.center()
        }
    }

    private func makeMenu() {
        let menu = NSMenu()
        func submenu(_ title: String) -> NSMenu {
            let item = menu.addItem(withTitle: title, action: nil, keyEquivalent: "")
            let sub = NSMenu(title: title)
            item.submenu = sub
            return sub
        }
        let app = submenu("Threadline")
        app.addItem(withTitle: "About Threadline", action: #selector(showAbout(_:)), keyEquivalent: "").target = self
        app.addItem(withTitle: "Check for Updates…", action: #selector(checkForUpdates(_:)), keyEquivalent: "").target =
            self
        app.addItem(
            withTitle: "Automatically Check for Updates", action: #selector(toggleUpdates(_:)),
            keyEquivalent: ""
        ).target = self
        app.addItem(.separator())
        app.addItem(withTitle: "Hide Threadline", action: #selector(NSApplication.hide(_:)), keyEquivalent: "h")
        app.addItem(withTitle: "Quit Threadline", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        let file = submenu("File")
        let edit = submenu("Edit")
        let viewMenu = submenu("View")
        for (menu, title, key, id) in [
            (file, "Export…", "e", "export"), (file, "Close Library", "W", "closeLibrary"),
            (edit, "Find in Conversation", "f", "find"), (edit, "Search All Messages", "k", "filter"),
            (viewMenu, "Toggle Sidebar", "s", "toggle"), (viewMenu, "Jump to Date…", "j", "day"),
            (viewMenu, "All Media", "G", "allMedia"),
            (viewMenu, "Toggle Timeline", "t", "showTimeline"),
            (viewMenu, "Refresh", "r", "reload"), (viewMenu, "Keyboard Shortcuts", "/", "keys"),
        ] {
            let item = menu.addItem(withTitle: title, action: #selector(performAction(_:)), keyEquivalent: key)
            item.target = self
            item.representedObject = id
        }
        file.addItem(.separator())
        file.addItem(withTitle: "Close Window", action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w")
        edit.insertItem(.separator(), at: 0)
        for (title, key, action) in [
            ("Select All", "a", "selectAll:"), ("Paste", "v", "paste:"),
            ("Copy", "c", "copy:"), ("Cut", "x", "cut:"), ("Undo", "z", "undo:"),
        ] {
            edit.insertItem(withTitle: title, action: Selector(action), keyEquivalent: key, at: 0)
        }
        viewMenu.addItem(withTitle: "Minimize", action: #selector(NSWindow.performMiniaturize(_:)), keyEquivalent: "m")
        NSApp.mainMenu = menu
    }

    func validateMenuItem(_ item: NSMenuItem) -> Bool {
        if item.action == #selector(checkForUpdates(_:)) {
            return !saving && updates.updater.canCheckForUpdates
        }
        if item.action == #selector(toggleUpdates(_:)) {
            item.state = updates.updater.automaticallyChecksForUpdates ? .on : .off
        }
        return true
    }

    @objc private func checkForUpdates(_ sender: NSMenuItem) {
        updates.checkForUpdates(sender)
    }

    @objc private func toggleUpdates(_ sender: NSMenuItem) {
        updates.updater.automaticallyChecksForUpdates.toggle()
    }

    func updater(
        _ updater: SPUUpdater, shouldPostponeRelaunchForUpdate item: SUAppcastItem,
        untilInvokingBlock installHandler: @escaping () -> Void
    ) -> Bool {
        guard saving else { return false }
        pendingInstall = installHandler
        return true
    }

    @objc private func showAbout(_ sender: NSMenuItem) {
        let paragraph = NSMutableParagraphStyle()
        paragraph.alignment = .center
        paragraph.paragraphSpacing = 4
        let credits = NSMutableAttributedString(
            string: "Developed by\n",
            attributes: [
                .font: NSFont.systemFont(ofSize: NSFont.smallSystemFontSize),
                .foregroundColor: NSColor.secondaryLabelColor, .paragraphStyle: paragraph,
            ])
        credits.append(
            NSAttributedString(
                string: "Curtis Carlson (@aklarby)",
                attributes: [
                    .font: NSFont.systemFont(ofSize: NSFont.systemFontSize, weight: .medium),
                    .foregroundColor: NSColor.labelColor, .paragraphStyle: paragraph,
                ]))
        credits.addAttribute(
            .link, value: "https://github.com/aklarby",
            range: (credits.string as NSString).range(of: "@aklarby"))
        NSApp.orderFrontStandardAboutPanel(options: [.credits: credits])
    }

    @objc private func performAction(_ sender: NSMenuItem) {
        guard library != nil, window.attachedSheet == nil, let id = sender.representedObject as? String else { return }
        view.callAsyncJavaScript(
            "activate(control)", arguments: ["control": id], in: nil, in: .page, completionHandler: nil)
    }

    func webView(
        _ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
        decisionHandler: @escaping (WKNavigationActionPolicy) -> Void
    ) {
        decisionHandler(action.targetFrame?.isMainFrame == true && action.request.url == page ? .allow : .cancel)
    }

    /// Only the native picker can supply a path to the reader.
    private func chooseSource(requestingAccess: Bool) async -> URL? {
        let panel = NSOpenPanel()
        panel.canChooseDirectories = true
        panel.canChooseFiles = !requestingAccess
        panel.allowsMultipleSelection = false
        panel.canCreateDirectories = false
        if requestingAccess {
            panel.title = "Choose the Messages Folder"
            panel.message = "Choose Messages to let Threadline read your conversations. Your messages stay on this Mac."
            panel.directoryURL = messagesFolder
            panel.prompt = "Choose Messages"
        } else {
            panel.title = "Open Another Library"
            panel.message = "Select a Messages database or the folder containing chat.db and Attachments."
            panel.allowedContentTypes = ["db", "sqlite", "sqlite3"].compactMap { UTType(filenameExtension: $0) }
        }
        return await panel.beginSheetModal(for: window) == .OK ? panel.url : nil
    }

    private func openLibrary(_ action: String) async throws -> String {
        var data: [String: Any] = [:]
        var scope: URL?
        var parent = messagesFolder
        defer { scope?.stopAccessingSecurityScopedResource() }
        if action == "open" {
            // Ask from the foreground app before starting a helper. A metadata
            // lookup can succeed even when macOS blocks the read-only open.
            do {
                let handle = try FileHandle(forReadingFrom: messagesFolder.appendingPathComponent("chat.db"))
                try handle.close()
            } catch CocoaError.fileReadNoSuchFile {
                return #"{"error":"Open Messages and let it sync your conversations to this Mac, then try again."}"#
            } catch {
                return #"{"needsAccess":true,"error":"Choose the Messages folder to continue."}"#
            }
        }
        if action == "database" || action == "authorize" {
            guard let url = await chooseSource(requestingAccess: action == "authorize") else {
                return #"{"value":null}"#
            }
            if url.startAccessingSecurityScopedResource() { scope = url }
            if action == "authorize"
                && url.resolvingSymlinksInPath().path != messagesFolder.resolvingSymlinksInPath().path
            {
                return
                    #"{"error":"Select the Messages folder inside your Library. For a backup, use Open Another Library."}"#
            }
            data["path"] = url.path
            parent = url.hasDirectoryPath ? url : url.deletingLastPathComponent()
        }
        // Start a fresh reader after the user selects the folder. Keep any
        // granted URL in scope across reads until this library closes.
        let candidate = try Reader()
        let result = try await candidate.request(action, data)
        struct OpenStatus: Decodable { let error: String? }
        let status = try JSONDecoder().decode(OpenStatus.self, from: Data(result.utf8))
        if status.error == nil {
            reader = candidate
            library = action
            attachmentsFolder =
                action == "sample" ? nil : parent.appendingPathComponent("Attachments", isDirectory: true)
            scopedSource = scope
            scope = nil
            resize(libraryOpen: true)
        }
        return result
    }

    private func allowAttachments() async throws -> String {
        guard let expected = attachmentsFolder, let active = reader else { return #"{"value":false}"# }
        let panel = NSOpenPanel()
        panel.canChooseDirectories = true
        panel.canChooseFiles = false
        panel.canCreateDirectories = false
        panel.directoryURL = expected
        panel.message = "Choose this library’s Attachments folder to view photos and videos stored on this Mac."
        panel.prompt = "Choose Attachments"
        guard await panel.beginSheetModal(for: window) == .OK, let url = panel.url,
            reader === active
        else { return #"{"value":false}"# }
        guard url.standardizedFileURL.path == expected.standardizedFileURL.path else {
            return #"{"error":"Choose the Attachments folder inside this Messages library."}"#
        }
        let scoped = url.startAccessingSecurityScopedResource()
        var keep = false
        defer { if scoped && !keep { url.stopAccessingSecurityScopedResource() } }
        let answer = try await active.request("allowAttachments", ["path": url.path])
        struct Grant: Decodable { let value: Bool? }
        guard try JSONDecoder().decode(Grant.self, from: Data(answer.utf8)).value == true, reader === active else {
            return #"{"error":"The Attachments folder is unavailable. You can still read messages."}"#
        }
        if scoped {
            scopedAttachments?.stopAccessingSecurityScopedResource()
            scopedAttachments = url
            keep = true
        }
        return answer
    }

    private func savePanel(_ data: [String: Any]) async -> URL? {
        guard let format = data["format"] as? String,
            ["html", "txt", "json", "jsonl", "csv"].contains(format)
        else { return nil }
        let all = data["id"] as? String == "all"
        let ext = all || data["media"] as? Bool == true ? "zip" : format
        let panel = NSSavePanel()
        panel.title = "Export Messages"
        panel.nameFieldStringValue = (all ? "All conversations" : "Conversation") + "." + ext
        if let type = UTType(filenameExtension: ext) { panel.allowedContentTypes = [type] }
        panel.canCreateDirectories = true
        return await panel.beginSheetModal(for: window) == .OK ? panel.url : nil
    }

    /// Keep the destination and the export session on the native side. Only
    /// share IDs, filter values and progress counts cross the WebKit bridge.
    private func exportMedia(_ options: [String: Any], reader: Reader) async throws -> String {
        let panel = NSOpenPanel()
        panel.canChooseDirectories = true
        panel.canChooseFiles = false
        panel.canCreateDirectories = true
        panel.allowsMultipleSelection = false
        panel.prompt = "Save Here"
        let scope = options["mode"] as? String == "selected" ? "the selected items" : "all matching items"
        panel.message = "Save local originals for \(scope) in this folder. Existing files will be kept."
        guard await panel.beginSheetModal(for: window) == .OK, let folder = panel.url else {
            return #"{"value":null}"#
        }
        let scoped = folder.startAccessingSecurityScopedResource()
        defer { if scoped { folder.stopAccessingSecurityScopedResource() } }
        var data = options
        data["destination"] = folder.path
        struct Batch: Decodable {
            struct Counts: Decodable {
                let saved, skipped, total: Int
                let done: Bool
            }
            let value: Counts?
        }
        var result = try await reader.request("exportMedia", data)
        while let counts = try JSONDecoder().decode(Batch.self, from: Data(result.utf8)).value {
            if counts.saved > 0 { lastMediaFolder = folder }
            if counts.done { break }
            view.callAsyncJavaScript(
                "mediaProgress(copied, skipped, total)",
                arguments: ["copied": counts.saved, "skipped": counts.skipped, "total": counts.total],
                in: nil, in: .page, completionHandler: nil)
            result = try await reader.request("mediaNext", ["stop": stopMediaExport])
        }
        return result
    }

    func userContentController(
        _ controller: WKUserContentController, didReceive message: WKScriptMessage,
        replyHandler reply: @escaping @MainActor (Any?, String?) -> Void
    ) {
        guard message.frameInfo.isMainFrame, message.webView === view, view.url == page,
            let body = message.body as? [String: Any], let action = body["action"] as? String,
            var data = body["data"] as? [String: Any]
        else {
            reply(nil, "Unknown request.")
            return
        }
        Task {
            do {
                switch action {
                case "settings":
                    NSWorkspace.shared.open(
                        URL(string: "x-apple.systempreferences:com.apple.preference.security?Privacy_AllFiles")!)
                    return reply("{}", nil)
                case "copyFolder":
                    NSPasteboard.general.clearContents()
                    NSPasteboard.general.setString(messagesFolder.path, forType: .string)
                    return reply("{}", nil)
                case "open", "database", "sample", "authorize":
                    guard library == nil else { return reply(nil, "Close the current library first.") }
                    return reply(try await openLibrary(action), nil)
                case "close":
                    guard !saving else { return reply(nil, "Wait for the export to finish.") }
                    previousFrame = window.frame
                    lastMediaFolder = nil
                    portraits.replace(with: [:])
                    _ = try? await reader?.request(action, [:])
                    scopedAttachments?.stopAccessingSecurityScopedResource()
                    scopedAttachments = nil
                    attachmentsFolder = nil
                    scopedSource?.stopAccessingSecurityScopedResource()
                    scopedSource = nil
                    reader = nil
                    library = nil
                    resize(libraryOpen: false)
                    return reply(#"{"value":true}"#, nil)
                case "contacts":
                    guard let active = reader, library != "sample" else { return reply(nil, "Open Messages first.") }
                    do {
                        let directory =
                            data["enabled"] as? Bool == true ? try await ContactNames.fetch() : ContactNames()
                        guard reader === active else { return reply(nil, "Library closed.") }
                        let result = try await active.request("contacts", ["cards": directory.cards])
                        guard reader === active else { return reply(nil, "Library closed.") }
                        struct Status: Decodable { let error: String? }
                        if try JSONDecoder().decode(Status.self, from: Data(result.utf8)).error == nil {
                            portraits.replace(with: directory.portraits)
                        }
                        return reply(result, nil)
                    } catch {
                        return reply(
                            nil,
                            "Contacts unavailable. Allow Threadline in System Settings → Privacy & Security → Contacts."
                        )
                    }
                case "thumbnail", "downloadPhoto":
                    guard let reader, let id = data["id"] as? Int else { return reply(nil, "No attachment selected.") }
                    let download = action == "downloadPhoto" && library != "sample"
                    return reply(
                        try await reader.thumbnail(id: id, download: download, video: data["video"] as? Bool == true),
                        nil)
                case "playVideo":
                    guard let active = reader, let id = data["id"] as? Int,
                        let movie = try? await active.movie(id: id), reader === active,
                        window.attachedSheet == nil
                    else {
                        return reply(#"{"error":"This video is unavailable or the format isn’t supported."}"#, nil)
                    }
                    _ = MovieSheet(asset: movie, parent: window)
                    return reply(#"{"value":true}"#, nil)
                case "allowAttachments":
                    return reply(try await allowAttachments(), nil)
                case "openMessages":
                    guard library == "open" || library == "authorize",
                        let app = NSWorkspace.shared.urlForApplication(withBundleIdentifier: "com.apple.MobileSMS")
                    else {
                        return reply(nil, "Messages is unavailable.")
                    }
                    _ = try await NSWorkspace.shared.openApplication(at: app, configuration: .init())
                    return reply(#"{"value":true}"#, nil)
                case "exportMedia":
                    guard let reader, !saving, window.attachedSheet == nil else {
                        return reply(nil, "Another operation is in progress.")
                    }
                    saving = true
                    stopMediaExport = false
                    defer { saving = false }
                    return reply(try await exportMedia(data, reader: reader), nil)
                case "stopMediaExport":
                    stopMediaExport = true
                    return reply("{}", nil)
                case "showMediaFolder":
                    guard let folder = lastMediaFolder, NSWorkspace.shared.open(folder) else {
                        return reply(nil, "Couldn’t open the folder.")
                    }
                    return reply("{}", nil)
                case "export":
                    guard !saving else { return reply(nil, "An export is in progress.") }
                    saving = true
                    guard let url = await savePanel(data) else {
                        saving = false
                        return reply("{\"value\":false}", nil)
                    }
                    data["destination"] = url.path
                case "chats", "index", "read", "search", "gallery", "preview":
                    break
                default:
                    return reply(nil, "Unknown request.")
                }
                defer { if action == "export" { saving = false } }
                guard let reader else { return reply(nil, "Open a library first.") }
                let result = try await reader.request(action, data)
                reply(result, nil)
            } catch {
                reply(
                    nil,
                    "Couldn’t reach the local reader. Check that the Mac command line tools are installed and reopen Threadline."
                )
            }
        }
    }

    func applicationDidBecomeActive(_ notification: Notification) {
        guard library != nil else { return }
        view.callAsyncJavaScript("recheckPhotos()", arguments: [:], in: nil, in: .page, completionHandler: nil)
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
}

@main struct Launcher {
    @MainActor static func main() {
        let app = NSApplication.shared
        let delegate = Threadline()
        app.setActivationPolicy(.regular)
        app.delegate = delegate
        withExtendedLifetime(delegate) { app.run() }
    }
}
