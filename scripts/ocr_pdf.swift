import Foundation
import PDFKit
import Vision
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

struct OcrLine: Codable {
    let text: String
    let x: Double
    let y: Double
    let w: Double
    let h: Double
}

struct BadgeInfo: Codable {
    let x: Double
    let y: Double
    let w: Double
    let h: Double
    let col: Int
    let freq: Int
}

struct IconInfo: Codable {
    let x: Double
    let y: Double
    let col: Int
}

struct TipBoxInfo: Codable {
    let yTop: Double
    let yBottom: Double
    let col: Int
}

struct MindmapInfo: Codable {
    let yTop: Double
    let yBottom: Double
    let bannerY: Double
    let image: String
}

struct PageResult: Codable {
    let pdfPage: Int
    let bookPage: Int
    let gutterX: Double
    let lines: [OcrLine]
    let badges: [BadgeInfo]
    let exIcons: [IconInfo]
    let extIcons: [IconInfo]
    let tipBoxes: [TipBoxInfo]
    let mindmaps: [MindmapInfo]
    let error: String?
}

struct Blob {
    var minX: Int
    var maxX: Int
    var minY: Int
    var maxY: Int
    var count: Int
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

func findComponents(mask: [UInt8], width: Int, height: Int, minPixels: Int, mergeGapX: Int = 2, mergeGapY: Int = 2) -> [Blob] {
    var visited = [UInt8](repeating: 0, count: width * height)
    var blobs: [Blob] = []
    var stack: [Int] = []
    stack.reserveCapacity(512)

    for y in 0..<height {
        let rowOffset = y * width
        for x in 0..<width {
            let idx = rowOffset + x
            if mask[idx] == 0 || visited[idx] != 0 { continue }

            visited[idx] = 1
            stack.removeAll(keepingCapacity: true)
            stack.append(idx)
            var blob = Blob(minX: x, maxX: x, minY: y, maxY: y, count: 0)

            var head = 0
            while head < stack.count {
                let cur = stack[head]
                head += 1
                let cx = cur % width
                let cy = cur / width
                blob.count += 1
                if cx < blob.minX { blob.minX = cx }
                if cx > blob.maxX { blob.maxX = cx }
                if cy < blob.minY { blob.minY = cy }
                if cy > blob.maxY { blob.maxY = cy }

                let x0 = max(0, cx - mergeGapX)
                let x1 = min(width - 1, cx + mergeGapX)
                let y0 = max(0, cy - mergeGapY)
                let y1 = min(height - 1, cy + mergeGapY)
                for ny in y0...y1 {
                    let nRow = ny * width
                    for nx in x0...x1 {
                        let nIdx = nRow + nx
                        if mask[nIdx] != 0 && visited[nIdx] == 0 {
                            visited[nIdx] = 1
                            stack.append(nIdx)
                        }
                    }
                }
            }
            if blob.count >= minPixels {
                blobs.append(blob)
            }
        }
    }
    return blobs
}

func saveCroppedPNG(cgImage: CGImage, xNorm: Double, yTopNorm: Double, wNorm: Double, hNorm: Double, outURL: URL) -> Bool {
    let W = Double(cgImage.width)
    let H = Double(cgImage.height)
    let rect = CGRect(
        x: max(0, xNorm * W),
        y: max(0, yTopNorm * H),
        width: min(W, wNorm * W),
        height: min(H, hNorm * H)
    ).integral
    guard rect.width > 20, rect.height > 20, let cropped = cgImage.cropping(to: rect) else {
        return false
    }
    guard let dest = CGImageDestinationCreateWithURL(outURL as CFURL, UTType.png.identifier as CFString, 1, nil) else {
        return false
    }
    CGImageDestinationAddImage(dest, cropped, nil)
    return CGImageDestinationFinalize(dest)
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

func analyzeAndOcrPage(cgImage: CGImage, pdfPage: Int, mindmapsDir: URL) -> PageResult {
    let bookPage = pdfPage - 8
    let isEvenBook = (bookPage % 2 == 0)
    let gutterX = isEvenBook ? 0.515 : 0.490
    // Wide bounds so CamScanner shifted pages never clip left-column badges or icons
    let scanMinX = 0.035
    let scanMaxX = 0.965

    let width = cgImage.width
    let height = cgImage.height

    // 1. Run Vision OCR first so we can use both OCR lines & color features
    var ocrLines: [OcrLine] = []
    var ocrErr: String? = nil
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = .accurate
    req.recognitionLanguages = ["zh-Hans", "en-US"]
    req.usesLanguageCorrection = true

    let handler = VNImageRequestHandler(cgImage: cgImage, options: [:])
    do {
        try handler.perform([req])
        for obs in req.results ?? [] {
            guard let top = obs.topCandidates(1).first else { continue }
            let box = obs.boundingBox
            let x = Double(box.minX)
            let yTop = 1.0 - Double(box.maxY)
            let w = Double(box.width)
            let h = Double(box.height)
            // Filter out running header & bottom quote/page number
            if yTop < 0.042 || (yTop + h) > 0.948 { continue }
            // Filter vertical side tab ("Unit X Lesson Y")
            let isVerticalTab = (x < 0.088 || (x + w) > 0.912) && (h > 0.032 || top.string.contains("Unit") || top.string.contains("Lesson"))
            if isVerticalTab && w < 0.055 { continue }
            ocrLines.append(OcrLine(text: top.string, x: x, y: yTop, w: w, h: h))
        }
    } catch {
        ocrErr = error.localizedDescription
    }

    let isPart1 = (pdfPage >= 10 && pdfPage <= 292)

    var badges: [BadgeInfo] = []
    var exIcons: [IconInfo] = []
    var extIcons: [IconInfo] = []
    var tipBoxes: [TipBoxInfo] = []
    var mindmaps: [MindmapInfo] = []

    if isPart1 {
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

        let total = width * height
        var redMask = [UInt8](repeating: 0, count: total)
        var blueMask = [UInt8](repeating: 0, count: total)
        var purpleMask = [UInt8](repeating: 0, count: total)

        let yStart = Int(0.042 * Double(height))
        let yEnd = Int(0.945 * Double(height))
        let xStart = Int(scanMinX * Double(width))
        let xEnd = Int(scanMaxX * Double(width))

        for y in yStart..<yEnd {
            let row = y * width
            for x in xStart..<xEnd {
                let p = (row + x) * 4
                let r = Int(rgba[p])
                let g = Int(rgba[p + 1])
                let b = Int(rgba[p + 2])

                // Red filmstrip badge, cluster banner, or 扩 icon
                if r > 148 && (r - g) > 50 && (r - b) > 50 && g < 125 && b < 125 {
                    redMask[row + x] = 1
                }
                // Blue 例 icon
                if b > 120 && (b - r) > 35 && g < 165 && r < 130 {
                    blueMask[row + x] = 1
                }
                // Purple mindmap cloud
                if b > 105 && r > 50 && r < 165 && (b - g) > 30 && g < 105 {
                    purpleMask[row + x] = 1
                }
            }
        }

        let redBlobs = findComponents(mask: redMask, width: width, height: height, minPixels: 45, mergeGapX: 3, mergeGapY: 2)
        let blueBlobs = findComponents(mask: blueMask, width: width, height: height, minPixels: 45, mergeGapX: 2, mergeGapY: 2)
        let purpleBlobs = findComponents(mask: purpleMask, width: width, height: height, minPixels: 300, mergeGapX: 4, mergeGapY: 4)

        var clusterBannerYs: [Double] = []
        var rawBadges: [Blob] = []

        for b in redBlobs {
            let bw = b.maxX - b.minX + 1
            let bh = b.maxY - b.minY + 1
            let wN = Double(bw) / Double(width)
            let hN = Double(bh) / Double(height)
            let xN = Double(b.minX) / Double(width)
            let yN = Double(b.minY) / Double(height)
            let density = Double(b.count) / Double(max(1, bw * bh))

            // Ignore vertical side tab ("Unit X Lesson Y")
            if hN > 0.045 { continue }

            // Cluster banner ("词以群记 N") — solid wide red bar near left
            if wN > 0.085 && wN < 0.24 && hN > 0.016 && hN < 0.045 && xN < 0.35 && density > 0.35 {
                clusterBannerYs.append(yN)
            }
            // Filled word filmstrip badge (e.g. "01", "49")
            else if wN >= 0.025 && wN <= 0.070 && hN >= 0.011 && hN <= 0.028 && (wN / hN) >= 1.35 && density > 0.38 {
                let nearCol0 = (xN >= 0.045 && xN <= 0.175)
                let nearCol1 = (xN >= gutterX - 0.015 && xN <= gutterX + 0.090)
                if nearCol0 || nearCol1 {
                    rawBadges.append(b)
                }
            }
            // Red circular 扩 icon
            else if wN >= 0.007 && wN <= 0.024 && hN >= 0.007 && hN <= 0.024 && density > 0.30 {
                let nearCol0 = (xN >= 0.045 && xN <= 0.165)
                let nearCol1 = (xN >= gutterX - 0.020 && xN <= gutterX + 0.075)
                if nearCol0 || nearCol1 {
                    let col = (xN + wN * 0.5) < gutterX ? 0 : 1
                    extIcons.append(IconInfo(x: xN, y: yN, col: col))
                }
            }
        }

        // Also grab cluster banners from OCR ("词以群记") in case banner color was faded
        for line in ocrLines {
            if (line.text.contains("词以群记") || line.text.contains("以群记")) && line.x < 0.35 {
                if !clusterBannerYs.contains(where: { abs($0 - line.y) < 0.04 }) {
                    clusterBannerYs.append(line.y)
                }
            }
        }
        clusterBannerYs.sort()
        // Deduplicate close bannerYs
        var dedupBanners: [Double] = []
        for by in clusterBannerYs {
            if let last = dedupBanners.last, abs(by - last) < 0.05 { continue }
            dedupBanners.append(by)
        }

        // Blue 例 icons
        for b in blueBlobs {
            let bw = b.maxX - b.minX + 1
            let bh = b.maxY - b.minY + 1
            let wN = Double(bw) / Double(width)
            let hN = Double(bh) / Double(height)
            let xN = Double(b.minX) / Double(width)
            let yN = Double(b.minY) / Double(height)
            let density = Double(b.count) / Double(max(1, bw * bh))
            if wN >= 0.007 && wN <= 0.024 && hN >= 0.007 && hN <= 0.024 && density > 0.25 {
                let nearCol0 = (xN >= 0.045 && xN <= 0.165)
                let nearCol1 = (xN >= gutterX - 0.020 && xN <= gutterX + 0.075)
                if nearCol0 || nearCol1 {
                    let col = (xN + wN * 0.5) < gutterX ? 0 : 1
                    exIcons.append(IconInfo(x: xN, y: yN, col: col))
                }
            }
        }

        // Convert rawBadges + count flames on the right of each column
        for b in rawBadges {
            let xN = Double(b.minX) / Double(width)
            let yN = Double(b.minY) / Double(height)
            let wN = Double(b.maxX - b.minX + 1) / Double(width)
            let hN = Double(b.maxY - b.minY + 1) / Double(height)
            let col = (xN + wN * 0.5) < gutterX ? 0 : 1

            let flameX0 = Int((col == 0 ? (gutterX - 0.120) : (isEvenBook ? 0.835 : 0.790)) * Double(width))
            let flameX1 = Int((col == 0 ? (gutterX - 0.005) : (isEvenBook ? 0.965 : 0.915)) * Double(width))
            let flameY0 = max(0, b.minY - 5)
            let flameY1 = min(height - 1, b.maxY + 5)

            var colActive = [Bool](repeating: false, count: max(1, flameX1 - flameX0))
            for fy in flameY0...flameY1 {
                let row = fy * width
                for fx in flameX0..<flameX1 {
                    let p = (row + fx) * 4
                    let r = Int(rgba[p])
                    let bl = Int(rgba[p + 2])
                    let g = Int(rgba[p + 1])
                    if r > 155 && (r - bl) > 50 && g < 165 {
                        colActive[fx - flameX0] = true
                    }
                }
            }
            var flameCount = 0
            var inSeg = false
            var segLen = 0
            for active in colActive {
                if active {
                    if !inSeg { inSeg = true; segLen = 1 } else { segLen += 1 }
                } else if inSeg {
                    if segLen >= 6 { flameCount += 1 }
                    inSeg = false
                    segLen = 0
                }
            }
            if inSeg && segLen >= 6 { flameCount += 1 }
            let clampedFreq = max(1, min(3, flameCount > 0 ? flameCount : 1))

            badges.append(BadgeInfo(x: xN, y: yN, w: wN, h: hN, col: col, freq: clampedFreq))
        }
        badges.sort { ($0.y, $0.x) < ($1.y, $1.x) }

        // Detect Tip Boxes via horizontal brown/orange border lines inside each column
        for col in 0...1 {
            let bx0 = Int((col == 0 ? 0.09 : (gutterX + 0.015)) * Double(width))
            let bx1 = Int((col == 0 ? (gutterX - 0.025) : 0.90) * Double(width))
            let spanW = max(1, bx1 - bx0)
            var horizBorderRows: [Int] = []
            for y in yStart..<yEnd {
                var hits = 0
                let row = y * width
                for x in bx0..<bx1 {
                    let p = (row + x) * 4
                    let r = Int(rgba[p])
                    let g = Int(rgba[p + 1])
                    let bl = Int(rgba[p + 2])
                    if r > 110 && (r - bl) > 35 && g < 140 && r < 235 {
                        hits += 1
                    }
                }
                if Double(hits) / Double(spanW) > 0.56 {
                    horizBorderRows.append(y)
                }
            }
            var lineCenters: [Int] = []
            var curGroup: [Int] = []
            for r in horizBorderRows {
                if let last = curGroup.last, r - last <= 4 {
                    curGroup.append(r)
                } else {
                    if !curGroup.isEmpty { lineCenters.append(curGroup[curGroup.count / 2]) }
                    curGroup = [r]
                }
            }
            if !curGroup.isEmpty { lineCenters.append(curGroup[curGroup.count / 2]) }

            var i = 0
            while i + 1 < lineCenters.count {
                let yT = Double(lineCenters[i]) / Double(height)
                let yB = Double(lineCenters[i + 1]) / Double(height)
                let diff = yB - yT
                if diff >= 0.025 && diff <= 0.28 {
                    tipBoxes.append(TipBoxInfo(yTop: yT, yBottom: yB, col: col))
                    i += 2
                } else {
                    i += 1
                }
            }
        }

        // Mindmap regions from dedupBanners + purpleBlobs
        let sortedPurples = purpleBlobs.filter {
            let wN = Double($0.maxX - $0.minX + 1) / Double(width)
            return wN > 0.05 && wN < 0.25
        }.sorted { $0.minY < $1.minY }

        for (idx, by) in dedupBanners.enumerated() {
            let yTop = max(0.042, by - 0.008)
            let matchingPurple = sortedPurples.first {
                let py = Double($0.minY) / Double(height)
                return py >= by - 0.02 && py <= by + 0.22
            }
            let minBottom = matchingPurple != nil ? (Double(matchingPurple!.maxY) / Double(height) + 0.03) : (by + 0.14)
            let nextBadge = badges.first { $0.y > max(minBottom - 0.015, by + 0.07) }
            let nextBannerY = (idx + 1 < dedupBanners.count) ? dedupBanners[idx + 1] - 0.01 : 0.942
            let yBottom = min(nextBannerY, nextBadge != nil ? (nextBadge!.y - 0.008) : 0.942)
            if yBottom - yTop > 0.06 {
                let cropX = isEvenBook ? 0.088 : 0.045
                let cropMaxX = isEvenBook ? 0.960 : 0.915
                let imgName = String(format: "p%03d_c%d.png", pdfPage, idx + 1)
                let outURL = mindmapsDir.appendingPathComponent(imgName)
                _ = saveCroppedPNG(
                    cgImage: cgImage,
                    xNorm: cropX,
                    yTopNorm: yTop,
                    wNorm: cropMaxX - cropX,
                    hNorm: yBottom - yTop,
                    outURL: outURL
                )
                mindmaps.append(MindmapInfo(yTop: yTop, yBottom: yBottom, bannerY: by, image: imgName))
            }
        }
    }

    return PageResult(
        pdfPage: pdfPage,
        bookPage: bookPage,
        gutterX: gutterX,
        lines: ocrLines,
        badges: badges,
        exIcons: exIcons,
        extIcons: extIcons,
        tipBoxes: tipBoxes,
        mindmaps: mindmaps,
        error: ocrErr
    )
}

var pdfPath = ""
var pagesSpec = ""
var outPath = ""
var mindmapsPath = ""
var workers = 6

var i = 1
while i < CommandLine.arguments.count {
    let arg = CommandLine.arguments[i]
    if arg == "--pdf" && i + 1 < CommandLine.arguments.count { pdfPath = CommandLine.arguments[i + 1]; i += 2 }
    else if arg == "--pages" && i + 1 < CommandLine.arguments.count { pagesSpec = CommandLine.arguments[i + 1]; i += 2 }
    else if arg == "--out" && i + 1 < CommandLine.arguments.count { outPath = CommandLine.arguments[i + 1]; i += 2 }
    else if arg == "--mindmaps" && i + 1 < CommandLine.arguments.count { mindmapsPath = CommandLine.arguments[i + 1]; i += 2 }
    else if arg == "--workers" && i + 1 < CommandLine.arguments.count { workers = Int(CommandLine.arguments[i + 1]) ?? 6; i += 2 }
    else { i += 1 }
}

guard !pdfPath.isEmpty, !pagesSpec.isEmpty, !outPath.isEmpty, !mindmapsPath.isEmpty else {
    fputs("Usage: ocr_pdf --pdf <path> --pages <10-292,294-349> --out <jsonl> --mindmaps <dir> [--workers 6]\n", stderr)
    exit(1)
}

let pages = parsePageSpec(pagesSpec)
let pdfURL = URL(fileURLWithPath: pdfPath)
let mindmapsDir = URL(fileURLWithPath: mindmapsPath)
try FileManager.default.createDirectory(at: mindmapsDir, withIntermediateDirectories: true)

guard let masterDoc = PDFDocument(url: pdfURL) else {
    fputs("Failed to open PDF: \(pdfPath)\n", stderr)
    exit(1)
}
let totalPdfPages = masterDoc.pageCount
let validPages = pages.filter { $0 >= 1 && $0 <= totalPdfPages }

let renderLock = NSLock()
let writeLock = NSLock()
var results = [Int: PageResult]()
var completed = 0
let startTime = Date()

let queue = OperationQueue()
queue.maxConcurrentOperationCount = max(1, workers)

for p in validPages {
    queue.addOperation {
        var cgImgOpt: CGImage? = nil
        renderLock.lock()
        cgImgOpt = renderPage(pdfDoc: masterDoc, pageNumber1Based: p, scale: 2.35)
        renderLock.unlock()

        let res: PageResult
        if let cgImg = cgImgOpt {
            res = analyzeAndOcrPage(cgImage: cgImg, pdfPage: p, mindmapsDir: mindmapsDir)
        } else {
            res = PageResult(pdfPage: p, bookPage: p - 8, gutterX: 0.5, lines: [], badges: [], exIcons: [], extIcons: [], tipBoxes: [], mindmaps: [], error: "Render failed")
        }

        writeLock.lock()
        results[p] = res
        completed += 1
        if completed % 25 == 0 || completed == validPages.count {
            let dt = Date().timeIntervalSince(startTime)
            fputs(String(format: "[OCR] %d/%d pages done (%.1fs)\n", completed, validPages.count, dt), stderr)
        }
        writeLock.unlock()
    }
}

queue.waitUntilAllOperationsAreFinished()

let encoder = JSONEncoder()
var outLines: [String] = []
outLines.reserveCapacity(validPages.count)
for p in validPages {
    if let res = results[p], let data = try? encoder.encode(res), let str = String(data: data, encoding: .utf8) {
        outLines.append(str)
    }
}
try outLines.joined(separator: "\n").appending("\n").write(toFile: outPath, atomically: true, encoding: .utf8)
fputs("Saved \(outLines.count) pages to \(outPath)\n", stderr)
