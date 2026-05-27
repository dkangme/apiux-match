/**
 * @fileoverview QuestionnaireForm — collects RUT, monto, and propósito from the user.
 * Validates Chilean RUT format, enforces monto range ($100,000–$3,000,000 step $50,000),
 * and restricts propósito to allowed values. Submit is disabled until all fields are valid.
 */

import React, { useState, useCallback } from 'react';
import './QuestionnaireForm.css';

/** Minimum loan amount in CLP */
const MONTO_MIN = 100000;
/** Maximum loan amount in CLP */
const MONTO_MAX = 3000000;
/** Slider step in CLP */
const MONTO_STEP = 50000;
/** Default monto value */
const MONTO_DEFAULT = 500000;

/** Allowed propósito values */
const PROPOSITO_OPTIONS = [
  { value: 'consumo', label: 'Consumo general' },
  { value: 'vivienda', label: 'Vivienda / Hipotecario' },
  { value: 'auto', label: 'Automóvil' },
  { value: 'educacion', label: 'Educación' },
];

/**
 * Validate a Chilean RUT string.
 * Accepts formats: 12345678-9, 12.345.678-9, 1234567-K, etc.
 *
 * @param {string} rut
 * @returns {boolean}
 */
function validateRut(rut) {
  if (!rut || typeof rut !== 'string') return false;

  // Remove dots and trim whitespace
  const cleaned = rut.replace(/\./g, '').trim();

  // Must match pattern: digits + hyphen + digit or K
  if (!/^\d{7,8}-[\dKk]$/.test(cleaned)) return false;

  const [body, verifierRaw] = cleaned.split('-');
  const verifier = verifierRaw.toUpperCase();

  // Compute expected verifier digit
  let sum = 0;
  let multiplier = 2;
  for (let i = body.length - 1; i >= 0; i--) {
    sum += parseInt(body[i], 10) * multiplier;
    multiplier = multiplier === 7 ? 2 : multiplier + 1;
  }
  const remainder = 11 - (sum % 11);
  let expected;
  if (remainder === 11) expected = '0';
  else if (remainder === 10) expected = 'K';
  else expected = String(remainder);

  return verifier === expected;
}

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
 * QuestionnaireForm component.
 *
 * @param {{ onSubmit: (request: import('../types/index.js').RecommendationRequest) => Promise<void> }} props
 * @returns {JSX.Element}
 */
function QuestionnaireForm({ onSubmit }) {
  const [rut, setRut] = useState('');
  const [rutTouched, setRutTouched] = useState(false);
  const [monto, setMonto] = useState(MONTO_DEFAULT);
  const [proposito, setProposito] = useState('');
  const [propositoTouched, setPropositoTouched] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const isRutValid = validateRut(rut);
  const isPropositoValid = PROPOSITO_OPTIONS.some((o) => o.value === proposito);
  const isFormValid = isRutValid && isPropositoValid && monto >= MONTO_MIN && monto <= MONTO_MAX;

  const rutError = rutTouched && !isRutValid
    ? 'Ingresa un RUT válido (ej: 12345678-9)'
    : null;

  const propositoError = propositoTouched && !isPropositoValid
    ? 'Selecciona el propósito del crédito'
    : null;

  const handleRutChange = useCallback((e) => {
    setRut(e.target.value);
  }, []);

  const handleRutBlur = useCallback(() => {
    setRutTouched(true);
  }, []);

  const handleMontoChange = useCallback((e) => {
    setMonto(Number(e.target.value));
  }, []);

  const handlePropositoChange = useCallback((e) => {
    setProposito(e.target.value);
    setPropositoTouched(true);
  }, []);

  const handleSubmit = useCallback(
    async (e) => {
      e.preventDefault();
      setRutTouched(true);
      setPropositoTouched(true);

      if (!isFormValid || submitting) return;

      setSubmitting(true);
      try {
        await onSubmit({
          rut: rut.replace(/\./g, '').trim(),
          monto,
          proposito,
        });
      } finally {
        setSubmitting(false);
      }
    },
    [isFormValid, submitting, onSubmit, rut, monto, proposito]
  );

  return (
    <form className="questionnaire-form" onSubmit={handleSubmit} noValidate>
      <div className="questionnaire-form__header">
        <h2 className="questionnaire-form__title">¿Qué crédito necesitas?</h2>
        <p className="questionnaire-form__description">
          Completa el formulario y te mostraremos las mejores opciones para tu perfil.
        </p>
      </div>

      {/* RUT Field */}
      <div className={`questionnaire-form__field ${rutError ? 'questionnaire-form__field--error' : ''}`}>
        <label className="questionnaire-form__label" htmlFor="rut">
          RUT
        </label>
        <input
          id="rut"
          className="questionnaire-form__input"
          type="text"
          value={rut}
          onChange={handleRutChange}
          onBlur={handleRutBlur}
          placeholder="12345678-9"
          autoComplete="off"
          aria-describedby={rutError ? 'rut-error' : undefined}
          aria-invalid={rutError ? 'true' : 'false'}
          maxLength={12}
        />
        {rutError && (
          <span id="rut-error" className="questionnaire-form__error" role="alert">
            {rutError}
          </span>
        )}
        {isRutValid && (
          <span className="questionnaire-form__valid-indicator" aria-label="RUT válido">
            ✓
          </span>
        )}
      </div>

      {/* Monto Field */}
      <div className="questionnaire-form__field">
        <label className="questionnaire-form__label" htmlFor="monto">
          Monto solicitado
        </label>
        <div className="questionnaire-form__monto-display">
          <span className="questionnaire-form__monto-value">{formatCLP(monto)}</span>
        </div>
        <input
          id="monto"
          className="questionnaire-form__slider"
          type="range"
          min={MONTO_MIN}
          max={MONTO_MAX}
          step={MONTO_STEP}
          value={monto}
          onChange={handleMontoChange}
          aria-label={`Monto: ${formatCLP(monto)}`}
        />
        <div className="questionnaire-form__slider-labels">
          <span>{formatCLP(MONTO_MIN)}</span>
          <span>{formatCLP(MONTO_MAX)}</span>
        </div>
      </div>

      {/* Propósito Field */}
      <div className={`questionnaire-form__field ${propositoError ? 'questionnaire-form__field--error' : ''}`}>
        <label className="questionnaire-form__label" htmlFor="proposito">
          Propósito del crédito
        </label>
        <select
          id="proposito"
          className="questionnaire-form__select"
          value={proposito}
          onChange={handlePropositoChange}
          aria-describedby={propositoError ? 'proposito-error' : undefined}
          aria-invalid={propositoError ? 'true' : 'false'}
        >
          <option value="" disabled>
            Selecciona una opción
          </option>
          {PROPOSITO_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
        {propositoError && (
          <span id="proposito-error" className="questionnaire-form__error" role="alert">
            {propositoError}
          </span>
        )}
      </div>

      {/* Submit Button */}
      <button
        className="questionnaire-form__submit"
        type="submit"
        disabled={!isFormValid || submitting}
        aria-busy={submitting}
      >
        {submitting ? 'Calculando...' : 'Ver mis opciones de crédito'}
      </button>

      <p className="questionnaire-form__disclaimer">
        Al continuar, autorizas la consulta de tu perfil crediticio conforme a la Ley 19.628.
      </p>
    </form>
  );
}

export default QuestionnaireForm;
