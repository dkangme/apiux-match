/**
 * @fileoverview ErrorMessage — displays an error string in a styled alert box.
 * Used to surface API errors and validation failures to the user.
 */

import React from 'react';
import './ErrorMessage.css';

/**
 * ErrorMessage component.
 *
 * @param {{ message: string }} props
 * @returns {JSX.Element|null}
 */
function ErrorMessage({ message }) {
  if (!message) return null;

  return (
    <div
      className="error-message"
      role="alert"
      aria-live="assertive"
      aria-atomic="true"
    >
      <div className="error-message__icon" aria-hidden="true">
        ⚠️
      </div>
      <div className="error-message__content">
        <p className="error-message__title">Ha ocurrido un error</p>
        <p className="error-message__text">{message}</p>
      </div>
    </div>
  );
}

export default ErrorMessage;
