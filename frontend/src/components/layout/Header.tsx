
import { Sparkles, Circle } from "lucide-react";

interface HeaderProps {
  activeView: string;
}

export default function Header({ activeView }: HeaderProps) {
  return (
    <header className="flex h-16 shrink-0 items-center justify-between border-b border-white/10 px-6">
      <div>
        <h2 className="text-sm font-semibold text-white">
          {activeView}
        </h2>
        <p className="text-xs text-gray-500">
          Your personal AI workspace
        </p>
      </div>

      <div className="flex items-center gap-2 rounded-full border border-white/10 px-3 py-2">
        <Circle size={8} className="fill-amber-400 text-amber-400" />
        <span className="text-xs text-gray-400">
          Backend connection pending
        </span>
        <Sparkles size={15} className="ml-1 text-violet-400" />
      </div>
    </header>
  );
}
