import Foundation
import PDFKit
import Vision
import CoreGraphics

struct OcrItem: Codable {
    let text: String
    let x: Double
    let y: Double
    let w: Double
    let h: Double
}

struct EbbPageResult: Codable {
    let pdfPage: Int
    let bookPage: Int
    let colBounds: [Double]
    let rowLines: [Double]
    let lines: [OcrItem]
    let error: String?
}

func parsePageSpec(_ spec: String) -> [Int] {
    var pages: [Int] = []
    for part in spec.split(separator: ",") {
        let trimmed = part.trimmingCharacters(in: .whitespaces)
        if trimmed.contains("-") {
            let bounds = trimmed.split(separator: "-").compactMap { Int($0) }
            if bounds.count == 2 && bounds[0] <= bounds[1] {
                pages.append(contentsOf: bounds[0]...bounds[1])
            }
        } else if let single = Int(trimmed) {
            pages.append(single)
        }
    }
    return Array(Set(pages)).sorted()
}

func groupClusters(_ coords: [Int], maxGap: Int) -> [Int] {
    var centers: [Int] = []
    var cur: [Int] = []
    for c in coords {
        if let last = cur.last, c - last <= maxGap {
            cur.append(c)
        } else {
            if !cur.isEmpty { centers.append(cur[cur.count / 2]) }
            cur = [c]
        }
    }
    if !cur.isEmpty { centers.append(cur[cur.count / 2]) }
    return centers
}

func renderPage(pdfDoc: PDFDocument, pageNumber1Based: Int, scale: CGFloat) -> CGImage? {
    guard let page = pdfDoc.page(at: pageNumber1Based - 1) else { return nil }
    let mediaBox = page.bounds(for: .mediaBox)
    let width = Int(mediaBox.width * scale)
    let height = Int(mediaBox.height * scale)
    let colorSpace = CGColorSpaceCreateDeviceRGB()
    let bitmapInfo = CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue

    guard let ctx = CGContext(
        data: nil,
        width: width,
        height: height,
        bitsPerComponent: 8,
        bytesPerRow: width * 4,
        space: colorSpace,
        bitmapInfo: bitmapInfo
    ) else { return nil }

    ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1))
    ctx.fill(CGRect(x: 0, y: 0, width: width, height: height))
    ctx.saveGState()
    ctx.scaleBy(x: scale, y: scale)
    ctx.translateBy(x: -mediaBox.origin.x, y: -mediaBox.origin.y)
    page.draw(with: .mediaBox, to: ctx)
    ctx.restoreGState()
    return ctx.makeImage()
}

func analyzeEbbPage(cgImage: CGImage, pdfPage: Int) -> EbbPageResult {
    let bookPage = pdfPage - 7
    let width = cgImage.width
    let height = cgImage.height

    let colorSpace = CGColorSpaceCreateDeviceRGB()
    let bitmapInfo = CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue
    var rgba = [UInt8](repeating: 0, count: width * height * 4)
    rgba.withUnsafeMutableBytes { ptr in
        if let ctx = CGContext(
            data: ptr.baseAddress,
            width: width,
            height: height,
            bitsPerComponent: 8,
            bytesPerRow: width * 4,
            space: colorSpace,
            bitmapInfo: bitmapInfo
        ) {
            ctx.draw(cgImage, in: CGRect(x: 0, y: 0, width: width, height: height))
        }
    }

    // 1. Detect full-width horizontal table borders (check cols 0-1 + col 3 so sub-row dividers in cols 2-3 don't split dual-pronunciation words like "16 excess")
    let hx0 = Int(0.085 * Double(width))
    let hx1 = Int(0.205 * Double(width))
    let hSpan = max(1, hx1 - hx0)
    let yMin = Int(0.07 * Double(height))
    let yMax = Int(0.96 * Double(height))

    var horizRows: [Int] = []
    for y in yMin..<yMax {
        var darkHits = 0
        let row = y * width
        for x in hx0..<hx1 {
            let p = (row + x) * 4
            let r = Int(rgba[p])
            let g = Int(rgba[p + 1])
            let b = Int(rgba[p + 2])
            if g < 175 && b < 175 && (r + g + b) < 540 {
                darkHits += 1
            }
        }
        if Double(darkHits) / Double(hSpan) > 0.65 {
            horizRows.append(y)
        }
    }
    let rowCentersPx = groupClusters(horizRows, maxGap: 5)
    let rowLines = rowCentersPx.map { Double($0) / Double(height) }

    // 2. Detect vertical column dividers within the detected table vertical range
    let tblTop = rowCentersPx.first ?? Int(0.12 * Double(height))
    let tblBot = rowCentersPx.last ?? Int(0.92 * Double(height))
    let vSpan = max(1, tblBot - tblTop)
    let vx0 = Int(0.04 * Double(width))
    let vx1 = Int(0.67 * Double(width))

    var vertCols: [Int] = []
    if vSpan > Int(0.08 * Double(height)) {
        for x in vx0..<vx1 {
            var hits = 0
            for y in stride(from: tblTop, to: tblBot, by: 2) {
                let p = (y * width + x) * 4
                let r = Int(rgba[p])
                let g = Int(rgba[p + 1])
                let b = Int(rgba[p + 2])
                if g < 175 && b < 175 && (r + g + b) < 540 {
                    hits += 1
                }
            }
            if Double(hits * 2) / Double(vSpan) > 0.72 {
                vertCols.append(x)
            }
        }
    }
    var colBounds = groupClusters(vertCols, maxGap: 6).map { Double($0) / Double(width) }
    // Keep up to the 5 expected borders: [left, afterNum, afterWord, afterIpa, afterMeaning]
    if colBounds.count > 5 {
        colBounds = Array(colBounds.prefix(5))
    }

    // 3. Crop to fixed safe text-column bounds [0.035..0.655] so missed grid lines never clip col 0 or col 1
    let cropX0Norm = 0.035
    let cropX1Norm = 0.655
    let cropY0Norm = 0.055
    let cropY1Norm = 0.965

    let cropRect = CGRect(
        x: cropX0Norm * Double(width),
        y: cropY0Norm * Double(height),
        width: max(40, (cropX1Norm - cropX0Norm) * Double(width)),
        height: max(40, (cropY1Norm - cropY0Norm) * Double(height))
    ).integral

    var ocrItems: [OcrItem] = []
    var ocrErr: String? = nil

    if let cropped = cgImage.cropping(to: cropRect) {
        let req = VNRecognizeTextRequest()
        req.recognitionLevel = .accurate
        req.recognitionLanguages = ["zh-Hans", "en-US"]
        req.usesLanguageCorrection = true
        let handler = VNImageRequestHandler(cgImage: cropped, options: [:])
        do {
            try handler.perform([req])
            let cw = Double(cropped.width)
            let ch = Double(cropped.height)
            let fullW = Double(width)
            let fullH = Double(height)
            for obs in req.results ?? [] {
                guard let top = obs.topCandidates(1).first else { continue }
                let box = obs.boundingBox
                let gx = (cropRect.origin.x + Double(box.minX) * cw) / fullW
                let gy = (cropRect.origin.y + (1.0 - Double(box.maxY)) * ch) / fullH
                let gw = (Double(box.width) * cw) / fullW
                let gh = (Double(box.height) * ch) / fullH
                ocrItems.append(OcrItem(text: top.string, x: gx, y: gy, w: gw, h: gh))
            }
        } catch {
            ocrErr = error.localizedDescription
        }
    } else {
        ocrErr = "Crop failed"
    }

    return EbbPageResult(
        pdfPage: pdfPage,
        bookPage: bookPage,
        colBounds: colBounds,
        rowLines: rowLines,
        lines: ocrItems,
        error: ocrErr
    )
}

