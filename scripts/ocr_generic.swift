import Foundation
import PDFKit
import Vision
import CoreGraphics

struct GenericPage: Codable {
    let pdfPage: Int
    let text: String
    let lines: [String]
}

func parsePageSpec(_ spec: String) -> [Int] {
    var pages: [Int] = []
    for part in spec.split(separator: ",") {
        let t = part.trimmingCharacters(in: .whitespaces)
        if t.contains("-") {
            let b = t.split(separator: "-").compactMap { Int($0) }
            if b.count == 2 && b[0] <= b[1] { pages.append(contentsOf: b[0]...b[1]) }
        } else if let s = Int(t) {
            pages.append(s)
        }
    }
    return Array(Set(pages)).sorted()
}

func renderPage(pdfDoc: PDFDocument, page1: Int, scale: CGFloat) -> CGImage? {
    guard let page = pdfDoc.page(at: page1 - 1) else { return nil }
    let box = page.bounds(for: .mediaBox)
    let w = Int(box.width * scale)
    let h = Int(box.height * scale)
    let cs = CGColorSpaceCreateDeviceRGB()
    let bi = CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue
    guard let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: cs, bitmapInfo: bi) else { return nil }
    ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1))
    ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))
    ctx.saveGState()
    ctx.scaleBy(x: scale, y: scale)
    ctx.translateBy(x: -box.origin.x, y: -box.origin.y)
    page.draw(with: .mediaBox, to: ctx)
    ctx.restoreGState()
    return ctx.makeImage()
}

var pdfPath = "", pagesSpec = "", outPath = "", workers = 6
var i = 1
while i < CommandLine.arguments.count {
    let a = CommandLine.arguments[i]
    if a == "--pdf" && i + 1 < CommandLine.arguments.count { pdfPath = CommandLine.arguments[i + 1]; i += 2 }
    else if a == "--pages" && i + 1 < CommandLine.arguments.count { pagesSpec = CommandLine.arguments[i + 1]; i += 2 }
    else if a == "--out" && i + 1 < CommandLine.arguments.count { outPath = CommandLine.arguments[i + 1]; i += 2 }
    else if a == "--workers" && i + 1 < CommandLine.arguments.count { workers = Int(CommandLine.arguments[i + 1]) ?? 6; i += 2 }
    else { i += 1 }
}

guard let doc = PDFDocument(url: URL(fileURLWithPath: pdfPath)) else {
    fputs("Cannot open PDF\n", stderr); exit(1)
}
let pages = parsePageSpec(pagesSpec).filter { $0 >= 1 && $0 <= doc.pageCount }
let renderLock = NSLock()
let resLock = NSLock()
var results = [Int: GenericPage]()
var done = 0
let q = OperationQueue()
q.maxConcurrentOperationCount = max(1, workers)

for p in pages {
    q.addOperation {
        renderLock.lock()
        let imgOpt = renderPage(pdfDoc: doc, page1: p, scale: 2.0)
        renderLock.unlock()
        var lines: [String] = []
        if let cg = imgOpt {
            let req = VNRecognizeTextRequest()
            req.recognitionLevel = .accurate
            req.recognitionLanguages = ["zh-Hans", "en-US"]
            req.usesLanguageCorrection = true
            let handler = VNImageRequestHandler(cgImage: cg, options: [:])
            if (try? handler.perform([req])) != nil {
                let obs = (req.results ?? []).sorted {
                    let y0 = 1.0 - $0.boundingBox.maxY
                    let y1 = 1.0 - $1.boundingBox.maxY
                    if abs(y0 - y1) > 0.012 { return y0 < y1 }
                    return $0.boundingBox.minX < $1.boundingBox.minX
                }
                lines = obs.compactMap { $0.topCandidates(1).first?.string }
            }
        }
        resLock.lock()
        results[p] = GenericPage(pdfPage: p, text: lines.joined(separator: "\n"), lines: lines)
        done += 1
        if done % 20 == 0 || done == pages.count {
            fputs("[OCR] \(done)/\(pages.count)\n", stderr)
        }
        resLock.unlock()
    }
}
q.waitUntilAllOperationsAreFinished()
let enc = JSONEncoder()
let out = pages.compactMap { p -> String? in
    guard let r = results[p], let d = try? enc.encode(r) else { return nil }
    return String(data: d, encoding: .utf8)
}.joined(separator: "\n") + "\n"
try out.write(toFile: outPath, atomically: true, encoding: .utf8)
