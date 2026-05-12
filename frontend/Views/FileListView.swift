import SwiftUI

struct FileListView: View {
    @EnvironmentObject var viewModel: AppViewModel
    
    var filteredFiles: [FileItem] {
        if viewModel.selectedCategory == "All" {
            return viewModel.files
        } else {
            // Need a way to match category ID to string for a real app,
            // but for MVP if we rely on search/all or basic grouping
            return viewModel.files // Stubed to show all for now
        }
    }
    
    var body: some View {
        VStack(spacing: 0) {
            SearchBarView(text: $viewModel.searchText)
                .padding()
            
            List(selection: $viewModel.selectedFile) {
                ForEach(filteredFiles) { file in
                    FileRowView(file: file)
                        .tag(file)
                }
            }
            .listStyle(InsetListStyle())
        }
        .frame(minWidth: 250, idealWidth: 300)
    }
}

struct FileRowView: View {
    let file: FileItem
    
    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(file.new_name)
                .font(.headline)
                .lineLimit(1)
            
            HStack {
                Text(file.original_name)
                    .font(.caption)
                    .foregroundColor(.secondary)
                    .lineLimit(1)
                
                Spacer()
                
                if let distance = file.distance {
                    Text("Match: \(String(format: "%.2f", 1.0 - distance))")
                        .font(.caption2)
                        .foregroundColor(.blue)
                }
            }
        }
        .padding(.vertical, 4)
    }
}

struct SearchBarView: View {
    @Binding var text: String
    
    var body: some View {
        HStack {
            Image(systemName: "magnifyingglass")
                .foregroundColor(.secondary)
            
            TextField("Search natural language...", text: $text)
                .textFieldStyle(PlainTextFieldStyle())
            
            if !text.isEmpty {
                Button(action: { text = "" }) {
                    Image(systemName: "xmark.circle.fill")
                        .foregroundColor(.secondary)
                }
                .buttonStyle(PlainButtonStyle())
            }
        }
        .padding(8)
        .background(Color(NSColor.controlBackgroundColor).opacity(0.5))
        .cornerRadius(8)
        .overlay(
            RoundedRectangle(cornerRadius: 8)
                .stroke(Color.secondary.opacity(0.2), lineWidth: 1)
        )
    }
}
