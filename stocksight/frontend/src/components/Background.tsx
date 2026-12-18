import React from 'react';
import { usePreferences } from '../context/PreferencesContext';

const SPACE_IMAGE = 'https://images.unsplash.com/photo-1451187580459-43490279c0fa?q=80&w=2072&auto=format&fit=crop';

/** Fixed page background chosen in Settings: space photo, accent gradient, or solid colour. */
const Background: React.FC = () => {
  const { prefs } = usePreferences();
  return (
    <>
      {prefs.background === 'space' && <img src={SPACE_IMAGE} alt="" aria-hidden className="bg-layer" />}
      <div className={`bg-overlay ${prefs.background}`} aria-hidden />
    </>
  );
};

export default Background;
