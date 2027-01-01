import Contacts
import WebKit

struct ContactNames {
    var cards = [[String: Any]]()
    var portraits = [String: String]()

    /// Runs off the main thread. Never send cards to the web view or write a vCard.
    static func fetch() async throws -> ContactNames {
        let store = CNContactStore()
        let status = CNContactStore.authorizationStatus(for: .contacts)
        if status == .denied || status == .restricted {
            throw CNError(.authorizationDenied)
        }
        if status == .notDetermined {
            guard try await store.requestAccess(for: .contacts) else {
                throw CNError(.authorizationDenied)
            }
        }
        let keys: [CNKeyDescriptor] = [
            CNContactFormatter.descriptorForRequiredKeys(for: .fullName),
            CNContactNicknameKey as CNKeyDescriptor,
            CNContactIdentifierKey as CNKeyDescriptor,
            CNContactImageDataAvailableKey as CNKeyDescriptor,
            CNContactOrganizationNameKey as CNKeyDescriptor,
            CNContactPhoneNumbersKey as CNKeyDescriptor,
            CNContactEmailAddressesKey as CNKeyDescriptor,
        ]
        var directory = ContactNames()
        try store.enumerateContacts(with: CNContactFetchRequest(keysToFetch: keys)) { contact, _ in
            let name = [
                CNContactFormatter.string(from: contact, style: .fullName) ?? "",
                contact.nickname, contact.organizationName,
            ].first { !$0.isEmpty }
            guard let name else { return }
            let phones = contact.phoneNumbers.map { $0.value.stringValue }
            let emails = contact.emailAddresses.map { $0.value as String }
            if !phones.isEmpty || !emails.isEmpty {
                var card: [String: Any] = ["name": name, "handles": phones + emails]
                if contact.imageDataAvailable {
                    let token = UUID().uuidString
                    directory.portraits[token] = contact.identifier
                    card["portrait"] = token
                }
                directory.cards.append(card)
            }
        }
        return directory
    }
}

private actor ThumbnailStore {
    private let store = CNContactStore()

    func thumbnail(for identifier: String) -> Data? {
        let keys = [CNContactThumbnailImageDataKey as CNKeyDescriptor]
        let card = try? store.unifiedContact(withIdentifier: identifier, keysToFetch: keys)
        return card?.thumbnailImageData
    }
}

/// An in-memory URL scheme lets WebKit load just the avatars it displays.
/// No Contacts identifiers, address book files or on-disk cache in the viewer.
@MainActor final class ContactPortraits: NSObject, WKURLSchemeHandler {
    private let store = ThumbnailStore()
    private let cache = NSCache<NSString, NSData>()
    private var pending = [ObjectIdentifier: Task<Void, Never>]()
    private var identifiers = [String: String]()

    func replace(with keys: [String: String]) {
        cache.removeAllObjects()
        cache.totalCostLimit = 6 * 1024 * 1024
        identifiers = keys
    }

    func webView(_ webView: WKWebView, start task: WKURLSchemeTask) {
        guard let url = task.request.url, url.host == "portrait",
            let identifier = identifiers[url.lastPathComponent]
        else {
            task.didFailWithError(URLError(.resourceUnavailable))
            return
        }
        let key = ObjectIdentifier(task)
        pending[key] = Task {
            defer { pending[key] = nil }
            let token = url.lastPathComponent
            var bytes = cache.object(forKey: token as NSString) as Data?
            if bytes == nil { bytes = await store.thumbnail(for: identifier) }
            guard !Task.isCancelled else { return }
            guard identifiers[token] == identifier, let bytes, !bytes.isEmpty else {
                task.didFailWithError(URLError(.resourceUnavailable))
                return
            }
            cache.setObject(bytes as NSData, forKey: token as NSString, cost: bytes.count)
            let mime = bytes.first == 0x89 ? "image/png" : "image/jpeg"
            task.didReceive(
                URLResponse(
                    url: url, mimeType: mime, expectedContentLength: bytes.count,
                    textEncodingName: nil))
            task.didReceive(bytes)
            task.didFinish()
        }
    }

    func webView(_ webView: WKWebView, stop task: WKURLSchemeTask) {
        pending.removeValue(forKey: ObjectIdentifier(task))?.cancel()
    }
}
