import { useState } from 'react';
import {
  MessageSquare, Settings, Activity, Monitor, Plus,
  Trash2, Cpu, ChevronRight, AlertOctagon, LogOut, Check
} from 'lucide-react';
import type { Conversation } from '../services/api';

interface SidebarProps {
  conversations: Conversation[];
  activeConvId: number | null;
  connected: boolean;
  currentPage: string;
  onSelectConversation: (id: number) => void;
  onNewConversation: () => void;
  onDeleteConversation: (id: number) => void;
  onNavigate: (page: string) => void;
  onEmergencyStop: () => void;
  username: string | null;
  onLogout: () => void;
}

export default function Sidebar({
  conversations,
  activeConvId,
  connected,
  currentPage,
  onSelectConversation,
  onNewConversation,
  onDeleteConversation,
  onNavigate,
  onEmergencyStop,
  username,
  onLogout,
}: SidebarProps) {
  const [hoveredConv, setHoveredConv] = useState<number | null>(null);
  const [confirmDelete, setConfirmDelete] = useState<number | null>(null);

  const navItems = [
    { id: 'chat', label: 'Chat', icon: MessageSquare },
    { id: 'status', label: 'PC Status', icon: Monitor },
    { id: 'activity', label: 'Activity', icon: Activity },
    { id: 'settings', label: 'Settings', icon: Settings },
  ];

  const handleDelete = (e: React.MouseEvent, convId: number) => {
    e.stopPropagation();
    if (confirmDelete === convId) {
      onDeleteConversation(convId);
      setConfirmDelete(null);
    } else {
      setConfirmDelete(convId);
      setTimeout(() => setConfirmDelete(null), 3000);
    }
  };

  return (
    <div className="flex flex-col h-full bg-[#0c0c10] border-r border-zinc-800/80 w-64 flex-shrink-0 select-none">
      {/* Brand Header */}
      <div className="flex items-center justify-between px-4 py-4 border-b border-zinc-850/80">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-xl bg-indigo-600/10 border border-indigo-500/20 flex items-center justify-center text-indigo-400">
            <Cpu className="w-4 h-4" />
          </div>
          <div>
            <div className="flex items-center gap-1.5">
              <span className="font-semibold text-zinc-100 text-sm tracking-tight">SAKJI</span>
              <span className="text-[10px] font-mono px-1 rounded bg-indigo-500/15 text-indigo-300 border border-indigo-500/20">AI</span>
            </div>
            <div className="flex items-center gap-1.5 mt-0.5">
              <span className={`w-1.5 h-1.5 rounded-full ${connected ? 'bg-emerald-400 animate-pulse' : 'bg-zinc-500'}`} />
              <span className="text-[10px] font-medium text-zinc-400">
                {connected ? 'Live' : 'Connecting'}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Navigation tabs */}
      <nav className="p-2 space-y-0.5 border-b border-zinc-850/80">
        {navItems.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => onNavigate(id)}
            className={`sidebar-item ${currentPage === id ? 'active' : ''}`}
            type="button"
          >
            <Icon className="w-4 h-4 mr-2.5 flex-shrink-0 opacity-80" />
            <span className="flex-1 text-xs">{label}</span>
            {currentPage === id && <ChevronRight className="w-3.5 h-3.5 text-zinc-500" />}
          </button>
        ))}
      </nav>

      {/* New conversation action */}
      <div className="px-2 pt-3 pb-1">
        <button
          onClick={onNewConversation}
          className="w-full flex items-center justify-center gap-2 py-2 px-3 rounded-lg text-xs font-medium text-zinc-200 bg-zinc-850/60 hover:bg-zinc-800 border border-zinc-750/60 transition-all shadow-sm"
          type="button"
        >
          <Plus className="w-3.5 h-3.5 text-indigo-400" />
          New Thread
        </button>
      </div>

      {/* Conversation history */}
      <div className="flex-1 overflow-y-auto px-2 py-2 space-y-0.5">
        <div className="px-2 py-1 text-[10px] font-medium uppercase tracking-wider text-zinc-500">
          History
        </div>

        {conversations.length === 0 ? (
          <p className="text-zinc-600 text-xs text-center py-6">No recent threads</p>
        ) : (
          conversations.map(conv => (
            <div
              key={conv.id}
              className="relative group"
              onMouseEnter={() => setHoveredConv(conv.id)}
              onMouseLeave={() => setHoveredConv(null)}
            >
              <button
                onClick={() => { onSelectConversation(conv.id); onNavigate('chat'); }}
                className={`sidebar-item pr-8 ${activeConvId === conv.id ? 'active' : ''}`}
                type="button"
              >
                <MessageSquare className="w-3.5 h-3.5 mr-2 flex-shrink-0 opacity-60" />
                <span className="truncate text-xs">{conv.title}</span>
              </button>

              {/* Delete trigger */}
              {(hoveredConv === conv.id || confirmDelete === conv.id) && (
                <button
                  onClick={(e) => handleDelete(e, conv.id)}
                  className={`absolute right-1.5 top-1/2 -translate-y-1/2 p-1 rounded-md transition-colors ${
                    confirmDelete === conv.id
                      ? 'bg-rose-500 text-white'
                      : 'text-zinc-500 hover:text-rose-400 hover:bg-zinc-800'
                  }`}
                  title={confirmDelete === conv.id ? 'Click to confirm delete' : 'Delete'}
                  type="button"
                >
                  {confirmDelete === conv.id ? (
                    <Check className="w-3 h-3" />
                  ) : (
                    <Trash2 className="w-3 h-3" />
                  )}
                </button>
              )}
            </div>
          ))
        )}
      </div>

      {/* Footer controls */}
      <div className="border-t border-zinc-850/80 p-2 space-y-1 bg-[#0a0a0d]">
        {/* Emergency Stop Switch */}
        <button
          onClick={onEmergencyStop}
          className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium text-rose-400/90 hover:text-rose-300 hover:bg-rose-950/30 border border-transparent hover:border-rose-900/40 transition-colors"
          type="button"
        >
          <AlertOctagon className="w-3.5 h-3.5" />
          <span>Emergency Stop</span>
        </button>

        {/* User profile row */}
        <div className="flex items-center gap-2.5 px-3 py-2 rounded-lg bg-zinc-900/40 border border-zinc-850/60">
          <div className="w-6 h-6 rounded-full bg-indigo-600 flex items-center justify-center text-white text-[10px] font-semibold flex-shrink-0">
            {username?.charAt(0).toUpperCase() || 'U'}
          </div>
          <span className="text-xs font-medium text-zinc-300 flex-1 truncate">{username || 'User'}</span>
          <button
            onClick={onLogout}
            className="text-zinc-500 hover:text-zinc-300 p-1 rounded transition-colors"
            title="Sign out"
            type="button"
          >
            <LogOut className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
}
