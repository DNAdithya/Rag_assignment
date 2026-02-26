import { useEffect, useRef } from 'react'
import MessageBubble from './MessageBubble'
import './ChatWindow.css'

function ChatWindow({ messages, isLoading }) {
    const bottomRef = useRef(null)
    const containerRef = useRef(null)

    // Auto-scroll to bottom on new messages
    useEffect(() => {
        if (bottomRef.current) {
            bottomRef.current.scrollIntoView({ behavior: 'smooth' })
        }
    }, [messages, isLoading])

    return (
        <div className="chat-window" ref={containerRef} id="chat-window">
            {messages.length === 0 && !isLoading && (
                <div className="empty-state">
                    <div className="empty-icon">🧠</div>
                    <h3>Start a conversation</h3>
                    <p>Ask me anything about TechCorp's products and services.</p>
                </div>
            )}

            <div className="messages-container">
                {messages.map((msg, index) => (
                    <MessageBubble key={index} message={msg} />
                ))}

                {isLoading && (
                    <div className="typing-indicator" id="loading-indicator">
                        <div className="typing-avatar">TC</div>
                        <div className="typing-dots">
                            <span></span>
                            <span></span>
                            <span></span>
                        </div>
                    </div>
                )}

                <div ref={bottomRef} />
            </div>
        </div>
    )
}

export default ChatWindow
