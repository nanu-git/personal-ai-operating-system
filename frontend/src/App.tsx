
import { useState } from "react";
import Sidebar from "./components/layout/Sidebar";
import Header from "./components/layout/Header";
import Workspace from "./pages/Workspace";

function App() {
  const [activeView, setActiveView] = useState("Chat");
  const [chatKey, setChatKey] = useState(0);

  function handleNewChat() {
    setActiveView("Chat");
    setChatKey((previous) => previous + 1);
  }

  return (
    <div className="flex h-screen overflow-hidden bg-[#0b0d12]">
      <Sidebar
        activeView={activeView}
        onViewChange={setActiveView}
        onNewChat={handleNewChat}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <Header activeView={activeView} />

        <div className="flex min-h-0 flex-1 flex-col">
          {activeView === "Chat" ? (
            <Workspace key={chatKey} />
          ) : (
            <main className="flex flex-1 items-center justify-center">
              <p className="text-sm text-gray-400">
                {activeView} module will be implemented in a future milestone.
              </p>
            </main>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;
