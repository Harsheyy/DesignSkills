// macOS Vision OCR. Usage: ocr_lines <image>  -> "y_top_px<TAB>height_px<TAB>text" per recognised line (top-left origin).
// Tall full-page screenshots are read in overlapping 1600px bands, since Vision downsamples very tall images.
import Vision
import AppKit
let path = CommandLine.arguments[1]
guard let img = NSImage(contentsOfFile: path), let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { exit(1) }
let W = cg.width, H = cg.height
var y0 = 0
while y0 < H {
  let h = min(1600, H - y0)
  if let tile = cg.cropping(to: CGRect(x: 0, y: y0, width: W, height: h)) {
    let req = VNRecognizeTextRequest(); req.recognitionLevel = .accurate
    try? VNImageRequestHandler(cgImage: tile).perform([req])
    for o in req.results ?? [] {
      guard let s = o.topCandidates(1).first?.string else { continue }
      let b = o.boundingBox
      print("\(y0 + Int((1 - b.origin.y - b.height) * CGFloat(h)))\t\(Int(b.height * CGFloat(h)))\t\(s.replacingOccurrences(of: "\t", with: " "))")
    }
  }
  if y0 + h >= H { break }
  y0 += 1500
}
