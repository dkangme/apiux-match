/**
 * @fileoverview API client for /health endpoint.
 * Used to check backend service health from the frontend.
 */

import axios from 'axios';

/**
 * Fetch backend health status.
 * @returns {Promise<{status: string, service: string}>}
 */
export async function getHealth() {
  const response = await axios.get('/api/health');
  return response.data;
}
