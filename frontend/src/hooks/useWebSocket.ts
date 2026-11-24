import { useState, useEffect, useRef, useCallback } from 'react';
import { createChatWebSocket, getToken } from '../services/api';

export interface ChatEvent {
  type: 'text' | 'tool_start' | 'tool_end' | 'done' | 'error' | 'conversation_id';
  content?: string;
  name?: string;
  args?: Record<string, any>;
  result?: Record<string, any>;
  text?: string;
  tool_calls?: any[];
  tool_results?: any[];
  conversation_id?: number;
}

export interface StreamingMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  tool_calls?: any[];
  tool_results?: any[];
  streaming?: boolean;
}

export const useWebSocketChat = (enabled: boolean = true) => {
  const wsRef = useRef<WebSocket | null>(null);
  const [connected, setConnected] = useState(false);
  const [currentConvId, setCurrentConvId] = useState<number | null>(null);
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const connect = useCallback(() => {
    if (!enabled) return;
    const token = getToken();
    if (!token) return;

    if (wsRef.current && (wsRef.current.readyState === WebSocket.OPEN || wsRef.current.readyState === WebSocket.CONNECTING)) {
      return;
    }

    try {
      const ws = createChatWebSocket(token);

      ws.onopen = () => {
        setConnected(true);
        console.log('[WS] Connected');
      };

      ws.onclose = () => {
        setConnected(false);
        console.log('[WS] Disconnected, reconnecting in 3s...');
        if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);
        reconnectTimeoutRef.current = setTimeout(connect, 3000);
      };

      ws.onerror = (err) => {
        console.error('[WS] Error:', err);
      };

      wsRef.current = ws;
    } catch (err) {
      console.error('[WS] Connect failed:', err);
    }
  }, [enabled]);

  useEffect(() => {
    if (enabled) {
      connect();
    }
    return () => {
      if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [enabled, connect]);

  const sendMessage = useCallback(
    (
      message: string,
      conversationId: number | null,
      onEvent: (event: ChatEvent) => void,
    ): Promise<void> => {
      return new Promise((resolve, reject) => {
        if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
          reject(new Error('WebSocket not connected'));
          return;
        }

        const handler = (event: MessageEvent) => {
          try {
            const data: ChatEvent = JSON.parse(event.data);
            onEvent(data);

            if (data.type === 'conversation_id' && data.conversation_id) {
              setCurrentConvId(data.conversation_id);
            }

            if (data.type === 'done' || data.type === 'error') {
              wsRef.current?.removeEventListener('message', handler);
              resolve();
            }
          } catch (e) {
            console.error('[WS] Parse error:', e);
          }
        };

        wsRef.current.addEventListener('message', handler);
        wsRef.current.send(JSON.stringify({
          message,
          conversation_id: conversationId,
        }));
      });
    },
    []
  );

  return { connected, sendMessage, currentConvId, setCurrentConvId, connect };
};
