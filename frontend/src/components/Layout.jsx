import { Link, useLocation } from 'react-router-dom';
import { MessageSquare, Wrench, Workflow, BarChart3, Sparkles } from 'lucide-react';

const Layout = ({ children }) => {
  const location = useLocation();
  
  const navigation = [
    { name: 'Chat', path: '/', icon: MessageSquare },
    { name: 'Tools Registry', path: '/tools', icon: Wrench },
    { name: 'Workflow', path: '/workflow', icon: Workflow },
    { name: 'Analytics', path: '/analytics', icon: BarChart3 },
  ];

  const isActive = (path) => location.pathname === path;

  return (
    <div className="min-h-screen flex bg-gray-50">
      {/* Sidebar */}
      <aside className="w-64 bg-white border-r border-gray-200 flex flex-col">
        {/* Logo */}
        <div className="p-6 border-b border-gray-200">
          <div className="flex items-center gap-2">
            <div className="w-10 h-10 bg-gradient-to-br from-datazoic-500 to-datazoic-700 rounded-lg flex items-center justify-center">
              <Sparkles className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-gray-900">Datazoic</h1>
              <p className="text-xs text-gray-500">Intelligent Agent Platform</p>
            </div>
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 p-4 space-y-1">
          {navigation.map((item) => {
            const Icon = item.icon;
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`
                  flex items-center gap-3 px-4 py-3 rounded-lg transition-all
                  ${isActive(item.path)
                    ? 'bg-datazoic-50 text-datazoic-700 font-medium'
                    : 'text-gray-600 hover:bg-gray-50'
                  }
                `}
              >
                <Icon className="w-5 h-5" />
                <span>{item.name}</span>
              </Link>
            );
          })}
        </nav>

        {/* Footer Info */}
        <div className="p-4 border-t border-gray-200 text-xs text-gray-500">
          <div className="bg-gray-50 rounded-lg p-3 space-y-1">
            <div className="font-medium text-gray-700">System Status</div>
            <div className="flex items-center justify-between">
              <span>Tools</span>
              <span className="text-green-600 font-medium">40 Active</span>
            </div>
            <div className="flex items-center justify-between">
              <span>Categories</span>
              <span className="text-datazoic-600 font-medium">8</span>
            </div>
            <div className="flex items-center gap-1">
              <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
              <span className="text-gray-600">Connected</span>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 overflow-auto">
        {children}
      </main>
    </div>
  );
};

export default Layout;

