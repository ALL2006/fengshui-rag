import React, { useState, useRef, useEffect } from 'react'
import { Input, Button, message, Spin, Tag } from 'antd'
import { SendOutlined, StopOutlined } from '@ant-design/icons'
import MessageList from './MessageList'
import SourceDisplay from './SourceDisplay'
import { useChatStore } from '../stores/chatStore'
import './ChatInterface.css'

const { TextArea } = Input

const ChatInterface: React.FC = () => {
  const [inputValue, setInputValue] = useState('')
  const [isStreaming, setIsStreaming] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const controllerRef = useRef<AbortController | null>(null)

  const { messages, sources, isLoading, addMessage, setSources, setLoading } = useChatStore()

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const handleSend = async () => {
    if (!inputValue.trim() || isStreaming) return

    const question = inputValue.trim()
    setInputValue('')
    setLoading(true)
    setIsStreaming(true)

    // Add user message
    addMessage({ role: 'user', content: question })

    // Create AbortController for streaming
    controllerRef.current = new AbortController()

    try {
      const response = await fetch('/api/chat/ask/stream', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          question,
          history: messages.map(msg => ({
            role: msg.role,
            content: msg.content
          }))
        }),
        signal: controllerRef.current.signal,
      })

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      const reader = response.body?.getReader()
      const decoder = new TextDecoder()
      let assistantMessage = ''

      if (reader) {
        while (true) {
          const { done, value } = await reader.read()
          if (done) break

          const chunk = decoder.decode(value)
          const lines = chunk.split('\n')

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              const data = line.slice(6)

              if (data === '[DONE]') {
                setIsStreaming(false)
                setLoading(false)
                return
              }

              try {
                const parsed = JSON.parse(data)

                if (parsed.type === 'content' && parsed.content) {
                  assistantMessage += parsed.content
                  // Update the assistant message
                  const lastMessageIndex = messages.length
                  if (messages[lastMessageIndex - 1]?.role === 'assistant') {
                    // Update existing message
                    messages[lastMessageIndex - 1] = { role: 'assistant', content: assistantMessage }
                  } else {
                    // Add new message
                    addMessage({ role: 'assistant', content: assistantMessage })
                  }
                } else if (parsed.type === 'sources' && parsed.sources) {
                  setSources(parsed.sources)
                } else if (parsed.type === 'error') {
                  message.error(parsed.content || '生成回答时出错')
                }
              } catch (e) {
                console.error('Error parsing chunk:', e)
              }
            }
          }
        }
      }
    } catch (error: any) {
      if (error.name !== 'AbortError') {
        console.error('Error:', error)
        message.error('发送消息失败，请重试')
      }
    } finally {
      setIsStreaming(false)
      setLoading(false)
      controllerRef.current = null
    }
  }

  const handleStop = () => {
    if (controllerRef.current) {
      controllerRef.current.abort()
      setIsStreaming(false)
      setLoading(false)
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="chat-interface">
      <div className="chat-messages">
        <MessageList messages={messages} />
        {isLoading && !isStreaming && (
          <div style={{ textAlign: 'center', padding: 20 }}>
            <Spin size="large" />
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {sources.length > 0 && (
        <SourceDisplay sources={sources} />
      )}

      <div className="chat-input">
        <TextArea
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="请输入您的风水问题..."
          autoSize={{ minRows: 1, maxRows: 4 }}
          disabled={isLoading}
        />
        <div className="chat-input-actions">
          {isStreaming ? (
            <Button
              type="primary"
              icon={<StopOutlined />}
              onClick={handleStop}
              danger
            >
              停止生成
            </Button>
          ) : (
            <Button
              type="primary"
              icon={<SendOutlined />}
              onClick={handleSend}
              disabled={!inputValue.trim() || isLoading}
            >
              发送
            </Button>
          )}
        </div>
      </div>
    </div>
  )
}

export default ChatInterface