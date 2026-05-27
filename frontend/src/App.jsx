/**
 * @fileoverview Root application component.
 * Defines the overall layout and renders the single-page recommendation flow.
 * No router is needed for this MVP — the entire app is a single page.
 */

import React from 'react';

/**
 * Root App component.
 * Renders the application shell with header, main content area, and footer.
 * The RecommendationPage is loaded lazily to keep the initial bundle small.
 *
 * @returns {JSX.Element}
 */
const RecommendationPage = React.lazy(() => import('./pages/RecommendationPage.jsx'));

function App() {
  return (
    <div className="app">
      <header className="app-header">
        <div className="app-header__inner">
          <div className="app-header__brand">
            <span className="app-header__logo" aria-hidden="true">🏦</span>
            <span className="app-header__title">Apiux Match</span>
          </div>
          <p className="app-header__tagline">
            Encuentra el crédito ideal para ti
          </p>
        </div>
      </header>

      <main className="app-main">
        <React.Suspense
          fallback={
            <div className="app-loading" role="status" aria-live="polite">
              <div className="app-loading__spinner" aria-hidden="true" />
              <p className="app-loading__text">Cargando...</p>
            </div>
          }
        >
          <RecommendationPage />
        </React.Suspense>
      </main>

      <footer className="app-footer">
        <div className="app-footer__inner">
          <p className="app-footer__text">
            © {new Date().getFullYear()} Apiux Bank. Todos los derechos reservados.
          </p>
          <p className="app-footer__legal">
            Información sujeta a evaluación crediticia. Cumplimiento Ley 19.628 y normativas CMF.
          </p>
        </div>
      </footer>
    </div>
  );
}

export default App;
