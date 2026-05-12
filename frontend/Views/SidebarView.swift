import SwiftUI

struct SidebarView: View {
    @EnvironmentObject var viewModel: AppViewModel
    
    var body: some View {
        List(selection: $viewModel.selectedCategory) {
            Section(header: Text("Library")) {
                ForEach(viewModel.categories, id: \.self) { category in
                    NavigationLink(destination: FileListView(), tag: category, selection: $viewModel.selectedCategory) {
                        Label(category, systemImage: iconForCategory(category))
                    }
                }
            }
        }
        .listStyle(SidebarListStyle())
        .frame(minWidth: 150, idealWidth: 200, maxWidth: 250)
    }
    
    func iconForCategory(_ category: String) -> String {
        switch category {
        case "All": return "tray.2"
        case "Invoices", "Receipts": return "dollarsign.circle"
        case "Contracts": return "signature"
        case "Beats/Sounds": return "waveform"
        case "Screenshots", "Images": return "photo"
        case "PDFs": return "doc.richtext"
        case "Coding Scripts": return "chevron.left.forwardslash.chevron.right"
        case "Videos": return "film"
        case "Archives": return "doc.zipper"
        default: return "folder"
        }
    }
}
