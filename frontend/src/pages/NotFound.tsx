import React from 'react';
import { Link } from 'react-router-dom';
import { PageContainer } from '../components/Layout';

const NotFound: React.FC = () => (
  <PageContainer className="text-center">
    <h1 className="font-head text-6xl mb-4">404</h1>
    <p className="text-muted mb-6">That page does not exist.</p>
    <Link to="/dashboard" className="btn-primary">Go to dashboard</Link>
  </PageContainer>
);

export default NotFound;
