
import {
  MessageSquare,
  Brain,
  Bot,
  FolderOpen,
  Settings,
  Plus,
  PanelLeftClose,
} from "lucide-react";

interface SidebarProps {
  activeView: string;
  onViewChange: (view: string) => void;
  onNewChat: () => void;
}

const navigation = [
  { name: "Chat", icon: MessageSquare },
  { name: "Memory", icon: Brain },
  { name: "Agents", icon: Bot },
  { name: "Knowledge Base", icon: FolderOpen },
];

export default function Sidebar({
  activeView,
  onViewChange,
  onNewChat,
}: SidebarProps) {
  return (
    <aside className="flex h-screen w-64 shrink-0 flex-col border-r border-white/10 bg-[#101116] p-4">
      <div className="mb-8 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-violet-600">
            <Brain size={21} className="text-white" />
          </div>
          <div>
            <h1 className="font-semibold text-white">PAIOS</h1>
            <p className="text-xs text-gray-500">Personal AI OS</p>
          </div>
        </div>
        <PanelLeftClose size={18} className="text-gray-500" />
      </div>

      <button
        onClick={onNewChat}
        className="mb-7 flex items-center justify-center gap-2 rounded-xl bg-violet-600 px-4 py-3 text-sm font-medium text-white transition hover:bg-violet-500"
      >
        <Plus size={18} />
        New Chat
      </button>

      <p className="mb-3 px-2 text-xs font-semibold uppercase tracking-wider text-gray-500">
        Workspace
      </p>

      <nav className="space-y-1">
        {navigation.map(({ name, icon: Icon }) => (
          <button
            key={name}
            onClick={() => onViewChange(name)}
            className={`flex w-full items-center gap-3 rounded-lg px-3 py-3 text-sm transition ${
              activeView === name
                ? "bg-violet-500/15 text-violet-300"
                : "text-gray-400 hover:bg-white/5 hover:text-white"
            }`}
          >
            <Icon size={19} />
            {name}
          </button>
        ))}
      </nav>

      <div className="mt-auto border-t border-white/10 pt-4">
        <button
          onClick={() => onViewChange("Settings")}
          className={`flex w-full items-center gap-3 rounded-lg px-3 py-3 text-sm transition ${
            activeView === "Settings"
              ? "bg-violet-500/15 text-violet-300"
              : "text-gray-400 hover:bg-white/5 hover:text-white"
          }`}
        >
          <Settings size={19} />
          Settings
        </button>

        <div className="mt-4 rounded-xl bg-white/5 p-3">
          <p className="text-xs font-medium text-white">Local AI Engine</p>
          <p className="mt-1 text-xs text-gray-500">Ollama · Qwen3</p>
        </div>
      </div>
    </aside>
  );
}
