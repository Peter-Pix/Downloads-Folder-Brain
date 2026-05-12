import Foundation

struct FileItem: Identifiable, Codable, Hashable {
    let id: Int
    let original_name: String
    let new_name: String
    let current_path: String
    let category_id: Int?
    let summary: String?
    let tags: [String]?
    
    // Optional distance for search results
    var distance: Double?
}

struct SearchResponse: Codable {
    let results: [FileItem]
    let query: String
}

struct UndoResponse: Codable {
    let status: String
    let message: String
}

struct HealthResponse: Codable {
    let status: String
    let service: String
    let ai_engine_running: Bool
}