var pdfPath = ""
var pagesSpec = ""
var outPath = ""
var workers = 6

var i = 1
while i < CommandLine.arguments.count {
    let arg = CommandLine.arguments[i]
    if arg == "--pdf" && i + 1 < CommandLine.arguments.count { pdfPath = CommandLine.arguments[i + 1]; i += 2 }
    else if arg == "--pages" && i + 1 < CommandLine.arguments.count { pagesSpec = CommandLine.arguments[i + 1]; i += 2 }
    else if arg == "--out" && i + 1 < CommandLine.arguments.count { outPath = CommandLine.arguments[i + 1]; i += 2 }
    else if arg == "--workers" && i + 1 < CommandLine.arguments.count { workers = Int(CommandLine.arguments[i + 1]) ?? 6; i += 2 }
    else { i += 1 }
}

guard !pdfPath.isEmpty, !pagesSpec.isEmpty, !outPath.isEmpty else {
    fputs("Usage: ocr_ebbinghaus --pdf <path> --pages <8-169> --out <jsonl> [--workers 6]\n", stderr)
    exit(1)
}

let pages = parsePageSpec(pagesSpec)
guard let masterDoc = PDFDocument(url: URL(fileURLWithPath: pdfPath)) else {
    fputs("Failed to open PDF: \(pdfPath)\n", stderr)
    exit(1)
}

let validPages = pages.filter { $0 >= 1 && $0 <= masterDoc.pageCount }
let renderLock = NSLock()
let writeLock = NSLock()
var results = [Int: EbbPageResult]()
var completed = 0
let startTime = Date()

let queue = OperationQueue()
queue.maxConcurrentOperationCount = max(1, workers)

for p in validPages {
    queue.addOperation {
        var cgImgOpt: CGImage? = nil
        renderLock.lock()
        cgImgOpt = renderPage(pdfDoc: masterDoc, pageNumber1Based: p, scale: 2.3)
        renderLock.unlock()

        let res: EbbPageResult
        if let cgImg = cgImgOpt {
            res = analyzeEbbPage(cgImage: cgImg, pdfPage: p)
        } else {
            res = EbbPageResult(pdfPage: p, bookPage: p - 7, colBounds: [], rowLines: [], lines: [], error: "Render failed")
        }

        writeLock.lock()
        results[p] = res
        completed += 1
        if completed % 25 == 0 || completed == validPages.count {
            let dt = Date().timeIntervalSince(startTime)
            fputs(String(format: "[EBB OCR] %d/%d pages done (%.1fs)\n", completed, validPages.count, dt), stderr)
        }
        writeLock.unlock()
    }
}

queue.waitUntilAllOperationsAreFinished()

let encoder = JSONEncoder()
var outLines: [String] = []
for p in validPages {
    if let res = results[p], let data = try? encoder.encode(res), let str = String(data: data, encoding: .utf8) {
        outLines.append(str)
    }
}
try outLines.joined(separator: "\n").appending("\n").write(toFile: outPath, atomically: true, encoding: .utf8)
fputs("Saved \(outLines.count) pages to \(outPath)\n", stderr)
