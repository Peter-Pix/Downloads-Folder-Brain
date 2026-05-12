import SwiftUI

struct ContentView: View {
    @EnvironmentObject var viewModel: AppViewModel

    var body: some View {
        NavigationView {
            SidebarView()
            FileListView()
            DetailView()
        }
        .toolbar {
            ToolbarItem(placement: .status) {
                HStack {
                    Circle()
                        .fill(viewModel.isAIOnline ? Color.green : Color.red)
                        .frame(width: 8, height: 8)
                    Text(viewModel.isAIOnline ? "AI Online" : "AI Offline")
                        .font(.caption)
                        .foregroundColor(.secondary)
                }
            }
        }
    }
}
