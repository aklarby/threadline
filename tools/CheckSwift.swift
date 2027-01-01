import Foundation
import SwiftParser
import SwiftSyntax

// Only production imports are restricted. An owner ending in / names a folder.
// Add an entry when an SDK or data store has a single place to call it.
let product = "macos/"
let owners: [String: [String]] = [
    "Contacts": ["Contacts.swift"],
    "WebKit": ["main.swift", "Contacts.swift"],
    "Sparkle": ["main.swift"],
    "AppKit": ["main.swift", "icon.swift"],
    "SwiftUI": ["icon.swift"],
    "SQLite3": [],
]

let fileLimit = 1000
let operationLimit = 150

/// Visit the written syntax, including inactive #if branches. A brace or an
/// import inside a comment or a string has no effect on these checks.
final class Check: SyntaxVisitor {
    private let file: String
    private let locations: SourceLocationConverter
    private(set) var problems: [String] = []

    init(file: String, tree: SourceFileSyntax) {
        self.file = file
        locations = SourceLocationConverter(fileName: file, tree: tree)
        super.init(viewMode: .sourceAccurate)
    }

    override func visit(_ node: ImportDeclSyntax) -> SyntaxVisitorContinueKind {
        guard file.hasPrefix(product), let module = node.path.first?.name.text,
            let paths = owners[module.trimmingCharacters(in: CharacterSet(charactersIn: "`"))]
        else {
            return .skipChildren
        }
        let relative = String(file.dropFirst(product.count))
        let permitted = paths.contains { $0.hasSuffix("/") ? relative.hasPrefix($0) : relative == $0 }
        if !permitted {
            let line = node.startLocation(converter: locations).line
            let rule = paths.isEmpty ? "outside the Swift app" : "in " + paths.joined(separator: " or ")
            problems.append("\(file):\(line): error: Keep \(module) \(rule).")
        }
        return .skipChildren
    }

    private func measure(_ node: some SyntaxProtocol, named name: String) {
        let start = node.startLocation(converter: locations).line
        let count = node.endLocation(converter: locations).line - start + 1
        if count > operationLimit {
            problems.append(
                "\(file):\(start): error: \(name) is \(count) lines. Split it into operations of \(operationLimit) lines or fewer."
            )
        }
    }

    override func visit(_ node: FunctionDeclSyntax) -> SyntaxVisitorContinueKind {
        measure(node, named: node.name.text)
        return .visitChildren
    }

    override func visit(_ node: InitializerDeclSyntax) -> SyntaxVisitorContinueKind {
        measure(node, named: "init")
        return .visitChildren
    }

    override func visit(_ node: VariableDeclSyntax) -> SyntaxVisitorContinueKind {
        for binding in node.bindings where binding.accessorBlock != nil {
            measure(binding, named: binding.pattern.trimmedDescription)
        }
        return .visitChildren
    }
}

let files = CommandLine.arguments.dropFirst()
var failed = false
for path in files {
    let file = path.hasPrefix("./") ? String(path.dropFirst(2)) : path
    guard let source = try? String(contentsOfFile: file, encoding: .utf8) else {
        print("\(file):1: error: Cannot read Swift source as UTF-8.")
        failed = true
        continue
    }
    let lines = source.filter(\.isNewline).count + (source.last?.isNewline == false ? 1 : 0)
    if lines > fileLimit {
        print("\(file):1: error: \(lines) lines exceed the \(fileLimit)-line file limit.")
        failed = true
    }
    let tree = Parser.parse(source: source)
    if tree.hasError {
        print("\(file):1: error: SwiftParser could not parse this file. Check the syntax and selected toolchain.")
        failed = true
        continue
    }
    let check = Check(file: file, tree: tree)
    check.walk(tree)
    for message in check.problems {
        print(message)
        failed = true
    }
}
if failed { exit(1) }
print("Swift conventions passed for \(files.count) files.")
