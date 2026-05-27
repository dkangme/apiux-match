/**
 * @fileoverview React application entry point.
 * Mounts the root App component into the #root DOM element.
 */

import React from 'react';
import { createRoot } from 'react-dom/client';
import App from './App.jsx';
import './index.css';

const rootElement = document.getElementById('root');

if (!rootElement) {
  throw new Error(
    'Fatal: #root element not found in index.html. ' +
    'Ensure index.html contains <div id="root"></div>.'
  );
}

const root = createRoot(rootElement);

root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
