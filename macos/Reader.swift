import AVFoundation
import Foundation
import ImageIO
import UniformTypeIdentifiers

/// One private subprocess per window. Serializing requests lets us frame a reply
/// with a single newline, including when the index spans many pipe buffers.
actor Reader {
    private let process = Process()
    private let input = Pipe()
    private let output = Pipe()

    init() throws {
        #if BUNDLED_READER
            process.executableURL = Bundle.main.bundleURL.appendingPathComponent("Contents/Helpers/ThreadlineReader")
        #else
            guard let archive = Bundle.main.url(forResource: "threadline", withExtension: "pyz") else {
                throw CocoaError(.fileNoSuchFile)
            }
            process.executableURL = URL(fileURLWithPath: "/usr/bin/python3")
            process.arguments = ["-I", "-S", "-B", archive.path, "--desktop"]
        #endif
        process.standardInput = input
        process.standardOutput = output
        process.standardError = FileHandle.nullDevice
        try process.run()
    }

    func request(_ action: String, _ data: [String: Any]) throws -> String {
        guard process.isRunning else { throw CocoaError(.executableLoad) }
        var line = try JSONSerialization.data(withJSONObject: ["action": action, "data": data])
        line.append(10)
        try input.fileHandleForWriting.write(contentsOf: line)

        var result = Data()
        repeat {
            let bytes = output.fileHandleForReading.availableData
            guard !bytes.isEmpty else {
                throw CocoaError(.fileReadUnknown)
            }
            result.append(bytes)
        } while result.last != 10
        return String(decoding: result, as: UTF8.self)
    }

    /// Keep local paths on the native side. WebKit can request an attachment
    /// ID, but can neither supply a filename nor see the resolved location.
    private struct Location: Decodable {
        struct File: Decodable {
            let path: String?
            let state: String?
        }
        let value: File?
    }

    private func location(id: Int, video: Bool) throws -> Location.File? {
        let result = try request(video ? "videoLocation" : "imageLocation", ["id": id])
        return try JSONDecoder().decode(Location.self, from: Data(result.utf8)).value
    }

    func thumbnail(id: Int, download: Bool, video: Bool = false) async throws -> String {
        let file = try location(id: id, video: video)
        guard let path = file?.path else {
            return try Thumbnail(state: file?.state ?? "missing").response()
        }
        let thumbnail = await Thumbnail.load(URL(fileURLWithPath: path), download: download, video: video)
        return try thumbnail.response()
    }

    func movie(id: Int) async throws -> AVURLAsset? {
        guard let path = try location(id: id, video: true)?.path else { return nil }
        let url = URL(fileURLWithPath: path)
        guard try Thumbnail.unavailable(url, download: false, video: true) == nil else { return nil }
        let asset = localMovie(url)
        guard try await asset.load(.isPlayable), try await !asset.loadTracks(withMediaType: .video).isEmpty
        else { return nil }
        return asset
    }
}

private func localMovie(_ url: URL) -> AVURLAsset {
    AVURLAsset(
        url: url,
        options: [
            AVURLAssetReferenceRestrictionsKey: AVAssetReferenceRestrictions.forbidAll.rawValue,
            AVURLAssetShouldSupportAliasDataReferencesKey: false,
        ])
}

private struct Thumbnail: Encodable {
    let state: String
    var mime: String?
    var bytes: Data?
    var duration: Int?

    // Use the format detected by ImageIO. A misleading filename must not
    // enable other decoders, even when the system type registry is unavailable.
    private static let formats: Set<String> = [
        "public.jpeg", "public.png", "com.compuserve.gif", "org.webmproject.webp",
        "public.heic", "public.heics", "public.heif", "public.avif",
    ]

    func response() throws -> String {
        String(decoding: try JSONEncoder().encode(["value": self]), as: UTF8.self)
    }

    // Scrolling never requests an iCloud download. Only an explicit click can.
    static func unavailable(_ url: URL, download: Bool, video: Bool) throws -> Thumbnail? {
        let values = try url.resourceValues(forKeys: [
            .isRegularFileKey, .fileSizeKey,
            .isUbiquitousItemKey, .ubiquitousItemDownloadingStatusKey, .ubiquitousItemIsDownloadingKey,
        ])
        if values.isUbiquitousItem == true && values.ubiquitousItemDownloadingStatus == .notDownloaded {
            if values.ubiquitousItemIsDownloading == true { return Thumbnail(state: "downloading") }
            guard download else { return Thumbnail(state: "cloud") }
            try FileManager.default.startDownloadingUbiquitousItem(at: url)
            return Thumbnail(state: "downloading")
        }
        guard values.isRegularFile == true, let size = values.fileSize, size > 0 else {
            return Thumbnail(state: "missing")
        }
        if !video && size > 32 * 1024 * 1024 { return Thumbnail(state: "large") }
        if !FileManager.default.isReadableFile(atPath: url.path) { return Thumbnail(state: "folder") }
        return nil
    }

    static func load(_ url: URL, download: Bool, video: Bool) async -> Thumbnail {
        do {
            if let issue = try unavailable(url, download: download, video: video) { return issue }
            if video {
                let asset = localMovie(url)
                let maker = AVAssetImageGenerator(asset: asset)
                maker.appliesPreferredTrackTransform = true
                maker.maximumSize = CGSize(width: 640, height: 640)
                do {
                    let seconds = try await asset.load(.duration).seconds
                    guard seconds.isFinite, seconds > 0, seconds < Double(Int32.max) else {
                        return Thumbnail(state: "unsupported")
                    }
                    let time = CMTime(seconds: min(0.5, seconds / 3), preferredTimescale: 600)
                    let frame = try await maker.image(at: time)
                    return encode(frame.image, duration: max(1, Int(seconds.rounded())))
                } catch {
                    return Thumbnail(state: "unsupported")
                }
            }
            let options: [CFString: Any] = [
                kCGImageSourceCreateThumbnailFromImageAlways: true,
                kCGImageSourceCreateThumbnailWithTransform: true,
                kCGImageSourceThumbnailMaxPixelSize: 640,
                kCGImageSourceShouldCacheImmediately: true,
            ]
            guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
                let type = CGImageSourceGetType(source),
                formats.contains(type as String),
                let image = CGImageSourceCreateThumbnailAtIndex(source, 0, options as CFDictionary)
            else {
                return Thumbnail(state: "unsupported")
            }
            return encode(image)
        } catch CocoaError.fileReadNoPermission {
            return Thumbnail(state: "folder")
        } catch {
            return Thumbnail(state: download ? "failed" : "missing")
        }
    }

    static func encode(_ image: CGImage, duration: Int? = nil) -> Thumbnail {
        let alpha =
            duration == nil && [.first, .last, .premultipliedFirst, .premultipliedLast].contains(image.alphaInfo)
        let format: UTType = alpha ? .png : .jpeg
        let buffer = NSMutableData()
        guard let dest = CGImageDestinationCreateWithData(buffer, format.identifier as CFString, 1, nil)
        else { return Thumbnail(state: "unsupported") }
        CGImageDestinationAddImage(dest, image, [kCGImageDestinationLossyCompressionQuality: 0.84] as CFDictionary)
        guard CGImageDestinationFinalize(dest) else { return Thumbnail(state: "unsupported") }
        return Thumbnail(
            state: "ready", mime: alpha ? "image/png" : "image/jpeg", bytes: buffer as Data, duration: duration)
    }
}
