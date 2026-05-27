/**
 * @fileoverview Custom React hook for managing the recommendation request lifecycle.
 * Encapsulates loading, error, and data state for the POST /api/recommendation call.
 */

import { useState, useCallback } from 'react';
import { postRecommendation } from '../api/recommendationApi.js';

/**
 * Custom hook that manages the full recommendation request lifecycle.
 *
 * @returns {{
 *   loading: boolean,
 *   error: string|null,
 *   data: import('../types/index.js').RecommendationResponse|null,
 *   fetchRecommendation: (request: import('../types/index.js').RecommendationRequest) => Promise<void>,
 *   reset: () => void
 * }}
 *
 * @example
 * const { loading, error, data, fetchRecommendation, reset } = useRecommendation();
 *
 * // Trigger a recommendation request
 * await fetchRecommendation({ rut: '12345678-9', monto: 5000000, proposito: 'consumo' });
 *
 * // Reset state to initial values
 * reset();
 */
export function useRecommendation() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [data, setData] = useState(null);

  /**
   * Submit a recommendation request and update state accordingly.
   *
   * @param {import('../types/index.js').RecommendationRequest} request
   * @returns {Promise<void>}
   */
  const fetchRecommendation = useCallback(async (request) => {
    setLoading(true);
    setError(null);
    setData(null);

    try {
      const result = await postRecommendation(request);
      setData(result);
    } catch (err) {
      let errorMessage = 'Ocurrió un error inesperado. Por favor, intenta nuevamente.';

      if (err && err.response) {
        const status = err.response.status;
        const detail = err.response.data?.detail;

        if (status === 404) {
          errorMessage = detail || 'Cliente no encontrado. Verifica tu RUT e intenta nuevamente.';
        } else if (status === 422) {
          errorMessage = 'Los datos ingresados no son válidos. Verifica el formulario e intenta nuevamente.';
        } else if (status === 500) {
          errorMessage = detail || 'Error interno del servidor. Por favor, intenta más tarde.';
        } else if (status >= 400 && status < 500) {
          errorMessage = detail || `Error en la solicitud (${status}). Verifica los datos ingresados.`;
        } else if (status >= 500) {
          errorMessage = detail || `Error del servidor (${status}). Por favor, intenta más tarde.`;
        }
      } else if (err && err.request) {
        errorMessage = 'No se pudo conectar con el servidor. Verifica tu conexión a internet.';
      } else if (err && err.message) {
        errorMessage = err.message;
      }

      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  }, []);

  /**
   * Reset all state to initial values.
   * Useful when the user wants to start a new recommendation request.
   */
  const reset = useCallback(() => {
    setLoading(false);
    setError(null);
    setData(null);
  }, []);

  return { loading, error, data, fetchRecommendation, reset };
}

export default useRecommendation;
