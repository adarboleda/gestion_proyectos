"""Pruebas unitarias para MotorContrafactico y combinaciones de más de dos variables (T005)."""
import numpy as np

from clasificador_etapa1.config import FAMILIAS
from contrafacticos.motor import MotorContrafactico
from contrafacticos.perfiles import construir_perfiles
from preparacion_pwr3l.config import VARIABLES_ENTRADA
from tests.contrafacticos.conftest import COL, crear_clasificador_aditivo


def _corrida_por_clase(reparto, conjunto: str, clase: str):
    for c in reparto.corridas[conjunto]:
        if c.clase == clase:
            return c
    raise AssertionError(f"No se encontró clase {clase} en {conjunto}")


def test_cambio_procedimiento_k1_y_deltas_en_unidades_fisicas(entorno_sintetico):
    # En t_eval = 150 en LOCA, P está muy baja (~115 bar, z_P < 0), mientras el perfil NORM está en ~155 bar (z_P > 0).
    pesos = np.zeros((3, len(VARIABLES_ENTRADA)), dtype=np.float32)
    pesos[FAMILIAS.index("LOCA"), COL["P"]] = -3.0
    pesos[FAMILIAS.index("NORM"), COL["P"]] = 3.0
    sesgos = np.array([0.0, 0.0, -8.0], dtype=np.float32)

    clasificador = crear_clasificador_aditivo(entorno_sintetico.reparto.corridas, pesos, sesgos)
    perfiles = construir_perfiles(entorno_sintetico.corridas, clasificador.configuracion, entorno_sintetico.inicios)
    motor = MotorContrafactico(clasificador, perfiles, max_variables=5, alpha_step=0.1)

    c_loca = _corrida_por_clase(entorno_sintetico.reparto, "test", "LOCA")
    serie = c_loca.serie[:, : len(VARIABLES_ENTRADA)]
    t_eval = 150
    assert clasificador.clasificar(serie[: t_eval + 1])["recomendacion"] == "LOCA"

    res = motor.explicar(serie, instante=t_eval, atws=False)
    assert res["encontrado"] is True
    assert res["tipo_cambio"] == "cambio_procedimiento"
    assert res["procedimiento_original"] == ["E-1", "ES-1.2"]
    assert res["familia_contrafactual"] == "NORM"
    assert res["procedimiento_contrafactual"] == []
    assert res["num_variables"] == 1
    assert res["variables"] == ["P"]
    assert res["verificado"] is True
    assert res["cambios"][0]["unidad"] == "bar"
    assert res["cambios"][0]["delta_final"] > 0.0
    assert "Presión del primario" in res["narrativa"]
    assert "consultiva" in res["aviso"].lower()


def test_combinacion_mas_de_dos_variables_k3(entorno_sintetico):
    # Calibramos un clasificador lineal en z donde cambiar solo 1 o 2 de (PWNT, TAVG, PSGA)
    # hacia el perfil TRANS NO supera a LOCA, pero mover las 3 juntas (k=3) sí cambia a TRANS (E-0).
    c_loca = _corrida_por_clase(entorno_sintetico.reparto, "test", "LOCA")
    serie = c_loca.serie[:, : len(VARIABLES_ENTRADA)]
    t_eval = 150

    tmp_clf = crear_clasificador_aditivo(
        entorno_sintetico.reparto.corridas,
        np.zeros((3, len(VARIABLES_ENTRADA)), dtype=np.float32),
        np.zeros(3, dtype=np.float32),
    )
    perfiles = construir_perfiles(entorno_sintetico.corridas, tmp_clf.configuracion, entorno_sintetico.inicios)

    media = tmp_clf.media
    escala = tmp_clf.escala
    z_loca = ((serie[t_eval - 29 : t_eval + 1] - media) / escala).mean(axis=0)
    z_trans = perfiles.por_familia_escalado["TRANS"].mean(axis=0)

    vars_trans = (COL["PWNT"], COL["TAVG"], COL["PSGA"])
    pesos = np.zeros((3, len(VARIABLES_ENTRADA)), dtype=np.float32)
    # Cada variable aporta exactamente ~2.0 en logit(TRANS) - logit(LOCA) al moverse de z_loca a z_trans
    contrib_total = 0.0
    for idx in vars_trans:
        dz = float(z_trans[idx] - z_loca[idx])
        assert abs(dz) > 0.1
        w = 2.0 / dz
        pesos[FAMILIAS.index("TRANS"), idx] = w
        pesos[FAMILIAS.index("LOCA"), idx] = 0.0
        contrib_total += w * float(z_loca[idx])

    # Con 0 vars movidas: diff = -4.0 -> prob(LOCA) ≈ 0.982
    # Con 1 var movida: diff = -2.0 -> prob(LOCA) ≈ 0.881
    # Con 2 vars movidas: diff = 0.0 -> prob = 0.50 (abstención, NO cambio de procedimiento firme)
    # Con 3 vars movidas (k=3): diff = +2.0 -> prob(TRANS) ≈ 0.881 >= 0.80 -> TRANS [E-0]
    sesgos = np.array([-20.0, 4.0 + contrib_total, 0.0], dtype=np.float32)
    clasificador = crear_clasificador_aditivo(entorno_sintetico.reparto.corridas, pesos, sesgos)
    assert clasificador.clasificar(serie[: t_eval + 1])["recomendacion"] == "LOCA"

    # Con límite clásico max_variables=2 NO logra el cambio de procedimiento a TRANS (como mucho abstención o nada)
    motor_k2 = MotorContrafactico(clasificador, perfiles, max_variables=2, alpha_step=0.1)
    res_k2 = motor_k2.explicar(serie, instante=t_eval, atws=False)
    assert res_k2["tipo_cambio"] != "cambio_procedimiento"

    # Con max_variables=5 encuentra exactamente la combinación k=3 de más de dos variables
    motor_k5 = MotorContrafactico(clasificador, perfiles, max_variables=5, alpha_step=0.1)
    res_k5 = motor_k5.explicar(serie, instante=t_eval, atws=False)
    assert res_k5["encontrado"] is True
    assert res_k5["tipo_cambio"] == "cambio_procedimiento"
    assert res_k5["num_variables"] == 3
    assert set(res_k5["variables"]) == {"PWNT", "TAVG", "PSGA"}
    assert res_k5["familia_contrafactual"] == "TRANS"
    assert res_k5["procedimiento_contrafactual"] == ["E-0"]
    assert res_k5["verificado"] is True


