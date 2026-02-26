import { useState, useCallback, useEffect } from 'react'
import './App.css'
import ChatWindow from './components/ChatWindow'
import ChatInput from './components/ChatInput'

// Generate or retrieve session ID from localStorage
function getSessionId() {
  let sessionId = localStorage.getItem('rag_session_id')
  if (!sessionId) {
    sessionId = 'session_' + Date.now() + '_' + Math.random().toString(36).substring(2, 9)
    localStorage.setItem('rag_session_id', sessionId)
  }
  return sessionId
}

function App() {
  const [sessionId, setSessionId] = useState(getSessionId)
  const [messages, setMessages] = useState([])
  const [isLoading, setIsLoading] = useState(false)
  const [stats, setStats] = useState({ totalTokens: 0, totalQueries: 0 })

  // Add welcome message on first load
  useEffect(() => {
    setMessages([
      {
        role: 'assistant',
        content:
          "👋 Hello! I'm the **TechCorp AI Assistant**, powered by RAG (Retrieval-Augmented Generation).\n\n" +
          "I can help you with:\n" +
          "- 🔐 Password Reset\n" +
          "- 💰 Refund Policy\n" +
          "- 🚚 Shipping & Delivery\n" +
          "- 🗑️ Account Deletion\n" +
          "- 💳 Billing & Payments\n" +
          "- 🛠️ Technical Support\n" +
          "- 🔒 Privacy Policy\n" +
          "- 👤 Employee Onboarding\n" +
          "- 🛡️ Product Warranty\n" +
          "- ⚡ API Usage & Rate Limits\n\n" +
          "Ask me anything about these topics!",
        timestamp: new Date().toISOString(),
        tokensUsed: 0,
        retrievedChunks: 0,
      },
    ])
  }, [sessionId])

  const handleNewChat = useCallback(() => {
    const newId = 'session_' + Date.now() + '_' + Math.random().toString(36).substring(2, 9)
    localStorage.setItem('rag_session_id', newId)
    setSessionId(newId)
    setMessages([])
    setStats({ totalTokens: 0, totalQueries: 0 })
  }, [])

  const handleSendMessage = useCallback(
    async (message) => {
      if (!message.trim() || isLoading) return

      // Add user message
      const userMsg = {
        role: 'user',
        content: message.trim(),
        timestamp: new Date().toISOString(),
      }
      setMessages((prev) => [...prev, userMsg])
      setIsLoading(true)

      try {
        const response = await fetch('/api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            sessionId,
            message: message.trim(),
          }),
        })

        if (!response.ok) {
          const errorData = await response.json().catch(() => ({}))
          throw new Error(errorData.detail || `Server error: ${response.status}`)
        }

        const data = await response.json()

        const assistantMsg = {
          role: 'assistant',
          content: data.reply,
          timestamp: new Date().toISOString(),
          tokensUsed: data.tokensUsed || 0,
          retrievedChunks: data.retrievedChunks || 0,
          sources: data.sources || [],
        }

        setMessages((prev) => [...prev, assistantMsg])
        setStats((prev) => ({
          totalTokens: prev.totalTokens + (data.tokensUsed || 0),
          totalQueries: prev.totalQueries + 1,
        }))
      } catch (error) {
        console.error('Chat error:', error)
        const errorMsg = {
          role: 'assistant',
          content: `⚠️ **Error:** ${error.message}\n\nPlease check that the backend server is running and try again.`,
          timestamp: new Date().toISOString(),
          isError: true,
        }
        setMessages((prev) => [...prev, errorMsg])
      } finally {
        setIsLoading(false)
      }
    },
    [sessionId, isLoading]
  )

  return (
    <div className="app">
      {/* Sidebar */}
      <aside className="sidebar">
        <div className="sidebar-brand">
          <div className="brand-icon">TC</div>
          <div className="brand-text">
            <h1>TechCorp</h1>
            <span>AI Assistant</span>
          </div>
        </div>

        <button className="new-chat-btn" onClick={handleNewChat} id="new-chat-button">
          ✨ New Chat
        </button>

        <div className="sidebar-info">
          <h3>RAG-Powered</h3>
          <p>Answers are grounded in TechCorp's knowledge base using embedding-based retrieval.</p>
          <div className="sidebar-stats">
            <div className="stat-row">
              <span className="stat-label">Queries</span>
              <span className="stat-value">{stats.totalQueries}</span>
            </div>
            <div className="stat-row">
              <span className="stat-label">Tokens Used</span>
              <span className="stat-value">{stats.totalTokens.toLocaleString()}</span>
            </div>
            <div className="stat-row">
              <span className="stat-label">Session</span>
              <span className="stat-value">{sessionId.slice(0, 12)}...</span>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Chat Area */}
      <main className="main-area">
        <header className="chat-header">
          <div className="chat-header-left">
            <div className="status-dot"></div>
            <h2>TechCorp AI Support</h2>
          </div>
          <span className="session-badge">{sessionId.slice(0, 16)}</span>
        </header>

        <ChatWindow messages={messages} isLoading={isLoading} />
        <ChatInput onSend={handleSendMessage} isLoading={isLoading} />
      </main>
    </div>
  )
}

export default App
