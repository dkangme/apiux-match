import logging
import math
from typing import List

from app.models import ClienteData, EvaluacionData, Producto, ProductoRecomendado

logger = logging.getLogger(__name__)

# Mapping from proposito (request field) to producto tipo
PROPOSITO_TO_TIPO: dict[str, str] = {
    "consumo": "credito_consumo",
    "vivienda": "credito_hipotecario",
    "auto": "credito_auto",
    "educacion": "credito_educacion",
}

# Risk level multipliers for probability calculation
RISK_MULTIPLIER: dict[str, float] = {
    "bajo": 1.0,
    "medio": 0.80,
    "alto": 0.55,
}


def _compute_cuota_mensual(monto: float, tasa_anual: float, plazo_meses: int) -> float:
    """Compute monthly installment using the standard amortization formula.

    Args:
        monto: Loan principal in CLP.
        tasa_anual: Annual interest rate as a decimal (e.g. 0.12 for 12%).
        plazo_meses: Loan term in months.

    Returns:
        Monthly installment in CLP, rounded to 2 decimal places.
    """
    tasa_mensual = tasa_anual / 12.0
    if tasa_mensual == 0.0:
        return round(monto / plazo_meses, 2)
    factor = math.pow(1 + tasa_mensual, plazo_meses)
    cuota = monto * (tasa_mensual * factor) / (factor - 1)
    return round(cuota, 2)


def _compute_probabilidad(
    cliente: ClienteData,
    evaluacion: EvaluacionData,
    producto: Producto,
) -> float:
    """Compute approval probability for a given product and client profile.

    The algorithm:
    1. Base probability derived from how far the client's score exceeds the minimum.
    2. Adjusted by risk level multiplier.
    3. Capped to [0.0, 1.0].

    Args:
        cliente: Client profile data.
        evaluacion: Credit evaluation data.
        producto: Product being evaluated.

    Returns:
        Approval probability in [0.0, 1.0].
    """
    score_range = 850 - producto.score_minimo
    score_excess = cliente.score - producto.score_minimo

    if score_range <= 0:
        base_prob = 1.0 if score_excess >= 0 else 0.0
    else:
        base_prob = min(1.0, max(0.0, 0.5 + 0.5 * (score_excess / score_range)))

    risk_mult = RISK_MULTIPLIER.get(evaluacion.nivel_riesgo, 0.7)
    probability = round(min(1.0, max(0.0, base_prob * risk_mult)), 4)
    return probability


def _build_explicacion(
    cliente: ClienteData,
    evaluacion: EvaluacionData,
    producto: Producto,
    probabilidad: float,
) -> str:
    """Generate a human-readable explanation for the recommendation.

    Args:
        cliente: Client profile data.
        evaluacion: Credit evaluation data.
        producto: Recommended product.
        probabilidad: Computed approval probability.

    Returns:
        Explanation string in Spanish.
    """
    parts: List[str] = []

    score_diff = cliente.score - producto.score_minimo
    if score_diff >= 0:
        parts.append(
            f"Tu score de {cliente.score} supera el m\u00ednimo requerido de {producto.score_minimo} puntos."
        )
    else:
        parts.append(
            f"Tu score de {cliente.score} est\u00e1 por debajo del m\u00ednimo requerido de {producto.score_minimo} puntos."
        )

    if not cliente.dicom:
        parts.append("No tienes registros en DICOM, lo que favorece tu solicitud.")
    else:
        parts.append("Tienes registros en DICOM; esto puede afectar la aprobaci\u00f3n.")

    nivel = evaluacion.nivel_riesgo
    if nivel == "bajo":
        parts.append("Tu nivel de riesgo crediticio es bajo.")
    elif nivel == "medio":
        parts.append("Tu nivel de riesgo crediticio es medio.")
    else:
        parts.append(
            "Tu nivel de riesgo crediticio es alto; se recomienda reducir deudas existentes."
        )

    prob_pct = round(probabilidad * 100, 1)
    parts.append(f"Probabilidad estimada de aprobaci\u00f3n: {prob_pct}%.")

    return " ".join(parts)


