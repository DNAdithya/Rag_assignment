import ReactMarkdown from 'react-markdown'
import './MessageBubble.css'

function MessageBubble({ message }) {
    const isUser = message.role === 'user'
    const time = new Date(message.timestamp).toLocaleTimeString([], {
        hour: '2-digit',
        minute: '2-digit',
    })

    return (
        <div className={`message-row ${isUser ? 'user-row' : 'assistant-row'}`}>
            {!isUser && <div className="message-avatar">TC</div>}

            <div className={`message-bubble ${isUser ? 'user-bubble' : 'assistant-bubble'} ${message.isError ? 'error-bubble' : ''}`}>
                <div className="message-content">
                    {isUser ? (
                        <p>{message.content}</p>
                    ) : (
                        <ReactMarkdown>{message.content}</ReactMarkdown>
                    )}
                </div>

                <div className="message-meta">
                    <span className="message-time">{time}</span>
                    {!isUser && message.retrievedChunks > 0 && (
                        <span className="chunk-badge">
                            📄 {message.retrievedChunks} sources
                        </span>
                    )}
                    {!isUser && message.tokensUsed > 0 && (
                        <span className="token-badge">
                            ⚡ {message.tokensUsed} tokens
                        </span>
                    )}
                </div>

                {!isUser && message.sources && message.sources.length > 0 && (
                    <div className="sources-list">
                        {message.sources.map((src, i) => (
                            <span key={i} className="source-tag">
                                {src.title} ({(src.score * 100).toFixed(0)}%)
                            </span>
                        ))}
                    </div>
                )}
            </div>

            {isUser && <div className="message-avatar user-avatar">You</div>}
        </div>
    )
}

export default MessageBubble
