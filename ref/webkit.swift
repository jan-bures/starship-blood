// A window nobody sees gets no frames, so a timer drives the page here.
// Opens the page in WebKit, the engine of Safari, measures frames and saves a picture: swift ref/webkit.swift page.html out.png width height
import AppKit
import WebKit
let a = CommandLine.arguments, page = URL(fileURLWithPath: a[1]), out = a[2], w = Double(a[3])!, h = Double(a[4])!
let app = NSApplication.shared; app.setActivationPolicy(.accessory)
let conf = WKWebViewConfiguration(), log = WKUserScript(source: "window.requestAnimationFrame=f=>setTimeout(()=>f(performance.now()),16);window.LOG=[];for(const k of ['error','warn'])console[k]=(...x)=>LOG.push(k+': '+x.join(' '));addEventListener('error',e=>LOG.push('error: '+e.message));", injectionTime: .atDocumentStart, forMainFrameOnly: true)
conf.userContentController.addUserScript(log)
let win = NSWindow(contentRect: NSRect(x: 40, y: 40, width: w, height: h), styleMask: [.borderless], backing: .buffered, defer: false), view = WKWebView(frame: NSRect(x: 0, y: 0, width: w, height: h), configuration: conf)
win.contentView = view; win.orderFrontRegardless(); let t0 = Date()
view.loadFileURL(page, allowingReadAccessTo: page.deletingLastPathComponent())
let test = """
const g = VIEW.gl, px = new Uint8Array(4), out = [navigator.userAgent, 'multi draw ' + !!g.getExtension('WEBGL_multi_draw') + ', canvas ' + g.drawingBufferWidth + 'x' + g.drawingBufferHeight + ', coarse ' + matchMedia('(pointer: coarse)').matches]; document.head.insertAdjacentHTML('beforeend', '<style>*{transition:none!important}</style>'); let t = performance.now() + 5000;
const V = { overview: [0, 0, 70, 266, 1, 24], hull: [0, 0, 60, 30, 1, 62], pad: [0, 0, 12, 60, 1, 20], tiles: [0, 0, 97, 14, 1, 98] };
for (const [n, [x, y, z, r, k, e]] of Object.entries(V)) { const v = []; for (let i = 0; i < 40; i++) { const b = -.9 + i * .02; VIEW.X.app_look(VIEW.st, 1, x + r * Math.cos(b), y + r * Math.sin(b), e, x, y, z); const s = performance.now(); VIEW.frame(t += 16.7); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px); v.push(performance.now() - s); } v.sort((p, q) => p - q); out.push(n + ' ' + v[20].toFixed(1) + ' ms'); }
VIEW.X.app_ui(VIEW.st, 1, 20, 1); VIEW.run(); out.push('page ' + document.documentElement.className + document.body.className); out.push('log: ' + (LOG.join(' | ') || 'empty')); return out.join('\\n');
"""
func poll(_ n: Int) {
  view.evaluateJavaScript("(window.VIEW ? VIEW.stat().join() : 'none') + ' ' + document.querySelector('#status').textContent + ' ' + (window.LOG||[]).join('|')") { r, e in
    let s = (r as? String) ?? "\(String(describing: e))"
    if s.split(separator: " ").first?.split(separator: ",").last == "1" { print("ready after", Int(Date().timeIntervalSince(t0) * 1000), "ms"); view.callAsyncJavaScript(test, arguments: [:], in: nil, in: .page) { r in
      switch r { case .success(let v): print(v); case .failure(let e): print(e) }
      DispatchQueue.main.asyncAfter(deadline: .now() + 8) { view.takeSnapshot(with: nil) { i, e in if let i, let t = i.tiffRepresentation, let b = NSBitmapImageRep(data: t), let p = b.representation(using: .png, properties: [:]) { try? p.write(to: URL(fileURLWithPath: out)); print("picture", b.pixelsWide, b.pixelsHigh) } else { print("no picture", e as Any) }; exit(0) } } } }
    else if n > 120 { print("gave up:", s); exit(1) } else { DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) { poll(n + 1) } } } }
poll(0); app.run()
