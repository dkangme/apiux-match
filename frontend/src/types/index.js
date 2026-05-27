/**
 * @fileoverview JSDoc type definitions mirroring the backend Pydantic models.
 * These types are used throughout the frontend for documentation and IDE support.
 * Field names and types must match the backend models character-for-character.
 */

/**
 * @typedef {Object} RecommendationRequest
 * @property {string} rut - Chilean RUT e.g. "12345678-9"
 * @property {number} monto - Requested amount in CLP
 * @property {string} proposito - Purpose: "consumo", "vivienda", "auto", "educacion"
 */

/**
 * @typedef {Object} Producto
 * @property {string} id - Unique product identifier
 * @property {string} nombre - Product name
 * @property {string} tipo - Product type: "credito_consumo", "credito_hipotecario", "credito_auto", "credito_educacion"
 * @property {number} tasa_interes - Annual interest rate as decimal e.g. 0.12
 * @property {number} monto_minimo - Minimum loan amount in CLP
 * @property {number} monto_maximo - Maximum loan amount in CLP
 * @property {number} plazo_minimo_meses - Minimum term in months
 * @property {number} plazo_maximo_meses - Maximum term in months
 * @property {boolean} requiere_sin_dicom - Whether client must not be in DICOM
 * @property {number} score_minimo - Minimum credit score required
 * @property {string} descripcion - Human-readable product description
 */

/**
 * @typedef {Object} ProductoRecomendado
 * @property {Producto} producto - The recommended product details
 * @property {number} probabilidad_aprobacion - Approval probability 0.0–1.0
 * @property {number} costo_total_estimado - Total cost in CLP
 * @property {number} cuota_mensual_estimada - Monthly installment in CLP
 * @property {string} explicacion - Human-readable explanation for the recommendation
 */

/**
 * @typedef {Object} RecommendationResponse
 * @property {string} rut - Client RUT
 * @property {string} nombre_cliente - Client full name
 * @property {string} solicitud_id - Created solicitud identifier
 * @property {ProductoRecomendado[]} recomendaciones - Top 2 recommended products
 * @property {string} mensaje - Summary message for the client
 */

/**
 * @typedef {Object} ApiError
 * @property {string} detail - Error detail message from the backend
 */

/**
 * @typedef {Object} RecommendationState
 * @property {boolean} loading - Whether a request is in progress
 * @property {string|null} error - Error message if the request failed, null otherwise
 * @property {RecommendationResponse|null} data - Response data if successful, null otherwise
 */

export {};
