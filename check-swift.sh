#!/bin/bash
# Check tracked files and new Swift sources before they are staged.
set -euo pipefail
cd "$(dirname "$0")"

swiftc=$(xcrun --find swiftc)
host="$(dirname "$swiftc")/../lib/swift/host"
if ! xcrun --find swift-format >/dev/null || [[ ! -d "$host/SwiftParser.swiftmodule" || ! -d "$host/SwiftSyntax.swiftmodule" ]]; then
    echo "Select an Xcode toolchain with swift-format and SwiftParser to run the Swift checks." >&2
    exit 1
fi

# SwiftPM can compile an ignored file locally that a fresh checkout will never see.
while IFS= read -r -d '' file; do
    echo "$file: error: Ignored Swift source. Review it and its .gitignore rule before sharing." >&2
    exit 1
done < <(git ls-files -z --others --ignored --exclude-standard -- 'Sources/*.swift' 'Tests/*.swift')

files=()
while IFS= read -r -d '' file; do
    if [[ -L "$file" ]]; then
        echo "$file: error: Swift source paths must be regular files." >&2
        exit 1
    fi
    if [[ -f "$file" ]]; then files+=("./$file"); fi
done < <(git ls-files -z --cached --others --exclude-standard -- '*.swift')

if [[ ${#files[@]} -eq 0 ]]; then
    echo "No Swift sources found. Run this check from a Git checkout." >&2
    exit 1
fi

xcrun swift-format lint --configuration .swift-format --strict --parallel "${files[@]}"
xcrun swift -I "$host" -L "$host" tools/CheckSwift.swift "${files[@]}"
