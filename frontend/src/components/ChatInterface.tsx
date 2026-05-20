/**
 * Main chat interface component.
 * 
 * Combines message display with input form for a complete
 * chat experience.
 */

import { useState, useCallback, FormEvent } from 'react';
import type { ChatMessage } from '../types';
import { MessageList } from './MessageList';

interface ChatInterfaceProps {
  messages: ChatMessage[];
  isLoading: boolean;
  error: string | null;
  onSendMessage: (question: string) => Promise<void>;
  onClearChat: () => void;
  hasDocuments: boolean;
}

export function ChatInterface({
  messages,
  isLoading,
  error,
  onSendMessage,
  onClearChat,
  hasDocuments,
}: ChatInterfaceProps) {
  const [input, setInput] = useState('');

  const handleSubmit = useCallback(async (e: FormEvent) => {
    e.preventDefault();
    
    if (!input.trim() || isLoading) return;
    
    const question = input;
    setInput('');
    await onSendMessage(question);
  }, [input, isLoading, onSendMessage]);

  const handleKeyDown = useCallback((e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e as unknown as FormEvent);
    }
  }, [handleSubmit]);

  return (
    <div className="chat-container">
      <MessageList messages={messages} isLoading={isLoading} />
      
      {error && (
        <div className="error-message">
          ⚠️ {error}
        </div>
      )}
      
      <div className="chat-input-container">
        <form className="chat-input-form" onSubmit={handleSubmit}>
          <input
            type="text"
            className="chat-input"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={
              hasDocuments
                ? "Ask a question about your documents..."
                : "Upload a document first to ask questions"
            }
            disabled={isLoading || !hasDocuments}
            aria-label="Question input"
          />
          <button
            type="submit"
            className="send-button"
            disabled={isLoading || !input.trim() || !hasDocuments}
          >
            {isLoading ? (
              <>
                <span className="loading-spinner" /> Thinking...
              </>
            ) : (
              <>Send</>
            )}
          </button>
        </form>
      </div>
    </div>
  );
}
