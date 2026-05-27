/**
 * @fileoverview RecommendationList — renders a list of RecommendationCard components.
 * Maps the recomendaciones array to individual cards and displays a greeting header.
 */

import React from 'react';
import RecommendationCard from './RecommendationCard.jsx';
import './RecommendationList.css';

/**
 * RecommendationList component.
 *
 * @param {{
 *   recomendaciones: import('../types/index.js').ProductoRecomendado[],
 *   nombreCliente: string
 * }} props
 * @returns {JSX.Element}
 */
function RecommendationList({ recomendaciones, nombreCliente }) {
  if (!recomendaciones || recomendaciones.length === 0) {
    return (
      <div className="recommendation-list recommendation-list--empty">
        <p className="recommendation-list__empty-message">
          No se encontraron productos recomendados para tu perfil en este momento.
        </p>
      </div>
    );
  }

  return (
    <section className="recommendation-list" aria-label="Productos recomendados">
      <div className="recommendation-list__header">
        <h2 className="recommendation-list__greeting">
          Hola, <strong>{nombreCliente}</strong>
        </h2>
        <p className="recommendation-list__subtitle">
          Encontramos{' '}
          <strong>{recomendaciones.length}</strong>{' '}
          {recomendaciones.length === 1 ? 'producto' : 'productos'} ideales para tu perfil:
        </p>
      </div>

      <div className="recommendation-list__cards">
        {recomendaciones.map((recomendacion, index) => (
          <div key={recomendacion.producto.id || index} className="recommendation-list__card-wrapper">
            {index === 0 && (
              <div className="recommendation-list__badge recommendation-list__badge--top">
                ⭐ Mejor opción
              </div>
            )}
            <RecommendationCard recomendacion={recomendacion} />
          </div>
        ))}
      </div>

      <p className="recommendation-list__disclaimer">
        Las condiciones mostradas son estimadas y están sujetas a evaluación crediticia final.
        Información conforme a normativas CMF.
      </p>
    </section>
  );
}

export default RecommendationList;
