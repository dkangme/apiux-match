/**
 * @fileoverview RecommendationPage — main page that composes all UI components.
 * Uses the useRecommendation hook to manage API state and renders the appropriate
 * component based on the current state (form, loading, error, or results).
 */

import React, { useCallback } from 'react';
import { useRecommendation } from '../hooks/useRecommendation.js';
import QuestionnaireForm from '../components/QuestionnaireForm.jsx';
import RecommendationList from '../components/RecommendationList.jsx';
import LoadingSpinner from '../components/LoadingSpinner.jsx';
import ErrorMessage from '../components/ErrorMessage.jsx';
import './RecommendationPage.css';

/**
 * RecommendationPage component.
 *
 * State machine:
 * - No data + not loading + no error → show QuestionnaireForm
 * - loading → show LoadingSpinner
 * - error → show ErrorMessage + reset button
 * - data → show RecommendationList + reset button
 *
 * @returns {JSX.Element}
 */
function RecommendationPage() {
  const { loading, error, data, fetchRecommendation, reset } = useRecommendation();

  /**
   * Handle form submission — delegates to the hook's fetchRecommendation.
   *
   * @param {import('../types/index.js').RecommendationRequest} request
   */
  const handleSubmit = useCallback(
    async (request) => {
      await fetchRecommendation(request);
    },
    [fetchRecommendation]
  );

  /**
   * Determine which content panel to render based on current state.
   */
  const renderContent = () => {
    if (loading) {
      return <LoadingSpinner />;
    }

    if (error) {
      return (
        <div className="recommendation-page__error-container">
          <ErrorMessage message={error} />
          <button
            className="recommendation-page__reset-btn"
            onClick={reset}
            type="button"
          >
            Intentar nuevamente
          </button>
        </div>
      );
    }

    if (data) {
      return (
        <div className="recommendation-page__results-container">
          <RecommendationList
            recomendaciones={data.recomendaciones}
            nombreCliente={data.nombre_cliente}
          />
          <div className="recommendation-page__actions">
            <p className="recommendation-page__solicitud-id">
              ID de solicitud: <strong>{data.solicitud_id}</strong>
            </p>
            <p className="recommendation-page__mensaje">{data.mensaje}</p>
            <button
              className="recommendation-page__reset-btn"
              onClick={reset}
              type="button"
            >
              Nueva consulta
            </button>
          </div>
        </div>
      );
    }

    // Default: show the questionnaire form
    return <QuestionnaireForm onSubmit={handleSubmit} />;
  };

  return (
    <main className="recommendation-page">
      <header className="recommendation-page__header">
        <div className="recommendation-page__header-inner">
          <div className="recommendation-page__logo">
            <span className="recommendation-page__logo-icon">🏦</span>
            <span className="recommendation-page__logo-text">Apiux Bank</span>
          </div>
          <h1 className="recommendation-page__title">Apiux Match</h1>
          <p className="recommendation-page__subtitle">
            Encuentra el crédito ideal para tu perfil en segundos
          </p>
        </div>
      </header>

      <section className="recommendation-page__content">
        {renderContent()}
      </section>

      <footer className="recommendation-page__footer">
        <p className="recommendation-page__footer-text">
          © 2024 Apiux Bank · Sujeto a evaluación crediticia · Ley 19.628 · CMF
        </p>
      </footer>
    </main>
  );
}

export default RecommendationPage;
