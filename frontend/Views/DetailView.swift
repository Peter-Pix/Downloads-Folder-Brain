import SwiftUI

struct DetailView: View {
    @EnvironmentObject var viewModel: AppViewModel
    
    var body: some View {
        if let file = viewModel.selectedFile {
            ScrollView {
                VStack(alignment: .leading, spacing: 20) {
                    
                    // Header
                    VStack(alignment: .leading, spacing: 8) {
                        Text(file.new_name)
                            .font(.largeTitle)
                            .fontWeight(.bold)
                        
                        Text("Original: \(file.original_name)")
                            .font(.subheadline)
                            .foregroundColor(.secondary)
                    }
                    
                    Divider()
                    
                    // Summary
                    VStack(alignment: .leading, spacing: 8) {
                        Label("AI Summary", systemImage: "sparkles")
                            .font(.headline)
                            .foregroundColor(.purple)
                        
                        Text(file.summary ?? "No summary available.")
                            .font(.body)
                            .fixedSize(horizontal: false, vertical: true)
                    }
                    .padding()
                    .background(Color.purple.opacity(0.1))
                    .cornerRadius(8)
                    
                    // Tags
                    if let tags = file.tags, !tags.isEmpty {
                        VStack(alignment: .leading, spacing: 8) {
                            Text("Tags")
                                .font(.headline)
                            
                            ScrollView(.horizontal, showsIndicators: false) {
                                HStack {
                                    ForEach(tags, id: \.self) { tag in
                                        Text(tag)
                                            .font(.caption)
                                            .padding(.horizontal, 10)
                                            .padding(.vertical, 5)
                                            .background(Color.blue.opacity(0.1))
                                            .foregroundColor(.blue)
                                            .cornerRadius(8)
                                    }
                                }
                            }
                        }
                    }
                    
                    // Path info
                    VStack(alignment: .leading, spacing: 4) {
                        Text("Location")
                            .font(.headline)
                        Text(file.current_path)
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }
                    
                    Spacer()
                    
                    // Actions
                    HStack {
                        Button(action: {
                            let url = URL(fileURLWithPath: file.current_path)
                            NSWorkspace.shared.activateFileViewerSelecting([url])
                        }) {
                            Label("Reveal in Finder", systemImage: "magnifyingglass")
                        }
                        
                        Spacer()
                        
                        Button(action: {
                            viewModel.undoAction(for: file)
                        }) {
                            Label("Undo Action", systemImage: "arrow.uturn.backward")
                                .foregroundColor(.red)
                        }
                    }
                    .padding(.top, 20)
                }
                .padding(24)
            }
            .frame(minWidth: 300, idealWidth: 400)
        } else {
            VStack {
                Image(systemName: "folder.badge.questionmark")
                    .font(.system(size: 50))
                    .foregroundColor(.secondary)
                    .padding()
                Text("Select a file to view details")
                    .font(.headline)
                    .foregroundColor(.secondary)
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
        }
    }
}
