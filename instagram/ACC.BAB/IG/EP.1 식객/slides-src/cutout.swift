// 누끼(배경 제거) — macOS Vision 피사체 분리 (기기 안에서만 처리, 업로드 없음)
// 사용: swift cutout.swift <입력.jpg> <출력폴더> <이름>
//   → 피사체마다 <이름>-<번호>.png (투명 배경)와 전체 피사체 <이름>-all.png 저장
import Foundation
import Vision
import CoreImage
import AppKit

let args = CommandLine.arguments
guard args.count == 4 else { print("usage: swift cutout.swift in.jpg outdir name"); exit(1) }
let inURL = URL(fileURLWithPath: args[1]); let outDir = URL(fileURLWithPath: args[2]); let name = args[3]
guard let ci = CIImage(contentsOf: inURL, options: [.applyOrientationProperty: true]) else { print("cannot read"); exit(1) }
let handler = VNImageRequestHandler(ciImage: ci)
let req = VNGenerateForegroundInstanceMaskRequest()
try handler.perform([req])
guard let obs = req.results?.first else { print("no subject"); exit(2) }
let ctx = CIContext()
func save(_ set: IndexSet, _ suffix: String) throws {
    let buf = try obs.generateMaskedImage(ofInstances: set, from: handler, croppedToInstancesExtent: true)
    let img = CIImage(cvPixelBuffer: buf)
    let url = outDir.appendingPathComponent("\(name)-\(suffix).png")
    try ctx.writePNGRepresentation(of: img, to: url, format: .RGBA8, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!)
    print(url.lastPathComponent, Int(img.extent.width), Int(img.extent.height))
}
for i in obs.allInstances { try save(IndexSet(integer: i), "\(i)") }
try save(obs.allInstances, "all")