def _select_plazo(producto: Producto, monto: float, capacidad_pago: float) -> int:
    """Select an appropriate loan term in months.

    Chooses the shortest term whose resulting monthly installment fits within
    the client's payment capacity. Falls back to the maximum term if none fits.

    Args:
        producto: Product being evaluated.
        monto: Requested loan amount in CLP.
        capacidad_pago: Client's estimated monthly payment capacity in CLP.

    Returns:
        Selected loan term in months.
    """
    # Try terms from minimum to maximum in steps of 6 months (or 1 if range is small)
    step = max(1, (producto.plazo_maximo_meses - producto.plazo_minimo_meses) // 10)
    plazo = producto.plazo_minimo_meses
    while plazo <= producto.plazo_maximo_meses:
        cuota = _compute_cuota_mensual(monto, producto.tasa_interes, plazo)
        if capacidad_pago <= 0 or cuota <= capacidad_pago:
            return plazo
        plazo += step
    return producto.plazo_maximo_meses


def _is_eligible(
    cliente: ClienteData,
    producto: Producto,
    monto: float,
    proposito: str,
) -> bool:
    """Check whether a product is eligible for the given client and request.

    Filters:
    - requiere_sin_dicom: product requires no DICOM listing but client has one
    - score_minimo: client score below product minimum
    - monto_minimo / monto_maximo: requested amount outside product range
    - tipo: product type must match the proposito mapping

    Args:
        cliente: Client profile data.
        producto: Product to evaluate.
        monto: Requested loan amount in CLP.
        proposito: Loan purpose string from the request.

    Returns:
        True if the product is eligible, False otherwise.
    """
    # DICOM filter
    if producto.requiere_sin_dicom and cliente.dicom:
        logger.debug(
            "Product '%s' excluded: requiere_sin_dicom=True but cliente.dicom=True",
            producto.id,
        )
        return False

    # Score filter
    if cliente.score < producto.score_minimo:
        logger.debug(
            "Product '%s' excluded: score %d < score_minimo %d",
            producto.id,
            cliente.score,
            producto.score_minimo,
        )
        return False

    # Amount range filter
    if monto < producto.monto_minimo or monto > producto.monto_maximo:
        logger.debug(
            "Product '%s' excluded: monto %.0f outside [%.0f, %.0f]",
            producto.id,
            monto,
            producto.monto_minimo,
            producto.monto_maximo,
        )
        return False

    # Purpose / tipo filter
    expected_tipo = PROPOSITO_TO_TIPO.get(proposito)
    if expected_tipo is None or producto.tipo != expected_tipo:
        logger.debug(
            "Product '%s' excluded: tipo '%s' does not match proposito '%s' (expected '%s')",
            producto.id,
            producto.tipo,
            proposito,
            expected_tipo,
        )
        return False

    return True


def calcular_recomendaciones(
    cliente: ClienteData,
    evaluacion: EvaluacionData,
    productos: List[Producto],
    monto: float,
    proposito: str,
) -> List[ProductoRecomendado]:
    """Run the matching algorithm and return the top 2 recommended products.

    Steps:
    1. Filter products by eligibility (DICOM, score, amount range, tipo).
    2. For each eligible product, compute probabilidad_aprobacion, cuota_mensual_estimada,
       costo_total_estimado, and generate a Spanish explicacion.
    3. Sort by probabilidad_aprobacion descending.
    4. Return the top 2.

    Args:
        cliente: Client profile data.
        evaluacion: Credit evaluation data.
        productos: Full product catalog.
        monto: Requested loan amount in CLP.
        proposito: Loan purpose string (consumo, vivienda, auto, educacion).

    Returns:
        List of at most 2 ProductoRecomendado objects sorted by probability descending.
    """
    if not productos:
        logger.info("Empty product catalog — returning no recommendations")
        return []

    recomendaciones: List[ProductoRecomendado] = []

    for producto in productos:
        if not _is_eligible(cliente, producto, monto, proposito):
            continue

        probabilidad = _compute_probabilidad(cliente, evaluacion, producto)

        plazo = _select_plazo(producto, monto, evaluacion.capacidad_pago)
        cuota = _compute_cuota_mensual(monto, producto.tasa_interes, plazo)
        costo_total = round(cuota * plazo, 2)

        explicacion = _build_explicacion(cliente, evaluacion, producto, probabilidad)

        recomendacion = ProductoRecomendado(
            producto_id=producto.id,
            nombre=producto.nombre,
            tipo=producto.tipo,
            probabilidad_aprobacion=probabilidad,
            tasa_interes=producto.tasa_interes,
            plazo_meses=plazo,
            cuota_mensual_estimada=cuota,
            costo_total_estimado=costo_total,
            explicacion=explicacion,
        )
        recomendaciones.append(recomendacion)

    recomendaciones.sort(key=lambda r: r.probabilidad_aprobacion, reverse=True)

    return recomendaciones[:2]
