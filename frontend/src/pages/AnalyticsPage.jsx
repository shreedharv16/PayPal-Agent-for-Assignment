import { useQuery } from '@tanstack/react-query';
import { PieChart, Pie, Cell, ResponsiveContainer, Legend, Tooltip, BarChart, Bar, XAxis, YAxis, CartesianGrid } from 'recharts';
import { getAnalytics } from '../services/api';
import { Package, Layers, Zap, Database, Bot, TrendingUp, CheckCircle2 } from 'lucide-react';

const AnalyticsPage = () => {
  const { data: analytics, isLoading, error } = useQuery({
    queryKey: ['analytics'],
    queryFn: getAnalytics,
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-datazoic-600 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-gray-600 font-medium">Loading analytics...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="text-center">
          <p className="text-red-600 font-medium mb-2">Error loading analytics</p>
          <p className="text-gray-500 text-sm">{error.message}</p>
          <button 
            onClick={() => window.location.reload()} 
            className="mt-4 btn-primary"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  const COLORS = ['#0ea5e9', '#8b5cf6', '#22c55e', '#f59e0b', '#ef4444', '#ec4899', '#6366f1', '#f97316'];

  const stats = [
    {
      label: 'Total Tools',
      value: analytics?.total_tools || 0,
      icon: Package,
      color: 'text-blue-600',
      bgColor: 'bg-gradient-to-br from-blue-50 to-blue-100',
      borderColor: 'border-blue-300',
    },
    {
      label: 'Categories',
      value: analytics?.total_categories || 0,
      icon: Layers,
      color: 'text-purple-600',
      bgColor: 'bg-gradient-to-br from-purple-50 to-purple-100',
      borderColor: 'border-purple-300',
    },
    {
      label: 'LLM Provider',
      value: analytics?.system_info?.llm_provider || 'N/A',
      icon: Bot,
      color: 'text-green-600',
      bgColor: 'bg-gradient-to-br from-green-50 to-green-100',
      borderColor: 'border-green-300',
    },
    {
      label: 'Vector Dimension',
      value: analytics?.system_info?.vector_dimension || 0,
      icon: Zap,
      color: 'text-orange-600',
      bgColor: 'bg-gradient-to-br from-orange-50 to-orange-100',
      borderColor: 'border-orange-300',
    },
  ];

  const features = [
    { name: 'Hierarchical Routing', enabled: analytics?.system_info?.hierarchical_routing, icon: TrendingUp },
    { name: 'Memory Management', enabled: analytics?.system_info?.memory_enabled, icon: Database },
    { name: 'Multi-step Workflows', enabled: true, icon: Layers },
    { name: 'LLM-based Classification', enabled: true, icon: Bot },
    { name: 'PayPal API Integration', enabled: true, icon: CheckCircle2 },
    { name: 'Real-time Execution', enabled: true, icon: Zap },
  ];

  return (
    <div className="h-screen overflow-y-auto bg-gradient-to-br from-gray-50 to-gray-100">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-6 shadow-sm">
        <div className="flex items-center gap-3 mb-2">
          <div className="w-12 h-12 bg-gradient-to-br from-datazoic-500 to-datazoic-600 rounded-xl flex items-center justify-center shadow-lg">
            <TrendingUp className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Analytics Dashboard</h1>
            <p className="text-sm text-gray-500 mt-1">
              System overview, statistics, and performance metrics
            </p>
          </div>
        </div>
      </div>

      <div className="px-6 py-6 space-y-6">
        {/* Stats Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
          {stats.map((stat, idx) => {
            const Icon = stat.icon;
            return (
              <div 
                key={idx} 
                className={`${stat.bgColor} rounded-xl shadow-lg hover:shadow-2xl transition-all duration-300 border-2 ${stat.borderColor} transform hover:scale-105`}
              >
                <div className="p-6">
                  <div className="flex items-center justify-between mb-4">
                    <div className={`w-14 h-14 bg-white rounded-xl flex items-center justify-center shadow-md`}>
                      <Icon className={`w-7 h-7 ${stat.color}`} />
                    </div>
                  </div>
                  <p className="text-3xl font-bold text-gray-900 mb-1">{stat.value}</p>
                  <p className="text-sm font-medium text-gray-700">{stat.label}</p>
                </div>
              </div>
            );
          })}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Category Distribution Pie Chart */}
          <div className="bg-white rounded-xl shadow-lg p-6 border-2 border-gray-200">
            <h2 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
              <Layers className="w-5 h-5 text-datazoic-600" />
              Tool Distribution by Category
            </h2>
            {analytics?.category_distribution && analytics.category_distribution.length > 0 ? (
              <ResponsiveContainer width="100%" height={320}>
                <PieChart>
                  <Pie
                    data={analytics.category_distribution}
                    cx="50%"
                    cy="50%"
                    labelLine={false}
                    label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                    outerRadius={110}
                    fill="#8884d8"
                    dataKey="value"
                  >
                    {analytics.category_distribution.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex items-center justify-center h-80 text-gray-500">
                No data available
              </div>
            )}
          </div>

          {/* Category Bar Chart */}
          <div className="bg-white rounded-xl shadow-lg p-6 border-2 border-gray-200">
            <h2 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
              <TrendingUp className="w-5 h-5 text-datazoic-600" />
              Tools per Category
            </h2>
            {analytics?.category_distribution && analytics.category_distribution.length > 0 ? (
              <ResponsiveContainer width="100%" height={320}>
                <BarChart data={analytics.category_distribution}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="name" angle={-45} textAnchor="end" height={100} />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="value" fill="#0ea5e9" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex items-center justify-center h-80 text-gray-500">
                No data available
              </div>
            )}
          </div>
        </div>

        {/* System Features */}
        <div className="bg-white rounded-xl shadow-lg p-6 border-2 border-gray-200">
          <h2 className="text-xl font-bold text-gray-900 mb-6 flex items-center gap-2">
            <CheckCircle2 className="w-5 h-5 text-datazoic-600" />
            System Features
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {features.map((feature, idx) => {
              const Icon = feature.icon;
              return (
                <div 
                  key={idx} 
                  className={`flex items-center gap-3 p-4 rounded-xl border-2 transition-all ${
                    feature.enabled
                      ? 'bg-gradient-to-br from-green-50 to-green-100 border-green-300 shadow-md'
                      : 'bg-gray-50 border-gray-200'
                  }`}
                >
                  <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
                    feature.enabled ? 'bg-green-500' : 'bg-gray-400'
                  }`}>
                    <Icon className="w-5 h-5 text-white" />
                  </div>
                  <div className="flex-1">
                    <p className="font-medium text-gray-900 text-sm">{feature.name}</p>
                    <p className={`text-xs font-bold ${feature.enabled ? 'text-green-700' : 'text-gray-500'}`}>
                      {feature.enabled ? '✓ Enabled' : '✗ Disabled'}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Scalability Information */}
        <div className="bg-gradient-to-br from-datazoic-500 to-datazoic-700 rounded-xl shadow-xl p-8 text-white border-2 border-datazoic-600">
          <div className="flex items-start gap-6">
            <div className="w-16 h-16 bg-white rounded-xl flex items-center justify-center flex-shrink-0 shadow-lg">
              <Zap className="w-8 h-8 text-datazoic-600" />
            </div>
            <div className="flex-1">
              <h3 className="text-2xl font-bold mb-3 flex items-center gap-2">
                Scalable Architecture
              </h3>
              <p className="text-white/90 mb-6 leading-relaxed">
                This system is designed to scale from 40 tools to <span className="font-bold text-yellow-300">thousands</span> without performance degradation.
                The hierarchical routing, LLM-based classification, and semantic tool search enable efficient
                handling of large tool inventories.
              </p>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="bg-white/10 backdrop-blur-sm rounded-xl p-4 border border-white/20">
                  <p className="text-sm font-bold mb-1">Hierarchical Routing</p>
                  <p className="text-xs text-white/80">Category → Tool selection reduces search space</p>
                </div>
                <div className="bg-white/10 backdrop-blur-sm rounded-xl p-4 border border-white/20">
                  <p className="text-sm font-bold mb-1">Semantic Search</p>
                  <p className="text-xs text-white/80">Vector-based tool matching with Qdrant</p>
                </div>
                <div className="bg-white/10 backdrop-blur-sm rounded-xl p-4 border border-white/20">
                  <p className="text-sm font-bold mb-1">LLM Planning</p>
                  <p className="text-xs text-white/80">DSPy-optimized multi-step workflows</p>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* System Info Table */}
        <div className="bg-white rounded-xl shadow-lg p-6 border-2 border-gray-200">
          <h2 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
            <Database className="w-5 h-5 text-datazoic-600" />
            System Configuration
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b-2 border-gray-200">
                  <th className="py-3 text-left text-sm font-bold text-gray-700">Setting</th>
                  <th className="py-3 text-right text-sm font-bold text-gray-700">Value</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                <tr className="hover:bg-gray-50 transition-colors">
                  <td className="py-4 text-sm font-medium text-gray-700">LLM Provider</td>
                  <td className="py-4 text-sm text-gray-900 text-right font-mono">
                    {analytics?.system_info?.llm_provider || 'N/A'}
                  </td>
                </tr>
                <tr className="hover:bg-gray-50 transition-colors">
                  <td className="py-4 text-sm font-medium text-gray-700">Vector Dimension</td>
                  <td className="py-4 text-sm text-gray-900 text-right font-mono">
                    {analytics?.system_info?.vector_dimension || 'N/A'}
                  </td>
                </tr>
                <tr className="hover:bg-gray-50 transition-colors">
                  <td className="py-4 text-sm font-medium text-gray-700">Qdrant URL</td>
                  <td className="py-4 text-sm text-gray-900 text-right font-mono">
                    {analytics?.system_info?.qdrant_url || 'N/A'}
                  </td>
                </tr>
                <tr className="hover:bg-gray-50 transition-colors">
                  <td className="py-4 text-sm font-medium text-gray-700">Total Categories</td>
                  <td className="py-4 text-sm text-gray-900 text-right font-mono">
                    {analytics?.total_categories || 0}
                  </td>
                </tr>
                <tr className="hover:bg-gray-50 transition-colors">
                  <td className="py-4 text-sm font-medium text-gray-700">Total Tools</td>
                  <td className="py-4 text-sm text-gray-900 text-right font-mono">
                    {analytics?.total_tools || 0}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AnalyticsPage;
