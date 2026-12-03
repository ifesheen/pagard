import UIKit
import WebKit
import UniformTypeIdentifiers

/// Serves the bundled web app (the `app` folder) under pagard://app/..., so ES modules, fetch and fonts work
/// without a server and without file:// restrictions.
final class BundleSchemeHandler: NSObject, WKURLSchemeHandler {
    private let root = Bundle.main.resourceURL!.appendingPathComponent("app", isDirectory: true)

    private func mimeType(for url: URL) -> String {
        switch url.pathExtension.lowercased() {
        case "html": return "text/html"
        case "js", "mjs": return "text/javascript"
        case "css": return "text/css"
        case "json", "webmanifest": return "application/json"
        case "svg": return "image/svg+xml"
        case "woff2": return "font/woff2"
        case "woff": return "font/woff"
        case "jpg", "jpeg": return "image/jpeg"
        case "png": return "image/png"
        case "webp": return "image/webp"
        default: return UTType(filenameExtension: url.pathExtension)?.preferredMIMEType ?? "application/octet-stream"
        }
    }

    func webView(_ webView: WKWebView, start urlSchemeTask: WKURLSchemeTask) {
        guard let url = urlSchemeTask.request.url else { return }
        var path = url.path.removingPercentEncoding ?? url.path
        if path.isEmpty || path == "/" { path = "/index.html" }
        let file = root.appendingPathComponent(String(path.dropFirst()))
        guard file.standardizedFileURL.path.hasPrefix(root.standardizedFileURL.path),
              let data = try? Data(contentsOf: file) else {
            let r = HTTPURLResponse(url: url, statusCode: 404, httpVersion: "HTTP/1.1", headerFields: ["Content-Type": "text/plain"])!
            urlSchemeTask.didReceive(r); urlSchemeTask.didReceive(Data("not found".utf8)); urlSchemeTask.didFinish()
            return
        }
        let r = HTTPURLResponse(url: url, statusCode: 200, httpVersion: "HTTP/1.1",
                                headerFields: ["Content-Type": mimeType(for: file), "Content-Length": String(data.count), "Cache-Control": "no-cache"])!
        urlSchemeTask.didReceive(r); urlSchemeTask.didReceive(data); urlSchemeTask.didFinish()
    }

    func webView(_ webView: WKWebView, stop urlSchemeTask: WKURLSchemeTask) {}
}

/// Full-screen web view pinned to the view's edges (not the safe area): the page reads the real
/// Dynamic Island and home-indicator insets (62 and 34 pt on iPhone 17 Pro) through env(safe-area-inset-*).
final class WebViewController: UIViewController, WKNavigationDelegate, WKUIDelegate, WKScriptMessageHandler {
    private var web: WKWebView!
    /// The Swiss page colours of the web app (Day #FFFFFF, Night #0B0B0F), so launch, overscroll and splash meet without a seam.
    static let pageBg = UIColor { $0.userInterfaceStyle == .dark ? UIColor(red: 11/255, green: 11/255, blue: 15/255, alpha: 1) : .white }
    private let launchBg = WebViewController.pageBg
    private let selection = UISelectionFeedbackGenerator()
    private let impact = UIImpactFeedbackGenerator(style: .light)
    private let notify = UINotificationFeedbackGenerator()

    override func loadView() {
        let config = WKWebViewConfiguration()
        config.setURLSchemeHandler(BundleSchemeHandler(), forURLScheme: "pagard")
        config.allowsInlineMediaPlayback = true
        config.userContentController.addUserScript(WKUserScript(source: "window.PAGARD_NATIVE = true;", injectionTime: .atDocumentStart, forMainFrameOnly: true))
        // The page reports its Day/Night choice and asks for light haptics; see native() in app.js.
        config.userContentController.add(WeakHandler(self), name: "theme")
        config.userContentController.add(WeakHandler(self), name: "haptic")
        web = WKWebView(frame: .zero, configuration: config)
        web.navigationDelegate = self
        web.uiDelegate = self
        web.scrollView.contentInsetAdjustmentBehavior = .never
        web.allowsBackForwardNavigationGestures = true   // edge swipe goes back, like any iOS app (routes are history entries)
        web.allowsLinkPreview = false
        web.isOpaque = false
        web.backgroundColor = launchBg
        web.scrollView.backgroundColor = .clear
        #if DEBUG
        if #available(iOS 16.4, *) { web.isInspectable = true }
        #endif
        view = UIView()
        view.backgroundColor = launchBg
        web.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(web)
        NSLayoutConstraint.activate([
            web.topAnchor.constraint(equalTo: view.topAnchor), web.bottomAnchor.constraint(equalTo: view.bottomAnchor),
            web.leadingAnchor.constraint(equalTo: view.leadingAnchor), web.trailingAnchor.constraint(equalTo: view.trailingAnchor),
        ])
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        var url = URLComponents(string: "pagard://app/index.html")!
        if let now = ProcessInfo.processInfo.environment["PAGARD_NOW"] { url.queryItems = [URLQueryItem(name: "now", value: now)] }
        web.load(URLRequest(url: url.url!))
    }

    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = navigationAction.request.url else { decisionHandler(.cancel); return }
        if url.scheme == "pagard" || url.scheme == "about" { decisionHandler(.allow); return }
        UIApplication.shared.open(url)   // Instagram posts, source pages and maps open outside the app
        decisionHandler(.cancel)
    }

    /// Theme: "light", "dark" or "system" (follow the phone). The status bar and system colours follow the page.
    func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage) {
        switch message.name {
        case "theme":
            let mode = message.body as? String ?? "system"
            view.window?.overrideUserInterfaceStyle = mode == "dark" ? .dark : mode == "light" ? .light : .unspecified
            setNeedsStatusBarAppearanceUpdate()
        case "haptic":
            switch message.body as? String {
            case "select": selection.selectionChanged()
            case "success": notify.notificationOccurred(.success)
            default: impact.impactOccurred()
            }
        default: break
        }
    }

    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration, for navigationAction: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let url = navigationAction.request.url, url.scheme != "pagard" { UIApplication.shared.open(url) }
        return nil
    }
}

/// WKUserContentController keeps its handlers strongly; this breaks the cycle with the view controller.
final class WeakHandler: NSObject, WKScriptMessageHandler {
    weak var target: WKScriptMessageHandler?
    init(_ target: WKScriptMessageHandler) { self.target = target }
    func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage) { target?.userContentController(c, didReceive: m) }
}
