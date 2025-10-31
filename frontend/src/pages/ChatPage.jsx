import { useState, useRef, useEffect } from 'react';
import { Send, User, Bot, Tag, Loader2, Sparkles, Zap, Trash2 } from 'lucide-react';
import { sendChatMessage } from '../services/api';

const CHAT_STORAGE_KEY = 'paypal_agent_chat_history';

const ChatPage = () => {
  // Load messages from localStorage on mount
  const loadMessages = () => {
    try {
      const saved = localStorage.getItem(CHAT_STORAGE_KEY);
      if (saved) {
        return JSON.parse(saved);
      }
    } catch (error) {
      console.error('Failed to load chat history:', error);
    }
    // Default welcome message
    return [
      {
        role: 'assistant',
        content: '👋 Hello! I\'m your intelligent PayPal Agent powered by LLM technology. I can help you with:\n\n✨ Invoices • Payments • Orders\n💳 Subscriptions • Disputes • Payouts\n📊 Transactions • Webhooks\n\nWhat would you like to do today?',
        metadata: null,
      }
    ];
  };

  const [messages, setMessages] = useState(loadMessages);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  // Save messages to localStorage whenever they change
  useEffect(() => {
    try {
      localStorage.setItem(CHAT_STORAGE_KEY, JSON.stringify(messages));
    } catch (error) {
      console.error('Failed to save chat history:', error);
    }
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage = input.trim();
    setInput('');
    
    // Add user message with animation class
    setMessages(prev => [...prev, { 
      role: 'user', 
      content: userMessage, 
      metadata: null,
      timestamp: new Date()
    }]);
    setIsLoading(true);

    try {
      const response = await sendChatMessage(userMessage);
      
      // Add assistant response
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: response.response,
        metadata: response.metadata,
        success: response.success,
        timestamp: new Date()
      }]);
    } catch (error) {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: `❌ Error: ${error.response?.data?.detail || error.message}`,
        metadata: null,
        success: false,
        timestamp: new Date()
      }]);
    } finally {
      setIsLoading(false);
      // Focus back on input
      inputRef.current?.focus();
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const clearChat = () => {
    const welcomeMessage = {
      role: 'assistant',
      content: '👋 Hello! I\'m your intelligent PayPal Agent powered by LLM technology. I can help you with:\n\n✨ Invoices • Payments • Orders\n💳 Subscriptions • Disputes • Payouts\n📊 Transactions • Webhooks\n\nWhat would you like to do today?',
      metadata: null,
    };
    setMessages([welcomeMessage]);
    localStorage.removeItem(CHAT_STORAGE_KEY);
  };

  const quickActions = [
    { label: 'Create Invoice', query: 'Create an invoice for $500 to client@example.com' },
    { label: 'Process Payment', query: 'Process a payment of $1000' },
    { label: 'List Tools', query: 'What invoice tools are available?' },
    { label: 'Check History', query: 'What did I do today?' },
  ];

  const categoryColors = {
    'Invoicing': 'bg-purple-500',
    'Payments': 'bg-green-500',
    'Orders': 'bg-blue-500',
    'Subscriptions': 'bg-pink-500',
    'Disputes': 'bg-red-500',
    'Payouts': 'bg-yellow-500',
    'Transaction Search': 'bg-indigo-500',
    'Webhooks': 'bg-orange-500',
  };

  return (
    <div className="h-screen flex flex-col bg-gradient-to-br from-gray-50 to-gray-100">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-4 shadow-sm">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-datazoic-500 to-datazoic-600 rounded-xl flex items-center justify-center shadow-lg">
              <Sparkles className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-gray-900">Chat Interface</h1>
              <p className="text-xs text-gray-500">
                Powered by AI • Real-time execution • Natural language
              </p>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <button
              onClick={clearChat}
              className="flex items-center gap-2 px-4 py-2 bg-red-500 hover:bg-red-600 text-white rounded-lg text-sm font-medium transition-all shadow-md hover:shadow-lg"
              title="Clear chat history"
            >
              <Trash2 className="w-4 h-4" />
              Clear Chat
            </button>
            <div className="flex items-center gap-2">
              <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
              <span className="text-sm text-gray-600 font-medium">Connected</span>
            </div>
          </div>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-6 py-6 space-y-4">
        {messages.map((message, idx) => (
          <div
            key={idx}
            className={`flex gap-3 animate-fadeIn ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            {message.role === 'assistant' && (
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-datazoic-500 to-datazoic-600 flex items-center justify-center flex-shrink-0 shadow-lg">
                <Bot className="w-6 h-6 text-white" />
              </div>
            )}

            <div className={`max-w-2xl ${message.role === 'user' ? 'order-first' : ''}`}>
              <div
                className={`rounded-2xl px-5 py-3 shadow-md transition-all hover:shadow-lg ${
                  message.role === 'user'
                    ? 'bg-gradient-to-r from-datazoic-500 to-datazoic-600 text-white'
                    : 'bg-white border-2 border-gray-200 text-gray-900'
                }`}
              >
                <p className="whitespace-pre-wrap leading-relaxed">{message.content}</p>
              </div>

              {/* Metadata Tags */}
              {message.metadata && (
                <div className="mt-2 space-y-2">
                  <div className="flex flex-wrap gap-2 animate-fadeIn">
                    {message.metadata.query_type && (
                      <span className="inline-flex items-center gap-1 px-3 py-1 bg-indigo-100 text-indigo-700 rounded-full text-xs font-bold shadow-sm">
                        {message.metadata.query_type.toUpperCase()}
                      </span>
                    )}
                    {message.metadata.category && (
                      <span className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-bold text-white shadow-md ${categoryColors[message.metadata.category] || 'bg-gray-500'}`}>
                        <Tag className="w-3 h-3" />
                        {message.metadata.category}
                      </span>
                    )}
                    {message.metadata.tools_used && message.metadata.tools_used.length > 0 && (
                      <>
                        {[...new Set(message.metadata.tools_used)].slice(0, 3).map((tool, i) => (
                          <span
                            key={i}
                            className="inline-flex items-center gap-1 px-3 py-1 bg-blue-100 text-blue-700 rounded-full text-xs font-medium shadow-sm"
                          >
                            <Zap className="w-3 h-3" />
                            {tool.replace('paypal_', '').replace(/_/g, ' ')}
                          </span>
                        ))}
                        {[...new Set(message.metadata.tools_used)].length > 3 && (
                          <span className="inline-flex items-center px-3 py-1 bg-gray-100 text-gray-600 rounded-full text-xs font-medium">
                            +{[...new Set(message.metadata.tools_used)].length - 3} more
                          </span>
                        )}
                      </>
                    )}
                    {message.metadata.steps_executed > 0 && (
                      <span className="inline-flex items-center px-3 py-1 bg-green-100 text-green-700 rounded-full text-xs font-medium">
                        {message.metadata.steps_executed} steps
                      </span>
                    )}
                  </div>
                  
                  {/* Workflow Path */}
                  {message.metadata.workflow_path && message.metadata.workflow_path.length > 0 && (
                    <div className="flex items-center gap-2 text-xs text-gray-600">
                      <span className="font-medium">Path:</span>
                      <div className="flex items-center gap-1">
                        {message.metadata.workflow_path.map((node, i) => (
                          <div key={i} className="flex items-center gap-1">
                            <span className="px-2 py-1 bg-gray-100 rounded text-gray-700 font-mono">
                              {node}
                            </span>
                            {i < message.metadata.workflow_path.length - 1 && (
                              <span className="text-gray-400">→</span>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>

            {message.role === 'user' && (
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-gray-300 to-gray-400 flex items-center justify-center flex-shrink-0 shadow-lg">
                <User className="w-6 h-6 text-white" />
              </div>
            )}
          </div>
        ))}

        {isLoading && (
          <div className="flex gap-3 animate-fadeIn">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-datazoic-500 to-datazoic-600 flex items-center justify-center shadow-lg">
              <Bot className="w-6 h-6 text-white" />
            </div>
            <div className="bg-white border-2 border-gray-200 rounded-2xl px-5 py-3 shadow-md">
              <Loader2 className="w-5 h-5 text-datazoic-600 animate-spin" />
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Quick Actions */}
      {messages.length <= 2 && !isLoading && (
        <div className="px-6 pb-4">
          <div className="max-w-4xl mx-auto">
            <p className="text-xs font-medium text-gray-600 mb-2">💡 Quick Actions:</p>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
              {quickActions.map((action, idx) => (
                <button
                  key={idx}
                  onClick={() => {
                    setInput(action.query);
                    inputRef.current?.focus();
                  }}
                  className="px-3 py-2 bg-white border-2 border-datazoic-200 rounded-lg text-xs font-medium text-datazoic-700 hover:bg-datazoic-50 hover:border-datazoic-400 transition-all shadow-sm hover:shadow-md"
                >
                  {action.label}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Input */}
      <div className="bg-white border-t-2 border-gray-200 px-6 py-4 shadow-lg">
        <div className="max-w-4xl mx-auto">
          <div className="flex gap-3 items-end">
            <div className="flex-1 relative">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="Ask me anything about invoices, payments, orders, subscriptions..."
                rows={1}
                className="w-full resize-none px-4 py-3 border-2 border-gray-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-datazoic-500 focus:border-transparent transition-all shadow-sm"
                style={{ minHeight: '50px', maxHeight: '150px' }}
              />
            </div>
            <button
              onClick={handleSend}
              disabled={!input.trim() || isLoading}
              className={`px-5 py-3 rounded-xl font-medium transition-all shadow-md hover:shadow-lg flex items-center gap-2 ${
                (!input.trim() || isLoading)
                  ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
                  : 'bg-gradient-to-r from-datazoic-500 to-datazoic-600 text-white hover:from-datazoic-600 hover:to-datazoic-700'
              }`}
            >
              <Send className="w-5 h-5" />
              <span className="hidden sm:inline">Send</span>
            </button>
          </div>
          <p className="text-xs text-gray-500 mt-2 flex items-center gap-2">
            <Sparkles className="w-3 h-3" />
            Tip: Ask about your history, create items, or inquire about available tools
          </p>
        </div>
      </div>
    </div>
  );
};

export default ChatPage;
