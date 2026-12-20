import React, { useState } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App.jsx';
import SplashScreen from './SplashScreen.jsx';
import './index.css';

function Root() {
  const [splash, setSplash] = useState(true);
  return (
    <>
      {/* The app loads behind the start screen but can't be focused or clicked yet */}
      <div inert={splash}>
        <App />
      </div>
      {splash && <SplashScreen onStart={() => setSplash(false)} />}
    </>
  );
}

createRoot(document.getElementById('root')).render(<Root />);
