import { useState, useRef } from 'react'
import './ChatInput.css'

function ChatInput({ onSend, isLoading }) {
    const [input, setInput] = useState('')
    const textareaRef = useRef(null)

    const handleSubmit = (e) => {
        e.preventDefault()
        if (!input.trim() || isLoading) return
        onSend(input)
        setInput('')
        // Reset textarea height
        if (textareaRef.current) {
            textareaRef.current.style.height = 'auto'
        }
    }

    const handleKeyDown = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault()
            handleSubmit(e)
        }
    }

    const handleInput = (e) => {
        setInput(e.target.value)
        // Auto-resize textarea
        const ta = textareaRef.current
        if (ta) {
            ta.style.height = 'auto'
            ta.style.height = Math.min(ta.scrollHeight, 120) + 'px'
        }
    }

    return (
        <div className="chat-input-wrapper">
            <form className="chat-input-form" onSubmit={handleSubmit} id="chat-form">
                <div className="input-container">
                    <textarea
                        ref={textareaRef}
                        className="chat-textarea"
                        id="chat-input"
                        value={input}
                        onChange={handleInput}
                        onKeyDown={handleKeyDown}
                        placeholder={isLoading ? 'Waiting for response...' : 'Ask about TechCorp products & services...'}
                        disabled={isLoading}
                        rows={1}
                    />
                    <button
                        type="submit"
                        className={`send-btn ${input.trim() && !isLoading ? 'active' : ''}`}
                        disabled={!input.trim() || isLoading}
                        id="send-button"
                    >
                        {isLoading ? (
                            <span className="send-spinner"></span>
                        ) : (
                            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                                <line x1="22" y1="2" x2="11" y2="13" />
                                <polygon points="22 2 15 22 11 13 2 9 22 2" />
                            </svg>
                        )}
                    </button>
                </div>
                <p className="input-hint">
                    Press <kbd>Enter</kbd> to send · <kbd>Shift+Enter</kbd> for new line
                </p>
            </form>
        </div>
    )
}

export default ChatInput
