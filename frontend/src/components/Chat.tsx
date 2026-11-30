import { useState, useRef, useEffect } from 'react';
import {
  Send, Square, Camera, Terminal, Check, X,
  ChevronDown, Loader2, Sparkles, FolderSearch, Activity, Layers
} from 'lucide-react';

interface ToolCall {
  name: string;
  args: Record<string, any>;
}

interface ToolResult {
  tool: string;
  result: Record<string, any>;
}

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  streaming?: boolean;
  tool_calls?: ToolCall[];
  tool_results?: ToolResult[];
  timestamp?: Date;
  image_base64?: string;
}

interface ChatProps {
  messages: Message[];
  isStreaming: boolean;
  onSend: (message: string) => void;
  onStop: () => void;
  onScreenshot: () => void;
}

// Markdown-lite renderer with refined HTML output
function renderContent(text: string): string {
  return text
    .replace(/```(\w+)?\n([\s\S]*?)```/g, '<pre><code>$2</code></pre>')
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/\*([^*]+)\*/g, '<em>$1</em>')
    .replace(/^### (.+)$/gm, '<h3 class="font-semibold text-zinc-100 mt-2 mb-1 text-sm">$1</h3>')
    .replace(/^## (.+)$/gm, '<h2 class="font-semibold text-zinc-100 mt-3 mb-1 text-base">$1</h2>')
    .replace(/^- (.+)$/gm, '<li class="ml-4 list-disc text-zinc-300">$1</li>')
    .replace(/\n/g, '<br/>');
}

function ToolCallCard({ toolCall, result }: { toolCall: ToolCall; result?: ToolResult }) {
  const [expanded, setExpanded] = useState(false);
  const isRunning = !result;
  const isSuccess = result?.result?.success !== false;

  return (
    <div className="tool-card animate-fade-in font-mono text-xs">
      <div
        className="flex items-center justify-between gap-2.5 cursor-pointer select-none py-0.5"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-center gap-2 min-w-0">
          <div className="w-5 h-5 rounded-md bg-zinc-800/80 border border-zinc-700/60 flex items-center justify-center flex-shrink-0">
            <Terminal className="w-3 h-3 text-zinc-400" />
          </div>
          <span className="font-medium text-zinc-200 truncate">{toolCall.name}</span>
        </div>

        <div className="flex items-center gap-2 flex-shrink-0">
          {isRunning ? (
            <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[10px] font-sans font-medium bg-amber-500/10 text-amber-300 border border-amber-500/20">
              <Loader2 className="w-2.5 h-2.5 animate-spin" />
              Running
            </span>
          ) : isSuccess ? (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-sans font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              <Check className="w-2.5 h-2.5" />
              Completed
            </span>
          ) : (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-sans font-medium bg-rose-500/10 text-rose-400 border border-rose-500/20">
              <X className="w-2.5 h-2.5" />
              Failed
            </span>
          )}

          <ChevronDown
            className={`w-3.5 h-3.5 text-zinc-500 transition-transform duration-200 ${
              expanded ? 'rotate-180' : ''
            }`}
          />
        </div>
      </div>

      {expanded && (
        <div className="mt-2.5 pt-2 border-t border-zinc-800/80 space-y-2 text-[11px] leading-relaxed">
          {toolCall.args && Object.keys(toolCall.args).length > 0 && (
            <div>
              <span className="text-zinc-500 font-sans block mb-0.5 text-[10px] uppercase tracking-wider">Arguments</span>
              <pre className="bg-zinc-950 p-2 rounded border border-zinc-850 text-zinc-300 overflow-x-auto">
                {JSON.stringify(toolCall.args, null, 2)}
              </pre>
            </div>
          )}

          {result && (
            <div>
              <span className="text-zinc-500 font-sans block mb-0.5 text-[10px] uppercase tracking-wider">Result</span>
              <pre className={`p-2 rounded border overflow-x-auto ${
                isSuccess
                  ? 'bg-zinc-950 border-zinc-850 text-zinc-300'
                  : 'bg-rose-950/20 border-rose-900/40 text-rose-300'
              }`}>
                {result.result.message || result.result.error || JSON.stringify(result.result, null, 2)}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function TypingIndicator() {
  return (
    <div className="flex items-center gap-1 px-3.5 py-3 bg-zinc-900/90 border border-zinc-800 rounded-2xl rounded-bl-sm w-fit shadow-sm">
      <span className="typing-dot" />
      <span className="typing-dot" />
      <span className="typing-dot" />
    </div>
  );
}

function ChatMessage({ message }: { message: Message }) {
  const isUser = message.role === 'user';

  return (
    <div className={`flex flex-col gap-1.5 animate-fade-in ${isUser ? 'items-end' : 'items-start'}`}>
      {/* Tool execution cards */}
      {!isUser && message.tool_calls && message.tool_calls.length > 0 && (
        <div className="w-full max-w-[85%] space-y-1.5 mb-1">
          {message.tool_calls.map((tc, i) => (
            <ToolCallCard
              key={i}
              toolCall={tc}
              result={message.tool_results?.[i]}
            />
          ))}
        </div>
      )}

      {/* Screenshot viewer */}
      {message.image_base64 && (
        <div className="max-w-[85%] rounded-xl overflow-hidden border border-zinc-800 bg-zinc-950 shadow-md">
          <img
            src={`data:image/png;base64,${message.image_base64}`}
            alt="Desktop screenshot"
            className="w-full max-h-72 object-contain cursor-pointer hover:opacity-95 transition-opacity"
            onClick={() => {
              const win = window.open();
              win?.document.write(`<img src="data:image/png;base64,${message.image_base64}" style="max-width:100%; height:auto;" />`);
            }}
          />
        </div>
      )}

      {/* Message bubble */}
      {message.content && (
        <div className={isUser ? 'chat-bubble-user' : 'chat-bubble-assistant'}>
          {isUser ? (
            <p className="whitespace-pre-wrap">{message.content}</p>
          ) : (
            <div
              className="prose text-sm max-w-none"
              dangerouslySetInnerHTML={{ __html: renderContent(message.content) }}
            />
          )}
          {message.streaming && (
            <span className="inline-block w-1.5 h-3.5 bg-indigo-400 ml-1 rounded-sm animate-pulse align-middle" />
          )}
        </div>
      )}

      {/* Message timestamp */}
      {message.timestamp && !message.streaming && (
        <span className="text-[10px] text-zinc-500 px-1 font-sans">
          {message.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
        </span>
      )}
    </div>
  );
}

export default function Chat({ messages, isStreaming, onSend, onStop, onScreenshot }: ChatProps) {
  const [input, setInput] = useState('');
  const bottomRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isStreaming]);

  const handleSend = () => {
    const msg = input.trim();
    if (!msg || isStreaming) return;
    setInput('');
    onSend(msg);
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value);
    e.target.style.height = 'auto';
    e.target.style.height = Math.min(e.target.scrollHeight, 180) + 'px';
  };

  const suggestionPrompts = [
    { label: "List Downloads folder", icon: FolderSearch, action: "List my Downloads folder" },
    { label: "System health check", icon: Activity, action: "What's my CPU and RAM usage?" },
    { label: "Desktop screenshot", icon: Camera, action: "Take a screenshot of my desktop" },
    { label: "Running processes", icon: Layers, action: "List running processes on my PC" },
  ];

  return (
    <div className="flex flex-col h-full bg-[#09090b] relative">
      {/* Messages viewport */}
      <div className="flex-1 overflow-y-auto px-4 sm:px-6 py-6 space-y-4">
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full max-w-lg mx-auto text-center px-4">
            {/* Ambient subtle glow */}
            <div className="relative mb-6">
              <div className="absolute inset-0 bg-indigo-500/20 blur-2xl rounded-full" />
              <div className="relative w-14 h-14 rounded-2xl bg-zinc-900 border border-zinc-700/60 flex items-center justify-center shadow-xl">
                <Sparkles className="w-6 h-6 text-indigo-400" />
              </div>
            </div>

            <h1 className="text-xl sm:text-2xl font-semibold tracking-tight text-white mb-2">
              SAKJI AI
            </h1>
            <p className="text-zinc-400 text-xs sm:text-sm max-w-sm mb-8 leading-relaxed">
              Autonomous computer assistant. Control files, windows, and terminal actions securely.
            </p>

            {/* Quick action tiles */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 w-full">
              {suggestionPrompts.map(({ label, icon: Icon, action }) => (
                <button
                  key={label}
                  onClick={() => onSend(action)}
                  className="flex items-center gap-3 p-3.5 bg-zinc-900/60 hover:bg-zinc-850/80 border border-zinc-800/80 hover:border-zinc-700 rounded-xl text-left transition-all duration-150 group"
                >
                  <div className="w-7 h-7 rounded-lg bg-zinc-800/80 border border-zinc-700/40 flex items-center justify-center flex-shrink-0 text-zinc-400 group-hover:text-indigo-400 transition-colors">
                    <Icon className="w-3.5 h-3.5" />
                  </div>
                  <span className="text-xs font-medium text-zinc-300 group-hover:text-white transition-colors truncate">
                    {label}
                  </span>
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map(msg => (
            <ChatMessage key={msg.id} message={msg} />
          ))
        )}

        {isStreaming && messages[messages.length - 1]?.role !== 'assistant' && (
          <div className="flex items-start">
            <TypingIndicator />
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Floating dock input area */}
      <div className="flex-shrink-0 p-3 sm:p-4 pb-safe bg-gradient-to-t from-[#09090b] via-[#09090b]/95 to-transparent">
        <div className="max-w-3xl mx-auto">
          <div className="flex items-end gap-2 bg-zinc-900/90 border border-zinc-750/70 rounded-2xl p-2 shadow-2xl focus-within:border-indigo-500/70 focus-within:ring-2 focus-within:ring-indigo-500/20 backdrop-blur-md transition-all">
            {/* Screenshot action */}
            <button
              onClick={onScreenshot}
              className="flex-shrink-0 p-2 text-zinc-400 hover:text-indigo-400 hover:bg-zinc-800/80 rounded-xl transition-all"
              title="Capture screen"
              type="button"
            >
              <Camera className="w-4 h-4" />
            </button>

            {/* Input field */}
            <textarea
              ref={textareaRef}
              value={input}
              onChange={handleInputChange}
              onKeyDown={handleKeyDown}
              onFocus={() => {
                setTimeout(() => {
                  bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
                }, 300);
              }}
              placeholder="Message SAKJI AI..."
              rows={1}
              className="flex-1 min-w-0 bg-transparent resize-none text-zinc-100 placeholder-zinc-500 focus:outline-none py-1.5 px-1.5 max-h-36 text-base sm:text-sm leading-relaxed"
              disabled={isStreaming}
            />

            {/* Send or Stop button */}
            {isStreaming ? (
              <button
                onClick={onStop}
                className="flex-shrink-0 p-2 bg-rose-600 hover:bg-rose-700 text-white rounded-xl transition-colors shadow-sm"
                title="Stop response"
                type="button"
              >
                <Square className="w-3.5 h-3.5 fill-current" />
              </button>
            ) : (
              <button
                onClick={handleSend}
                disabled={!input.trim()}
                className="flex-shrink-0 p-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-30 disabled:hover:bg-indigo-600 text-white rounded-xl transition-all shadow-sm"
                title="Send"
                type="button"
              >
                <Send className="w-3.5 h-3.5" />
              </button>
            )}
          </div>

          <div className="text-center text-[10px] text-zinc-600 mt-2 font-sans tracking-wide">
            Local-first Assistant • End-to-end encrypted
          </div>
        </div>
      </div>
    </div>
  );
}
