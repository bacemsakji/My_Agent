import { useState, useEffect, useCallback, useRef } from 'react';
import { Menu, X, AlertOctagon } from 'lucide-react';
import Chat from './components/Chat';
import Sidebar from './components/Sidebar';
import LoginPage from './pages/LoginPage';
import StatusPage from './pages/StatusPage';
import ActivityPage from './pages/ActivityPage';
import SettingsPage from './pages/SettingsPage';
import { AuthProvider, useAuth } from './hooks/useAuth';
import { useWebSocketChat } from './hooks/useWebSocket';
import type { ChatEvent } from './hooks/useWebSocket';
import {
  listConversations, deleteConversation,
  getMessages, activateEmergencyStop, getScreenshot, sendChat,
} from './services/api';
import type { Conversation } from './services/api';

interface UIMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  streaming?: boolean;
  tool_calls?: any[];
  tool_results?: any[];
  timestamp?: Date;
  image_base64?: string;
}

function AppContent() {
  const { isAuthenticated, username, loading, logout, setAuthenticated } = useAuth();
  const [page, setPage] = useState('chat');
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConvId, setActiveConvId] = useState<number | null>(null);
  const [messages, setMessages] = useState<UIMessage[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [emergencyActive, setEmergencyActive] = useState(false);
  const [viewportHeight, setViewportHeight] = useState<string>('100dvh');
  const [viewportTop, setViewportTop] = useState<string>('0px');
  const stopRef = useRef(false);

  // Handle iOS virtual keyboard resize
  useEffect(() => {
    const vv = window.visualViewport;
    if (!vv) return;

    const handleResize = () => {
      setViewportHeight(`${vv.height}px`);
      setViewportTop(`${vv.offsetTop}px`);
      window.scrollTo(0, 0);
    };

    vv.addEventListener('resize', handleResize);
    vv.addEventListener('scroll', handleResize);
    handleResize();

    return () => {
      vv.removeEventListener('resize', handleResize);
      vv.removeEventListener('scroll', handleResize);
    };
  }, []);

  const { connected, sendMessage, setCurrentConvId } = useWebSocketChat(isAuthenticated);

  // Load conversations
  const loadConversations = useCallback(async () => {
    if (!isAuthenticated) return;
    try {
      const convs = await listConversations();
      setConversations(convs);
    } catch (e) {
      console.error('Failed to load conversations:', e);
    }
  }, [isAuthenticated]);

  useEffect(() => {
    if (isAuthenticated) {
      loadConversations();
    }
  }, [isAuthenticated, loadConversations]);

  // Load messages when switching conversations
  const loadMessages = async (convId: number) => {
    try {
      const msgs = await getMessages(convId);
      const uiMsgs: UIMessage[] = msgs.map(m => ({
        id: `msg-${m.id}`,
        role: m.role as 'user' | 'assistant',
        content: m.content,
        tool_calls: m.tool_calls || undefined,
        tool_results: m.tool_results || undefined,
        timestamp: new Date(m.created_at),
      }));
      setMessages(uiMsgs);
    } catch (e) {
      console.error('Failed to load messages:', e);
    }
  };

  const handleSelectConversation = (id: number) => {
    setActiveConvId(id);
    setCurrentConvId(id);
    loadMessages(id);
    setSidebarOpen(false);
  };

  const handleNewConversation = () => {
    setActiveConvId(null);
    setCurrentConvId(null);
    setMessages([]);
    setPage('chat');
    setSidebarOpen(false);
  };

  const handleDeleteConversation = async (id: number) => {
    try {
      await deleteConversation(id);
      await loadConversations();
      if (activeConvId === id) {
        handleNewConversation();
      }
    } catch (e) {
      console.error('Failed to delete:', e);
    }
  };

  const handleSendMessage = useCallback(async (userText: string) => {
    if (isStreaming || emergencyActive) return;
    stopRef.current = false;

    const userMsg: UIMessage = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: userText,
      timestamp: new Date(),
    };

    const assistantMsgId = `assistant-${Date.now()}`;
    const assistantMsg: UIMessage = {
      id: assistantMsgId,
      role: 'assistant',
      content: '',
      streaming: true,
      tool_calls: [],
      tool_results: [],
      timestamp: new Date(),
    };

    setMessages(prev => [...prev, userMsg, assistantMsg]);
    setIsStreaming(true);

    let finalText = '';
    let toolCalls: any[] = [];
    let toolResults: any[] = [];
    let newConvId = activeConvId;

    try {
      await sendMessage(
        userText,
        activeConvId,
        (event: ChatEvent) => {
          if (stopRef.current) return;

          if (event.type === 'conversation_id' && event.conversation_id) {
            newConvId = event.conversation_id;
            setActiveConvId(event.conversation_id);
          }

          if (event.type === 'text' && event.content) {
            finalText += event.content;
            setMessages(prev =>
              prev.map(m =>
                m.id === assistantMsgId
                  ? { ...m, content: finalText }
                  : m
              )
            );
          }

          if (event.type === 'tool_start') {
            const tc = { name: event.name!, args: event.args || {} };
            toolCalls = [...toolCalls, tc];
            setMessages(prev =>
              prev.map(m =>
                m.id === assistantMsgId
                  ? { ...m, tool_calls: toolCalls }
                  : m
              )
            );
          }

          if (event.type === 'tool_end') {
            const tr = { tool: event.name!, result: event.result || {} };
            toolResults = [...toolResults, tr];

            // Check for screenshot
            const imgData = event.result?.image_base64;
            setMessages(prev =>
              prev.map(m =>
                m.id === assistantMsgId
                  ? {
                      ...m,
                      tool_results: toolResults,
                      image_base64: imgData || m.image_base64,
                    }
                  : m
              )
            );
          }

          if (event.type === 'done') {
            const doneText = event.text || finalText;
            setMessages(prev =>
              prev.map(m =>
                m.id === assistantMsgId
                  ? {
                      ...m,
                      content: doneText,
                      streaming: false,
                      tool_calls: event.tool_calls || toolCalls,
                      tool_results: event.tool_results || toolResults,
                    }
                  : m
              )
            );
          }
        }
      );
    } catch (_wsError: any) {
      // Fallback: try REST chat API if WebSocket is connecting or unavailable
      try {
        const resp = await sendChat(userText, activeConvId || undefined);
        newConvId = resp.conversation_id;
        setActiveConvId(resp.conversation_id);
        setMessages(prev =>
          prev.map(m =>
            m.id === assistantMsgId
              ? {
                  ...m,
                  content: resp.text,
                  streaming: false,
                  tool_calls: resp.tool_calls || [],
                  tool_results: resp.tool_results || [],
                }
              : m
          )
        );
      } catch (restErr: any) {
        setMessages(prev =>
          prev.map(m =>
            m.id === assistantMsgId
              ? {
                  ...m,
                  content: `Connection error: ${restErr.message}. Make sure the backend is running.`,
                  streaming: false,
                }
              : m
          )
        );
      }
    } finally {
      setIsStreaming(false);
      // Refresh conversation list
      if (newConvId) {
        await loadConversations();
      }
    }
  }, [isStreaming, emergencyActive, activeConvId, sendMessage, loadConversations]);

  const handleStop = () => {
    stopRef.current = true;
    setIsStreaming(false);
    setMessages(prev => prev.map(m =>
      m.streaming ? { ...m, streaming: false, content: m.content + '\n\n[Stopped]' } : m
    ));
  };

  const handleScreenshot = async () => {
    setIsStreaming(true);
    const screenshotMsgId = `screenshot-${Date.now()}`;
    setMessages(prev => [...prev, {
      id: screenshotMsgId,
      role: 'assistant',
      content: 'Taking screenshot...',
      streaming: true,
      timestamp: new Date(),
    }]);

    try {
      const data = await getScreenshot();
      setMessages(prev => prev.map(m =>
        m.id === screenshotMsgId ? {
          ...m,
          content: data.success ? `Screenshot captured (${data.width}x${data.height})` : `Screenshot failed: ${data.error}`,
          image_base64: data.image_base64,
          streaming: false,
        } : m
      ));
    } catch (e: any) {
      setMessages(prev => prev.map(m =>
        m.id === screenshotMsgId ? { ...m, content: `Screenshot error: ${e.message}`, streaming: false } : m
      ));
    } finally {
      setIsStreaming(false);
    }
  };

  const handleEmergencyStop = async () => {
    try {
      await activateEmergencyStop();
      setEmergencyActive(true);
      stopRef.current = true;
      setIsStreaming(false);
      alert('Emergency stop activated: all automation halted.');
    } catch (e: any) {
      alert('Emergency stop failed: ' + e.message);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-950">
        <div className="w-10 h-10 border-2 border-indigo-500/30 border-t-indigo-500 rounded-full animate-spin" />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <LoginPage onLogin={(uname) => setAuthenticated(true, uname)} />;
  }

  return (
    <div
      className="flex bg-[#09090b] overflow-hidden text-zinc-100 fixed left-0 right-0 w-full"
      style={{ height: viewportHeight, top: viewportTop }}
    >
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/60 z-30 lg:hidden backdrop-blur-sm"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar - mobile: overlay, desktop: persistent */}
      <div className={`
        fixed lg:static inset-y-0 left-0 z-40 lg:z-auto
        transform transition-transform duration-200 ease-out
        ${sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}
      `}>
        <Sidebar
          conversations={conversations}
          activeConvId={activeConvId}
          connected={connected}
          currentPage={page}
          onSelectConversation={handleSelectConversation}
          onNewConversation={handleNewConversation}
          onDeleteConversation={handleDeleteConversation}
          onNavigate={setPage}
          onEmergencyStop={handleEmergencyStop}
          username={username}
          onLogout={logout}
        />
      </div>

      {/* Main content */}
      <div className="flex flex-col flex-1 min-w-0 bg-[#09090b]">
        {/* Mobile header */}
        <div className="flex items-center justify-between px-4 pb-3 pt-safe border-b border-zinc-800/80 bg-[#0c0c10] lg:hidden flex-shrink-0">
          <div className="flex items-center gap-2.5">
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="p-1.5 text-zinc-400 hover:text-white rounded-lg hover:bg-zinc-800 transition-colors"
              type="button"
            >
              {sidebarOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
            <span className="font-semibold text-white tracking-tight text-sm">MyAgent</span>
          </div>

          {emergencyActive && (
            <div className="flex items-center gap-1.5 px-2 py-0.5 rounded-full bg-rose-500/15 text-rose-400 border border-rose-500/20 text-xs font-medium">
              <AlertOctagon className="w-3.5 h-3.5" />
              <span>Stopped</span>
            </div>
          )}
        </div>

        {/* Page content */}
        <div className="flex-1 overflow-hidden">
          {page === 'chat' && (
            <Chat
              messages={messages}
              isStreaming={isStreaming}
              onSend={handleSendMessage}
              onStop={handleStop}
              onScreenshot={handleScreenshot}
            />
          )}
          {page === 'status' && (
            <div className="h-full overflow-y-auto"><StatusPage /></div>
          )}
          {page === 'activity' && (
            <div className="h-full overflow-y-auto"><ActivityPage /></div>
          )}
          {page === 'settings' && (
            <div className="h-full overflow-y-auto"><SettingsPage /></div>
          )}
        </div>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  );
}
