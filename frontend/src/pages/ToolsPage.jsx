import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { getAllTools } from '../services/api';
import { Search, ChevronDown, ChevronUp, Tag, Code, Zap } from 'lucide-react';

const ToolsPage = () => {
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [expandedTool, setExpandedTool] = useState(null);

  const { data: toolsData, isLoading, error } = useQuery({
    queryKey: ['tools'],
    queryFn: getAllTools,
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-datazoic-600 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-gray-600 font-medium">Loading tools...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="text-center">
          <p className="text-red-600 font-medium mb-2">Error loading tools</p>
          <p className="text-gray-500 text-sm">{error.message}</p>
        </div>
      </div>
    );
  }

  const tools = toolsData?.tools || [];
  const categories = ['All', ...(toolsData?.categories || [])];

  // Filter tools
  const filteredTools = tools.filter(tool => {
    const matchesSearch =
      tool.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      tool.description.toLowerCase().includes(searchTerm.toLowerCase()) ||
      tool.tool_id.toLowerCase().includes(searchTerm.toLowerCase());
    
    const matchesCategory = selectedCategory === 'All' || tool.category === selectedCategory;
    
    return matchesSearch && matchesCategory;
  });

  const categoryColors = {
    'Orders': { bg: 'bg-blue-100', text: 'text-blue-700', border: 'border-blue-300', gradient: 'from-blue-50 to-blue-100' },
    'Payments': { bg: 'bg-green-100', text: 'text-green-700', border: 'border-green-300', gradient: 'from-green-50 to-green-100' },
    'Invoicing': { bg: 'bg-purple-100', text: 'text-purple-700', border: 'border-purple-300', gradient: 'from-purple-50 to-purple-100' },
    'Subscriptions': { bg: 'bg-pink-100', text: 'text-pink-700', border: 'border-pink-300', gradient: 'from-pink-50 to-pink-100' },
    'Disputes': { bg: 'bg-red-100', text: 'text-red-700', border: 'border-red-300', gradient: 'from-red-50 to-red-100' },
    'Payouts': { bg: 'bg-yellow-100', text: 'text-yellow-700', border: 'border-yellow-300', gradient: 'from-yellow-50 to-yellow-100' },
    'Transaction Search': { bg: 'bg-indigo-100', text: 'text-indigo-700', border: 'border-indigo-300', gradient: 'from-indigo-50 to-indigo-100' },
    'Webhooks': { bg: 'bg-orange-100', text: 'text-orange-700', border: 'border-orange-300', gradient: 'from-orange-50 to-orange-100' },
  };

  const getMethodColor = (method) => {
    const colors = {
      'GET': 'bg-blue-500 text-white',
      'POST': 'bg-green-500 text-white',
      'PUT': 'bg-yellow-500 text-white',
      'DELETE': 'bg-red-500 text-white',
      'PATCH': 'bg-purple-500 text-white',
    };
    return colors[method] || 'bg-gray-500 text-white';
  };

  return (
    <div className="h-screen flex flex-col bg-gradient-to-br from-gray-50 to-gray-100">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-6 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 flex items-center gap-3">
              <Zap className="w-8 h-8 text-datazoic-600" />
              Tools Registry
            </h1>
            <p className="text-sm text-gray-500 mt-2">
              Browse and explore all <span className="font-bold text-datazoic-600">{tools.length}</span> available PayPal API tools across <span className="font-bold text-datazoic-600">{categories.length - 1}</span> categories
            </p>
          </div>

          {/* Stats Pills */}
          <div className="flex gap-3">
            <div className="bg-gradient-to-r from-datazoic-500 to-datazoic-600 text-white px-4 py-2 rounded-full text-sm font-medium shadow-md">
              {filteredTools.length} {filteredTools.length === 1 ? 'Tool' : 'Tools'}
            </div>
            <div className="bg-gradient-to-r from-purple-500 to-purple-600 text-white px-4 py-2 rounded-full text-sm font-medium shadow-md">
              {selectedCategory === 'All' ? 'All Categories' : selectedCategory}
            </div>
          </div>
        </div>

        {/* Search and Filter */}
        <div className="flex gap-4">
          <div className="flex-1 relative">
            <Search className="absolute left-4 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
            <input
              type="text"
              placeholder="Search tools by name, description, or ID..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-12 pr-4 py-3 border-2 border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-datazoic-500 focus:border-transparent transition-all"
            />
          </div>

          <select
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
            className="px-6 py-3 border-2 border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-datazoic-500 focus:border-transparent bg-white font-medium transition-all"
          >
            {categories.map(cat => (
              <option key={cat} value={cat}>{cat}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Tools Grid */}
      <div className="flex-1 overflow-y-auto px-6 py-6">
        {filteredTools.length === 0 ? (
          <div className="text-center py-20">
            <div className="w-20 h-20 bg-gray-200 rounded-full flex items-center justify-center mx-auto mb-4">
              <Search className="w-10 h-10 text-gray-400" />
            </div>
            <p className="text-gray-600 text-lg font-medium">No tools found</p>
            <p className="text-gray-500 text-sm mt-2">Try adjusting your search or filter</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
            {filteredTools.map(tool => {
              const colors = categoryColors[tool.category] || categoryColors['Orders'];
              return (
                <div
                  key={tool.tool_id}
                  className={`bg-gradient-to-br ${colors.gradient} rounded-xl shadow-md hover:shadow-2xl transition-all duration-300 cursor-pointer border-2 ${colors.border} transform hover:scale-105`}
                  onClick={() => setExpandedTool(expandedTool === tool.tool_id ? null : tool.tool_id)}
                >
                  <div className="p-5">
                    {/* Tool Header */}
                    <div className="flex items-start justify-between mb-3">
                      <div className="flex-1">
                        <h3 className="font-bold text-gray-900 text-lg mb-1">{tool.name}</h3>
                        <code className="text-xs text-gray-600 bg-white/50 px-2 py-1 rounded font-mono">{tool.tool_id}</code>
                      </div>
                      <div className="flex-shrink-0 ml-2">
                        {expandedTool === tool.tool_id ? (
                          <ChevronUp className="w-5 h-5 text-gray-600" />
                        ) : (
                          <ChevronDown className="w-5 h-5 text-gray-600" />
                        )}
                      </div>
                    </div>

                    {/* Category Badge & Method */}
                    <div className="flex items-center gap-2 mb-3 flex-wrap">
                      <span className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-bold ${colors.bg} ${colors.text} shadow-sm`}>
                        <Tag className="w-3 h-3" />
                        {tool.category}
                      </span>
                      <span className={`inline-flex px-3 py-1 rounded-full text-xs font-bold ${getMethodColor(tool.http_method)} shadow-sm`}>
                        {tool.http_method}
                      </span>
                    </div>

                    {/* Description */}
                    <p className="text-sm text-gray-700 mb-4 leading-relaxed">{tool.description}</p>

                    {/* Expanded Details */}
                    {expandedTool === tool.tool_id && (
                      <div className="mt-4 pt-4 border-t-2 border-white/50 space-y-4 animate-fadeIn">
                        {/* Endpoint */}
                        <div>
                          <div className="flex items-center gap-1 text-xs font-bold text-gray-700 mb-2">
                            <Code className="w-4 h-4" />
                            Endpoint
                          </div>
                          <code className="text-xs bg-white px-3 py-2 rounded-lg block font-mono text-gray-800 shadow-sm">
                            {tool.http_method} {tool.endpoint}
                          </code>
                        </div>

                        {/* Parameters */}
                        {tool.parameters && tool.parameters.length > 0 && (
                          <div>
                            <div className="text-xs font-bold text-gray-700 mb-2">Parameters ({tool.parameters.length})</div>
                            <div className="space-y-2 max-h-60 overflow-y-auto">
                              {tool.parameters.map((param, idx) => (
                                <div key={idx} className="text-xs bg-white p-3 rounded-lg shadow-sm">
                                  <div className="flex items-center justify-between mb-1">
                                    <span className="font-mono font-bold text-gray-900">{param.name}</span>
                                    <span className={`px-2 py-0.5 rounded-full text-xs font-bold ${param.required ? 'bg-red-500 text-white' : 'bg-gray-300 text-gray-700'}`}>
                                      {param.required ? 'Required' : 'Optional'}
                                    </span>
                                  </div>
                                  <p className="text-gray-600 mb-1">{param.description}</p>
                                  {param.example && (
                                    <p className="text-gray-500 mt-1">
                                      <span className="font-medium">Example:</span> <code className="bg-gray-100 px-1">{JSON.stringify(param.example)}</code>
                                    </p>
                                  )}
                                </div>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Example Queries */}
                        {tool.examples && tool.examples.length > 0 && (
                          <div>
                            <div className="text-xs font-bold text-gray-700 mb-2">Example Queries</div>
                            <ul className="space-y-1">
                              {tool.examples.map((example, idx) => (
                                <li key={idx} className="text-xs text-gray-700 pl-4 border-l-2 border-datazoic-400 bg-white/50 p-2 rounded italic">
                                  "{example}"
                                </li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};

export default ToolsPage;
