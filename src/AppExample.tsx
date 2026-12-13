import React from 'react';
import { EligibilityContainer } from './components/eligibility';

export const AppExample: React.FC = () => {
  return (
    <div className="app-root">
      {/* Standalone Eligibility Tab Component without user authentication */}
      <EligibilityContainer />
    </div>
  );
};

export default AppExample;
