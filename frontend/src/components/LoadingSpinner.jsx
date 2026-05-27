/**
 * @fileoverview LoadingSpinner — animated spinner shown while the recommendation
 * request is in progress. Displays "Calculando tus mejores opciones..." text.
 */

import React from 'react';
import './LoadingSpinner.css';

/**
 * LoadingSpinner component.
 *
 * Renders an accessible animated spinner with descriptive text.
 * Uses CSS animation defined in LoadingSpinner.css.
 *
 * @returns {JSX.Element}
 */
function LoadingSpinner() {
  return (
    <div className="loading-spinner" role="status" aria-live="polite" aria-label="Cargando">
      <div className="loading-spinner__animation" aria-hidden="true">
        <div className="loading-spinner__ring" />
        <div className="loading-spinner__ring" />
        <div className="loading-spinner__ring" />
        <div className="loading-spinner__ring" />
      </div>
      <p className="loading-spinner__text">Calculando tus mejores opciones...</p>
      <p className="loading-spinner__subtext">
        Estamos analizando tu perfil crediticio para encontrar las mejores alternativas.
      </p>
    </div>
  );
}

export default LoadingSpinner;
