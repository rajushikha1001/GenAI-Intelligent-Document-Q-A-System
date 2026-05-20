/**
 * Component for rendering chat message history.
 */

import { useEffect, useRef } from 'react';
import type { ChatMessage } from '../types';

interface MessageListProps {
  messages: ChatMessage[];
  isLoading: boolean;
}

export function MessageList({ messages, isLoading }: MessageListProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  if (messages.length === 0 && !isLoading) {
    return (
      <div className="empty-state">
        <div className="empty-state-icon">💬</div>
        <p>Ask a question about your documents</p>
        <p style={{ fontSize: '0.9rem', marginTop: '0.5rem' }}>
          Upload documents first, then ask questions about their content.
        </p>
      </div>
    );
  }

  return (
    <div className="message-list">
      {messages.map((message) => (
        <div key={message.id} className={`message ${message.role}`}>
          <div className="message-content">{message.content}</div>
          
          {message.sources && message.sources.length > 0 && (
            <div className="message-sources">
              <div className="sources-label">Sources:</div>
              {message.sources.map((source, idx) => (
                <div key={idx} className="source-item">
                  <div className="source-name">
                    {source.document_name}
                    <span className="source-score">
                      {' '}({Math.round(source.relevance_score * 100)}% relevant)
                    </span>
                  </div>
                  <div className="source-text">{source.text}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      ))}
      
      {isLoading && (
        <div className="message assistant">
          <div className="typing-indicator">
            <span className="typing-dot" />
            <span className="typing-dot" />
            <span className="typing-dot" />
          </div>
        </div>
      )}
      
      <div ref={bottomRef} />
    </div>
  );
}
