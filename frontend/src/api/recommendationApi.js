import axios from 'axios';

/**
 * Send a recommendation request to the backend API.
 * @param {import('../types/index.js').RecommendationRequest} request
 * @returns {Promise<import('../types/index.js').RecommendationResponse>}
 */
export async function postRecommendation(request) {
  const response = await axios.post('/api/recommendation', request);
  return response.data;
}
