/**
 * Main application component.
 * 
 * Composes the document management sidebar with the chat interface
 * to create the complete document Q&A application.
 */

import { useDocuments } from './hooks/useDocuments';
import { useChat } from './hooks/useChat';
import { FileUpload } from './components/FileUpload';
import { DocumentList } from './components/DocumentList';
import { ChatInterface } from './components/ChatInterface';

function App() {
  const {
    documents,
    isLoading: docsLoading,
    error: docsError,
    uploadDocument,
    deleteDocument,
    uploadProgress,
  } = useDocuments();
  
  const {
    messages,
    isLoading: chatLoading,
    error: chatError,
    sendMessage,
    clearMessages,
  } = useChat();

  // Get document IDs for filtering (optional: could add selection UI)
  const documentIds = documents.map(d => d.id);

  const handleSendMessage = async (question: string) => {
    // Pass document IDs to filter context to uploaded documents
    await sendMessage(question, documentIds.length > 0 ? documentIds : undefined);
  };

  return (
    <div className="app-container">
      <header className="app-header">
        <h1>📄 Document Q&A</h1>
        <p>Upload documents and ask questions about their content</p>
      </header>

      <main className="main-content">
        <aside className="sidebar">
          <h2>Documents</h2>
          
          <FileUpload
            onUpload={uploadDocument}
            isUploading={uploadProgress !== null}
            progress={uploadProgress}
          />
          
          {docsError && (
            <div className="error-message">
              ⚠️ {docsError}
            </div>
          )}
          
          <DocumentList
            documents={documents}
            isLoading={docsLoading}
            onDelete={deleteDocument}
          />
        </aside>

        <ChatInterface
          messages={messages}
          isLoading={chatLoading}
          error={chatError}
          onSendMessage={handleSendMessage}
          onClearChat={clearMessages}
          hasDocuments={documents.length > 0}
        />
      </main>
    </div>
  );
}

export default App;