def test_respaldo_abstencion_y_no_encontrado_y_causalidad(entorno_sintetico):
    c_loca = _corrida_por_clase(entorno_sintetico.reparto, "test", "LOCA")
    serie = c_loca.serie[:, : len(VARIABLES_ENTRADA)].copy()
    t_eval = 150

    # 1. Caso sin cambio posible: logits constantes fuertemente sesgados hacia LOCA
    pesos_fijos = np.zeros((3, len(VARIABLES_ENTRADA)), dtype=np.float32)
    sesgos_fijos = np.array([-10.0, 10.0, -10.0], dtype=np.float32)
    clf_fijo = crear_clasificador_aditivo(entorno_sintetico.reparto.corridas, pesos_fijos, sesgos_fijos)
    perfiles = construir_perfiles(entorno_sintetico.corridas, clf_fijo.configuracion, entorno_sintetico.inicios)
    motor_fijo = MotorContrafactico(clf_fijo, perfiles, max_variables=4, alpha_step=0.2)

    res_nada = motor_fijo.explicar(serie, instante=t_eval, atws=False)
    assert res_nada["encontrado"] is False
    assert res_nada["tipo_cambio"] == "no_encontrado"
    assert res_nada["num_variables"] == 0

    # 2. Caso abstención: mover P reduce prob(LOCA) de ~0.95 a ~0.50 (< 0.80), quedando INCIERTO
    z_loca_p = float(((serie[t_eval - 29 : t_eval + 1, COL["P"]] - clf_fijo.media[COL["P"]]) / clf_fijo.escala[COL["P"]]).mean())
    z_norm_p = float(perfiles.por_familia_escalado["NORM"][:, COL["P"]].mean())
    dz_p = z_norm_p - z_loca_p
    w_p = 3.0 / dz_p
    # En z_loca_p: diff = -3.0 (prob(LOCA) ≈ 0.953). En z_norm_p: diff = 0.0 (prob(LOCA) ≈ 0.50, INCIERTO).
    pesos_abs = np.zeros((3, len(VARIABLES_ENTRADA)), dtype=np.float32)
    pesos_abs[FAMILIAS.index("NORM"), COL["P"]] = w_p
    sesgos_abs = np.array([-w_p * z_norm_p, 0.0, -20.0], dtype=np.float32)
    clf_abs = crear_clasificador_aditivo(entorno_sintetico.reparto.corridas, pesos_abs, sesgos_abs)
    assert clf_abs.clasificar(serie[: t_eval + 1])["recomendacion"] == "LOCA"

    motor_abs = MotorContrafactico(clf_abs, perfiles, max_variables=3, alpha_step=0.1)
    res_abs = motor_abs.explicar(serie, instante=t_eval, atws=True)
    assert res_abs["encontrado"] is True
    assert res_abs["tipo_cambio"] == "abstencion"
    assert res_abs["familia_contrafactual"] == "INCIERTO"
    assert res_abs["verificado"] is True
    assert "ATWS" in res_abs["narrativa"]

    # 3. Causalidad estricta: alterar el futuro (> t_eval) no altera el resultado
    serie_fut = serie.copy()
    serie_fut[t_eval + 1 :] = -500.0
    res_abs_fut = motor_abs.explicar(serie_fut, instante=t_eval, atws=True)
    assert res_abs["variables"] == res_abs_fut["variables"]
    assert res_abs["alpha_necesario"] == res_abs_fut["alpha_necesario"]
    assert res_abs["cambios"] == res_abs_fut["cambios"]
