/**
 * @fileoverview RecommendationCard — displays a single ProductoRecomendado.
 * Shows product name, approval probability as percentage, monthly installment,
 * total cost formatted as CLP, and a human-readable explanation.
 */

import React from 'react';
import './RecommendationCard.css';

/**
 * Format a number as Chilean Peso currency string.
 *
 * @param {number} amount
 * @returns {string}
 */
function formatCLP(amount) {
  return new Intl.NumberFormat('es-CL', {
    style: 'currency',
    currency: 'CLP',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(amount);
}

/**
 * Format a decimal probability (0.0–1.0) as a percentage string.
 *
 * @param {number} probability
 * @returns {string}
 */
function formatProbability(probability) {
  return `${Math.round(probability * 100)}%`;
}

/**
 * Determine the CSS modifier class for the probability badge based on value.
 *
 * @param {number} probability
 * @returns {string}
 */
function getProbabilityClass(probability) {
  if (probability >= 0.75) return 'recommendation-card__probability--high';
  if (probability >= 0.5) return 'recommendation-card__probability--medium';
  return 'recommendation-card__probability--low';
}

/**
 * Map product tipo to a human-readable label.
 *
 * @param {string} tipo
 * @returns {string}
 */
function getTipoLabel(tipo) {
  const labels = {
    credito_consumo: 'Crédito de Consumo',
    credito_hipotecario: 'Crédito Hipotecario',
    credito_auto: 'Crédito Automotriz',
    credito_educacion: 'Crédito de Educación',
  };
  return labels[tipo] || tipo;
}

/**
 * RecommendationCard component.
 *
 * @param {{ recomendacion: import('../types/index.js').ProductoRecomendado }} props
 * @returns {JSX.Element}
 */
function RecommendationCard({ recomendacion }) {
  const {
    producto,
    probabilidad_aprobacion,
    costo_total_estimado,
    cuota_mensual_estimada,
    explicacion,
  } = recomendacion;

  const probabilityClass = getProbabilityClass(probabilidad_aprobacion);

  return (
    <article className="recommendation-card" aria-label={`Producto: ${producto.nombre}`}>
      <header className="recommendation-card__header">
        <div className="recommendation-card__title-group">
          <h3 className="recommendation-card__nombre">{producto.nombre}</h3>
          <span className="recommendation-card__tipo">{getTipoLabel(producto.tipo)}</span>
        </div>
        <div className={`recommendation-card__probability ${probabilityClass}`}>
          <span className="recommendation-card__probability-value">
            {formatProbability(probabilidad_aprobacion)}
          </span>
          <span className="recommendation-card__probability-label">prob. aprobación</span>
        </div>
      </header>

      <div className="recommendation-card__financials">
        <div className="recommendation-card__financial-item">
          <span className="recommendation-card__financial-label">Cuota mensual estimada</span>
          <span className="recommendation-card__financial-value recommendation-card__financial-value--primary">
            {formatCLP(cuota_mensual_estimada)}
          </span>
        </div>
        <div className="recommendation-card__financial-item">
          <span className="recommendation-card__financial-label">Costo total estimado</span>
          <span className="recommendation-card__financial-value">
            {formatCLP(costo_total_estimado)}
          </span>
        </div>
        <div className="recommendation-card__financial-item">
          <span className="recommendation-card__financial-label">Tasa de interés anual</span>
          <span className="recommendation-card__financial-value">
            {(producto.tasa_interes * 100).toFixed(2)}%
          </span>
        </div>
      </div>

      <div className="recommendation-card__explicacion">
        <p className="recommendation-card__explicacion-text">{explicacion}</p>
      </div>

      <div className="recommendation-card__details">
        <span className="recommendation-card__detail-item">
          Monto: {formatCLP(producto.monto_minimo)} – {formatCLP(producto.monto_maximo)}
        </span>
        <span className="recommendation-card__detail-item">
          Plazo: {producto.plazo_minimo_meses} – {producto.plazo_maximo_meses} meses
        </span>
      </div>
    </article>
  );
}

export default RecommendationCard;
