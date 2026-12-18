import React from 'react';
import { PageContainer, PageTitle } from '../components/Layout';
import { useReveal } from '../hooks';

const Contact: React.FC = () => {
  useReveal();
  return (
    <PageContainer>
      <PageTitle title="Contact us" subtitle="Have questions or feedback? We'd love to hear from you." />
      <div className="panel-card reveal max-w-xl space-y-4">
        <div>
          <h3 className="font-semibold mb-1">Email</h3>
          <a href="mailto:Cjohannsen@linfield.edu" className="text-muted hover:text-accent">Cjohannsen@linfield.edu</a>
        </div>
        <div>
          <h3 className="font-semibold mb-1">Phone</h3>
          <a href="tel:5419686362" className="text-muted hover:text-accent">5419686362</a>
        </div>
      </div>
    </PageContainer>
  );
};

export default Contact;
