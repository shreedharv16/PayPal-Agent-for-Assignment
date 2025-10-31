# Datazoic - Intelligent Agent Platform UI

A modern, professional React interface for the PayPal Agent system built with Vite, Tailwind CSS, and React Router.

## Features

- 💬 **Chat Interface** - Natural language interaction with the PayPal Agent
- 🔧 **Tools Registry** - Browse and explore all 40 registered PayPal API tools
- 📊 **Workflow Visualizer** - Interactive LangGraph workflow diagram
- 📈 **Analytics Dashboard** - System statistics and performance metrics
- 🎨 **Modern UI** - Clean, professional design with Tailwind CSS
- ⚡ **Fast** - Built with Vite for lightning-fast development

## Prerequisites

- Node.js 18+ (with npm)
- FastAPI backend running on `http://localhost:8001`

## Installation

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install
```

## Development

```bash
# Start development server (runs on http://localhost:5173)
npm run dev
```

The app will automatically open in your browser at `http://localhost:5173`.

## Building for Production

```bash
# Build for production
npm run build

# Preview production build
npm run preview
```

## Project Structure

```
frontend/
├── src/
│   ├── components/        # Reusable UI components
│   │   └── Layout.jsx    # Main layout with sidebar
│   ├── pages/            # Page components
│   │   ├── ChatPage.jsx      # Chat interface
│   │   ├── ToolsPage.jsx     # Tools registry browser
│   │   ├── WorkflowPage.jsx  # Workflow visualizer
│   │   └── AnalyticsPage.jsx # Analytics dashboard
│   ├── services/         # API integration
│   │   └── api.js       # Backend API client
│   ├── App.jsx          # Main app component with routing
│   ├── main.jsx         # Entry point
│   └── index.css        # Global styles
├── index.html
├── package.json
└── vite.config.js
```

## API Integration

The frontend communicates with the FastAPI backend via:

- **POST /api/v1/chat** - Send chat messages
- **GET /api/v1/tools** - Get all tools
- **GET /api/v1/tools/categories** - Get tool categories
- **GET /api/v1/workflow/graph** - Get workflow structure
- **GET /api/v1/analytics** - Get system analytics

## Technologies Used

- **React 18** - UI framework
- **Vite** - Build tool
- **Tailwind CSS** - Styling
- **React Router** - Navigation
- **TanStack Query** - Data fetching
- **React Flow** - Workflow visualization
- **Recharts** - Analytics charts
- **Axios** - HTTP client
- **Lucide React** - Icons

## Development Tips

1. **Hot Reload**: Changes to `.jsx` files are reflected instantly
2. **Tailwind**: Use utility classes for styling
3. **API Proxy**: Vite proxies `/api/*` requests to `localhost:8001`
4. **Icons**: Use Lucide React for consistent iconography

## Customization

### Changing Colors

Edit `tailwind.config.js` to customize the Datazoic brand colors:

```js
colors: {
  'datazoic': {
    500: '#0ea5e9', // Primary color
    600: '#0284c7', // Hover color
    // ...
  },
}
```

### Adding New Pages

1. Create page in `src/pages/NewPage.jsx`
2. Add route in `src/App.jsx`
3. Add navigation link in `src/components/Layout.jsx`

## Troubleshooting

**Backend not connecting?**
- Ensure FastAPI is running on port 8001
- Check CORS is enabled in FastAPI
- Verify proxy settings in `vite.config.js`

**Build errors?**
- Delete `node_modules` and run `npm install`
- Clear Vite cache: `npm run dev --force`

## License

Part of the Datazoic Intelligent Agent Platform

