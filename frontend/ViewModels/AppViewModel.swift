import SwiftUI
import Combine

class AppViewModel: ObservableObject {
    @Published var files: [FileItem] = []
    @Published var selectedFile: FileItem?
    @Published var categories: [String] = ["All", "Invoices", "Contracts", "Beats/Sounds", "Screenshots", "Receipts", "PDFs", "Coding Scripts", "Images", "Videos", "Archives", "Other"]
    @Published var selectedCategory: String = "All"
    @Published var searchText: String = ""
    @Published var isAIOnline: Bool = false
    
    private var cancellables = Set<AnyCancellable>()
    private let baseURL = URL(string: "http://127.0.0.1:4444")!
    
    init() {
        checkHealth()
        fetchFiles()
        
        $searchText
            .debounce(for: .milliseconds(500), scheduler: RunLoop.main)
            .removeDuplicates()
            .sink { [weak self] query in
                if query.isEmpty {
                    self?.fetchFiles()
                } else {
                    self?.performSearch(query: query)
                }
            }
            .store(in: &cancellables)
    }
    
    func checkHealth() {
        let url = baseURL.appendingPathComponent("health")
        URLSession.shared.dataTask(with: url) { data, _, _ in
            if let data = data, let response = try? JSONDecoder().decode(HealthResponse.self, from: data) {
                DispatchQueue.main.async {
                    self.isAIOnline = response.ai_engine_running
                }
            }
        }.resume()
    }
    
    func fetchFiles() {
        let url = baseURL.appendingPathComponent("files")
        URLSession.shared.dataTask(with: url) { data, _, _ in
            if let data = data, let files = try? JSONDecoder().decode([FileItem].self, from: data) {
                DispatchQueue.main.async {
                    self.files = files
                }
            }
        }.resume()
    }
    
    func performSearch(query: String) {
        let url = baseURL.appendingPathComponent("search")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        let body = ["query": query, "limit": 20] as [String : Any]
        request.httpBody = try? JSONSerialization.data(withJSONObject: body)
        
        URLSession.shared.dataTask(with: request) { data, _, _ in
            if let data = data, let response = try? JSONDecoder().decode(SearchResponse.self, from: data) {
                DispatchQueue.main.async {
                    self.files = response.results
                }
            }
        }.resume()
    }
    
    func undoAction(for file: FileItem) {
        let url = baseURL.appendingPathComponent("undo/\(file.id)")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        
        URLSession.shared.dataTask(with: request) { data, response, error in
            if let httpResponse = response as? HTTPURLResponse, httpResponse.statusCode == 200 {
                DispatchQueue.main.async {
                    self.fetchFiles()
                    if self.selectedFile?.id == file.id {
                        self.selectedFile = nil
                    }
                }
            }
        }.resume()
    }
}
