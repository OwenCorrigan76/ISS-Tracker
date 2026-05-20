/**
 * Error boundary component to catch and display runtime errors.
 *
 * React error boundary that catches JavaScript errors anywhere in the child
 * component tree, logs the error, and displays a fallback UI instead of crashing
 * the entire application.
 *
 * Features:
 * - Catches errors in child components during rendering, lifecycle methods, and constructors
 * - Displays user-friendly error message with reload option
 * - Shows detailed error stack in development mode
 * - Does NOT catch errors in: event handlers, async code, SSR, errors in error boundary itself
 *
 * @component
 * @param {Object} props
 * @param {React.ReactNode} props.children - Child components to protect
 * @returns {JSX.Element} Children or error fallback UI
 *
 * @example
 * <ErrorBoundary>
 *   <App />
 * </ErrorBoundary>
 */

import { Component } from 'react';

export class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null, errorInfo: null };
  }

  /**
   * Update state when an error is caught.
   *
   * @param {Error} error - The error that was thrown
   * @returns {Object} New state with hasError flag
   */
  static getDerivedStateFromError(error) {
    // Update state so the next render will show the fallback UI
    return { hasError: true };
  }

  /**
   * Log error details when caught.
   *
   * @param {Error} error - The error that was thrown
   * @param {Object} errorInfo - React error info with component stack
   */
  componentDidCatch(error, errorInfo) {
    // Log error details
    console.error('Error boundary caught an error:', error, errorInfo);
    this.setState({
      error: error,
      errorInfo: errorInfo
    });
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="error-boundary">
          <div className="error-container">
            <h1 className="error-title">
              <span className="error-icon">⚠️</span>
              Something went wrong
            </h1>
            <p className="error-message">
              The application encountered an unexpected error.
            </p>
            <button
              className="error-button"
              onClick={() => window.location.reload()}
            >
              Reload Page
            </button>
            {process.env.NODE_ENV === 'development' && this.state.error && (
              <details className="error-details">
                <summary>Error Details (Development Only)</summary>
                <pre className="error-stack">
                  {this.state.error.toString()}
                  {'\n'}
                  {this.state.errorInfo?.componentStack}
                </pre>
              </details>
            )}
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
