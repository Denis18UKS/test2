import SwiftUI
import UniformTypeIdentifiers
import CryptoKit

@main struct APKBridgeApp: App {
    var body: some Scene { WindowGroup { BridgeView() } }
}
struct Package: Identifiable, Codable {
    var id: UUID
    var name: String
    var bytes: Int64
    var hash: String
    var date: Date
}
@MainActor final class Library: ObservableObject {
    @Published var items: [Package] = []
    @Published var status = ""
    @Published var busy = false
    let root = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0].appendingPathComponent("Packages", isDirectory: true)
    init() {
        try? FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        if let data = try? Data(contentsOf: root.appendingPathComponent("index.json")), let saved = try? JSONDecoder().decode([Package].self, from: data) { items = saved.filter { FileManager.default.fileExists(atPath: file($0).path) } }
    }
    func file(_ item: Package) -> URL { root.appendingPathComponent(item.id.uuidString, isDirectory: true).appendingPathComponent(item.name) }
    func save() throws { try JSONEncoder().encode(items).write(to: root.appendingPathComponent("index.json"), options: .atomic) }
    func add(_ source: URL, name: String) throws {
        let safe = URL(fileURLWithPath: name).lastPathComponent
        guard ["apk","xapk","apkm","apks"].contains(URL(fileURLWithPath: safe).pathExtension.lowercased()) else { throw BridgeError.format }
        let handle = try FileHandle(forReadingFrom: source); defer { try? handle.close() }
        guard let header = try handle.read(upToCount: 4), header == Data([0x50,0x4b,0x03,0x04]) else { throw BridgeError.format }
        try handle.seek(toOffset: 0)
        var hash = SHA256(); var size: Int64 = 0
        while let chunk = try handle.read(upToCount: 1024*1024), !chunk.isEmpty { hash.update(data: chunk); size += Int64(chunk.count) }
        let digest = hash.finalize().map { String(format: "%02x", $0) }.joined()
        guard !items.contains(where: { $0.hash == digest }) else { status = "Файл уже в библиотеке"; return }
        let item = Package(id: UUID(), name: safe, bytes: size, hash: digest, date: Date())
        let dest = file(item); try FileManager.default.createDirectory(at: dest.deletingLastPathComponent(), withIntermediateDirectories: true)
        do { try FileManager.default.copyItem(at: source, to: dest); items.insert(item, at: 0); try save() } catch { items.removeAll { $0.id == item.id }; try? FileManager.default.removeItem(at: dest.deletingLastPathComponent()); throw error }
        status = "Добавлено: " + safe
    }
    func remove(_ item: Package) {
        do { try FileManager.default.removeItem(at: file(item).deletingLastPathComponent()); items.removeAll { $0.id == item.id }; try save() } catch { status = error.localizedDescription }
    }
    func download(_ text: String) async {
        guard !busy else { return }
        guard let url = URL(string: text.trimmingCharacters(in: .whitespacesAndNewlines)), url.scheme?.lowercased() == "https", url.host != nil else { status = "Нужна прямая HTTPS-ссылка"; return }
        busy = true; status = "Скачивание…"; defer { busy = false }
        do {
            let (temp, response) = try await URLSession.shared.download(from: url)
            defer { try? FileManager.default.removeItem(at: temp) }
            guard let http = response as? HTTPURLResponse, (200...299).contains(http.statusCode), http.url?.scheme == "https" else { throw BridgeError.network }
            try add(temp, name: response.suggestedFilename ?? url.lastPathComponent)
        } catch { status = error.localizedDescription }
    }
}
enum BridgeError: LocalizedError {
    case format, network
    var errorDescription: String? { self == .format ? "Ожидается ZIP-пакет APK/XAPK/APKM/APKS. Проверка не гарантирует безопасность или совместимость." : "Ошибка HTTPS-загрузки" }
}
struct BridgeView: View {
    @StateObject private var library = Library()
    @State private var address = ""
    @State private var importing = false
    @State private var search = ""
    var body: some View {
        NavigationStack {
            List {
                Section {
                    VStack(alignment: .leading, spacing: 10) {
                        Image(systemName: "square.stack.3d.up.fill").font(.system(size: 36)).foregroundStyle(.cyan)
                        Text("Android на iPhone").font(.title2.bold())
                        Text("Скачивайте пакеты и передавайте их в Husk для запуска.").foregroundStyle(.secondary)
                        Link("Установить движок Husk ↗", destination: URL(string: "https://github.com/Leviidev/Husk/releases")!)
                    }.padding(.vertical, 12)
                }
                Section("Добавить приложение") {
                    TextField("https://…/app.apk", text: $address).keyboardType(.URL).textInputAutocapitalization(.never).autocorrectionDisabled()
                    Button { Task { await library.download(address) } } label: { Label("Скачать APK", systemImage: "arrow.down.circle.fill") }.disabled(library.busy)
                    Button { importing = true } label: { Label("Импорт из Файлов", systemImage: "folder") }.disabled(library.busy)
                    if library.busy { ProgressView("Загрузка") }
                    if !library.status.isEmpty { Text(library.status).font(.footnote).foregroundStyle(.secondary) }
                }
                Section("Библиотека") {
                    if library.items.isEmpty { Text("Пока нет приложений").foregroundStyle(.secondary) }
                    ForEach(library.items.filter { search.isEmpty || $0.name.localizedCaseInsensitiveContains(search) }) { item in
                        VStack(alignment: .leading, spacing: 8) {
                            Label(item.name, systemImage: "shippingbox.fill").font(.headline)
                            Text(ByteCountFormatter.string(fromByteCount: item.bytes, countStyle: .file)).font(.caption).foregroundStyle(.secondary)
                            ShareLink(item: library.file(item)) { Label("Передать / сохранить APK", systemImage: "square.and.arrow.up") }
                            DisclosureGroup("SHA-256") { Text(item.hash).font(.caption.monospaced()).textSelection(.enabled) }
                        }.swipeActions { Button(role: .destructive) { library.remove(item) } label: { Label("Удалить", systemImage: "trash") } }
                    }
                }
                Section("Как запустить") { Text("Сохраните пакет в Файлы через меню передачи. Откройте Husk, импортируйте пакет и выберите приложение. Может потребоваться JIT. APK Bridge не выполняет Android-код самостоятельно.").font(.footnote) }
            }.navigationTitle("APK Bridge").searchable(text: $search, prompt: "Поиск APK").tint(.cyan)
            .fileImporter(isPresented: $importing, allowedContentTypes: [.data], allowsMultipleSelection: false) { result in
                do { guard let url = try result.get().first else { return }; let access = url.startAccessingSecurityScopedResource(); defer { if access { url.stopAccessingSecurityScopedResource() } }; try library.add(url, name: url.lastPathComponent) } catch { library.status = error.localizedDescription }
            }
        }
    }
}
