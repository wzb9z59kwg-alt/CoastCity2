import SwiftUI
import WebKit
@main struct CaventraCityApp: App {
 var body: some Scene { WindowGroup { GameView().ignoresSafeArea() } }
}
struct GameView: UIViewRepresentable {
 func makeUIView(context: Context) -> WKWebView {
  let config = WKWebViewConfiguration()
  config.websiteDataStore = .default()
  let web = WKWebView(frame: .zero, configuration: config)
  web.load(URLRequest(url: URL(string: "https://caventra-coast-iv.onrender.com/?app=1")!))
  return web
 }
 func updateUIView(_ uiView: WKWebView, context: Context) {}
}