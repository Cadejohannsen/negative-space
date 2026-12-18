import React from 'react';

interface ErrorMessageProps {
  message: string;
  onDismiss?: () => void;
  onRetry?: () => void;
}

const ErrorMessage: React.FC<ErrorMessageProps> = ({ message, onDismiss, onRetry }) => (
  <div className="bg-down/10 border border-down/30 rounded-card p-4 flex items-start justify-between gap-4" role="alert">
    <div className="flex items-start gap-2">
      <svg className="w-5 h-5 text-down mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20" aria-hidden>
        <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
      </svg>
      <p className="text-sm text-fg">{message}</p>
    </div>
    <div className="flex items-center gap-3 flex-shrink-0">
      {onRetry && (
        <button onClick={onRetry} className="text-sm font-medium text-down hover:underline">
          Retry
        </button>
      )}
      {onDismiss && (
        <button onClick={onDismiss} className="text-down hover:opacity-70" aria-label="Dismiss">
          ✕
        </button>
      )}
    </div>
  </div>
);

export default ErrorMessage;
