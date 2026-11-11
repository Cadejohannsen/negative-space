import React from 'react';

interface LoaderProps {
  size?: 'small' | 'medium' | 'large';
  message?: string;
}

const SIZES = { small: 'w-4 h-4 border-2', medium: 'w-8 h-8 border-4', large: 'w-12 h-12 border-4' };

const Loader: React.FC<LoaderProps> = ({ size = 'medium', message }) => (
  <div className="flex flex-col items-center justify-center p-4" role="status">
    <div className={`animate-spin rounded-full border-line/15 border-t-accent ${SIZES[size]}`} />
    {message && <p className="mt-3 text-sm text-muted">{message}</p>}
  </div>
);

export default Loader;
