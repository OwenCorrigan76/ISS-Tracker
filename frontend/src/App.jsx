/**
 * Main App component.
 *
 * Root application component that wraps the ISS Tracker in an error boundary.
 * Imports global styles and initializes the application structure.
 *
 * @component
 * @returns {JSX.Element} Application root with error boundary
 *
 * @example
 * ReactDOM.createRoot(document.getElementById('root')).render(<App />)
 */

import './App.css';
import { ISSTracker } from './components/ISSTracker';
import { ErrorBoundary } from './components/ErrorBoundary';

function App() {
  return (
    <ErrorBoundary>
      <div className="app">
        <ISSTracker />
      </div>
    </ErrorBoundary>
  );
}

export default App;
