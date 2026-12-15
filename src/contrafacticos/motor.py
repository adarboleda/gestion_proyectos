"""Motor de explicaciones contrafácticas con soporte para combinaciones de más de 2 variables (016)."""
import itertools
import time
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch

from clasificador_etapa1.config import TAU_MIN_S
from clasificador_etapa1.muestras import ventanas
from contrafacticos.config import (
    ALPHA_STEP_DEFECTO,
    AVISO,
    AVISO_ATWS,
    MAX_VARIABLES_DEFECTO,
    TOL_DELTA_RELATIVA,
    TOP_CANDIDATAS_COMBO_DEFECTO,
)
from contrafacticos.perfiles import PerfilesClase
from explicabilidad.catalogo import sensor as catalogo_sensor
from mapeo_eop.mapeo import procedimiento as mapeo_procedimiento

LOTE_PYTORCH = 512


def _es_procedimiento_distinto(
    fam_orig: str,
    proc_orig: List[str],
    fam_nueva: str,
    proc_nuevo: List[str],
) -> bool:
    if fam_nueva == "INCIERTO":
        return False
    if fam_orig == "INCIERTO":
        return True
    return proc_nuevo != proc_orig


def _pasos_alpha(alpha_step: float) -> np.ndarray:
    n = int(round(1.0 / alpha_step))
    pasos = np.array([round(min(1.0, (i + 1) * alpha_step), 4) for i in range(n)], dtype=np.float32)
    if len(pasos) == 0 or pasos[-1] < 1.0 - 1e-6:
        pasos = np.append(pasos, np.float32(1.0))
    return np.unique(pasos)


def _fmt_num(valor: float, decimales: int) -> str:
    return f"{valor:.{decimales}f}".replace(".", ",")


def _formato_proc(proc: List[str], familia: str) -> str:
    if familia == "INCIERTO":
        return "Revisión humana (INCIERTO)"
    if not proc:
        return "Sin EOP (NORM)"
    return ", ".join(proc)


class MotorContrafactico:
    """Busca qué variables (individuales o combinaciones k > 2) cambian el procedimiento recomendado."""

    def __init__(
        self,
        clasificador,
        perfiles: PerfilesClase,
        max_variables: int = MAX_VARIABLES_DEFECTO,
        alpha_step: float = ALPHA_STEP_DEFECTO,
        top_candidatas_combo: int = TOP_CANDIDATAS_COMBO_DEFECTO,
    ):
        self.clasificador = clasificador
        self.perfiles = perfiles
        self.variables: List[str] = list(clasificador.configuracion["variables"])
        self.n_vars = len(self.variables)
        if not (1 <= int(max_variables) <= self.n_vars):
            raise ValueError(f"`max_variables` debe estar entre 1 y {self.n_vars}; recibido {max_variables}.")
        if not (0.0 < float(alpha_step) <= 1.0):
            raise ValueError(f"`alpha_step` debe estar en (0, 1]; recibido {alpha_step}.")
        if int(top_candidatas_combo) < 1:
            raise ValueError("`top_candidatas_combo` debe ser >= 1.")

        self.max_variables = int(max_variables)
        self.alpha_step = float(alpha_step)
        self.top_candidatas_combo = int(top_candidatas_combo)
        self.alphas = _pasos_alpha(self.alpha_step)

    def _predecir_batch(self, ventanas_esc: np.ndarray) -> np.ndarray:
        """Devuelve probabilidades (B, C) en `torch.no_grad()`."""
        salidas = []
        self.clasificador.modelo.eval()
        with torch.no_grad():
            for ini in range(0, len(ventanas_esc), LOTE_PYTORCH):
                xb = torch.from_numpy(np.ascontiguousarray(ventanas_esc[ini : ini + LOTE_PYTORCH], dtype=np.float32))
                logits = self.clasificador.modelo(xb)
                salidas.append(torch.softmax(logits, dim=1).numpy())
        return np.concatenate(salidas, axis=0)

    def _recomendar_de_probs(self, probs: np.ndarray) -> str:
        mejor = int(np.argmax(probs))
        if float(probs[mejor]) >= float(self.clasificador.umbral):
            return str(self.clasificador.familias[mejor])
        return "INCIERTO"

    def _ranking_variables(self, ventana_esc: np.ndarray, fam_obj: str) -> List[int]:
        """Ordena las variables de mayor a menor sensibilidad al interpolar `alpha=1.0` hacia `fam_obj`."""
        perfil_esc = self.perfiles.por_familia_escalado[fam_obj]
        idx_obj = list(self.clasificador.familias).index(fam_obj)
        lote = np.repeat(ventana_esc[None, :, :], self.n_vars, axis=0)
        for i in range(self.n_vars):
            lote[i, :, i] = perfil_esc[:, i]
        probs = self._predecir_batch(lote)[:, idx_obj]
        return sorted(range(self.n_vars), key=lambda i: (-float(probs[i]), i))

    def _combinaciones_para_k(self, ranking: List[int], k: int) -> List[Tuple[int, ...]]:
        if k == 1:
            return [(i,) for i in ranking]
        if k <= self.top_candidatas_combo:
            top = ranking[: min(len(ranking), self.top_candidatas_combo)]
            return list(itertools.combinations(top, k))
        return [tuple(ranking[:k])]

    def _evaluar_combinaciones_k(
        self,
        ventana_esc: np.ndarray,
        fam_orig: str,
        proc_orig: List[str],
        fam_obj: str,
        combos: List[Tuple[int, ...]],
        atws: bool,
    ):
        """Evalúa todas las `(combo, alpha)` en lotes PyTorch para una familia objetivo y cardinalidad k."""
        if not combos:
            return None, None

        perfil_esc = self.perfiles.por_familia_escalado[fam_obj]
        idx_obj = list(self.clasificador.familias).index(fam_obj)
        n_alphas = len(self.alphas)

        # Construir tensor de candidatos: (len(combos) * n_alphas, T, F)
        candidatos = np.repeat(ventana_esc[None, :, :], len(combos) * n_alphas, axis=0)
        pares: List[Tuple[Tuple[int, ...], float]] = []
        fila = 0
        for combo in combos:
            idx_arr = np.array(combo, dtype=np.int64)
            v_orig = ventana_esc[:, idx_arr]
            v_dest = perfil_esc[:, idx_arr]
            for alpha in self.alphas:
                candidatos[fila][:, idx_arr] = (1.0 - alpha) * v_orig + alpha * v_dest
                pares.append((combo, float(alpha)))
                fila += 1

        probs_batch = self._predecir_batch(candidatos)

        mejor_firme = None
        mejor_abst = None
        for r_idx, (combo, alpha) in enumerate(pares):
            probs = probs_batch[r_idx]
            rec = self._recomendar_de_probs(probs)
            proc_nuevo = mapeo_procedimiento(rec, atws=atws)["procedimientos"]

            if _es_procedimiento_distinto(fam_orig, proc_orig, rec, proc_nuevo):
                clave = (alpha, -float(probs[idx_obj]), combo)
                if mejor_firme is None or clave < mejor_firme[0]:
                    mejor_firme = (clave, combo, alpha, rec, probs, fam_obj)
            elif fam_orig != "INCIERTO" and rec == "INCIERTO":
                # Menor alpha y menor probabilidad residual de la familia original
                idx_orig = list(self.clasificador.familias).index(fam_orig)
                clave_a = (alpha, float(probs[idx_orig]), combo)
                if mejor_abst is None or clave_a < mejor_abst[0]:
                    mejor_abst = (clave_a, combo, alpha, rec, probs, fam_obj)

        return mejor_firme, mejor_abst

    def _construir_cambios(
        self,
        ventana_fis: np.ndarray,
        fam_obj: str,
        combo: Tuple[int, ...],
        alpha: float,
    ) -> List[Dict]:
        perfil_fis = self.perfiles.por_familia_fisico[fam_obj]
        cambios = []
        for idx in combo:
            var = self.variables[idx]
            s = catalogo_sensor(var)
            v_ini_orig = float(ventana_fis[0, idx])
            v_fin_orig = float(ventana_fis[-1, idx])
            v_fin_cf = float((1.0 - alpha) * v_fin_orig + alpha * float(perfil_fis[-1, idx]))
            delta = v_fin_cf - v_fin_orig
            if abs(delta) <= TOL_DELTA_RELATIVA * max(1.0, abs(v_fin_orig)):
                direccion = "mantener"
            elif delta > 0:
                direccion = "subir"
            else:
                direccion = "bajar"

            cambios.append(
                {
                    "variable": var,
                    "nombre": s.nombre,
                    "unidad": s.unidad,
                    "decimales": s.decimales,
                    "valor_inicial_original": round(v_ini_orig, 4),
                    "valor_final_original": round(v_fin_orig, 4),
                    "valor_final_contrafactual": round(v_fin_cf, 4),
                    "delta_final": round(delta, 4),
                    "direccion": direccion,
                }
            )
        return cambios

    def _narrar_encontrado(
        self,
        tipo_cambio: str,
        fam_orig: str,
        proc_orig: List[str],
        fam_nueva: str,
        proc_nuevo: List[str],
        alpha: float,
        cambios: List[Dict],
        atws: bool,
    ) -> str:
        partes_vars = []
        for c in cambios:
            dec = c["decimales"]
            u = f" {c['unidad']}" if c["unidad"] else " (sin unidad documentada)"
            if c["direccion"] == "mantener":
                partes_vars.append(f"{c['nombre']} ({c['variable']}) se mantuviera en {_fmt_num(c['valor_final_original'], dec)}{u}")
            else:
                verbo = "subiera" if c["direccion"] == "subir" else "bajara"
                partes_vars.append(
                    f"{c['nombre']} ({c['variable']}) {verbo} {_fmt_num(abs(c['delta_final']), dec)}{u} "
                    f"(de {_fmt_num(c['valor_final_original'], dec)} a {_fmt_num(c['valor_final_contrafactual'], dec)}{u})"
                )
        texto_vars = "; ".join(partes_vars)
        origen_txt = f"{fam_orig} [{_formato_proc(proc_orig, fam_orig)}]"
        destino_txt = f"{fam_nueva} [{_formato_proc(proc_nuevo, fam_nueva)}]"
        prefijo = "cambio de procedimiento" if tipo_cambio == "cambio_procedimiento" else "paso a abstención"
        frase = (
            f"Contrafactual ({prefijo}, k={len(cambios)}, α={alpha * 100:.0f}%): "
            f"si {texto_vars}, la recomendación cambiaría de {origen_txt} a {destino_txt}."
        )
        if atws:
            frase += f" {AVISO_ATWS}"
        return frase

    def explicar(
        self,
        serie_cruda: np.ndarray,
        instante: Optional[int] = None,
        atws: bool = False,
    ) -> Dict[str, object]:
        """Calcula la explicación contrafáctica causal sobre `serie_cruda` hasta `instante`."""
        t0 = time.perf_counter()
        arr = np.asarray(serie_cruda, dtype=np.float64)
        if arr.ndim != 2 or arr.shape[1] != self.n_vars:
            raise ValueError(f"Se esperaba serie (T, {self.n_vars}); recibido {arr.shape}.")
        if instante is not None:
            if instante < 0 or instante >= len(arr):
                raise ValueError(f"El instante {instante} está fuera de la serie de {len(arr)} filas.")
            arr = arr[: instante + 1]
        if len(arr) < TAU_MIN_S:
            raise ValueError(f"Se necesitan al menos {TAU_MIN_S} filas de datos; hay {len(arr)}.")
        if not np.all(np.isfinite(arr)):
            raise ValueError("La serie contiene valores no finitos (NaN o inf).")

        media = np.asarray(self.clasificador.media, dtype=np.float64)
        escala = np.asarray(self.clasificador.escala, dtype=np.float64)
        escalada = ((arr - media) / escala).astype(np.float32)

        idx_fin = np.array([len(arr) - 1], dtype=np.int64)
        ventana_esc = ventanas(escalada, idx_fin)[0]
        ventana_fis = ventanas(arr.astype(np.float32), idx_fin)[0]

        probs_orig = self._predecir_batch(ventana_esc[None, :, :])[0]
        fam_orig = self._recomendar_de_probs(probs_orig)
        proc_orig = mapeo_procedimiento(fam_orig, atws=atws)["procedimientos"]

        prob_orig_dict = {f: round(float(p), 6) for f, p in zip(self.clasificador.familias, probs_orig)}

        # Familias objetivo cuyo procedimiento difiera del actual, ordenadas por probabilidad original descendente
        objetivos = []
        for fam in self.perfiles.familias:
            proc_cand = mapeo_procedimiento(fam, atws=atws)["procedimientos"]
            if _es_procedimiento_distinto(fam_orig, proc_orig, fam, proc_cand):
                idx_f = list(self.clasificador.familias).index(fam)
                objetivos.append((fam, float(probs_orig[idx_f])))
        objetivos.sort(key=lambda item: (-item[1], item[0]))

        if not objetivos:
            dt_ms = round((time.perf_counter() - t0) * 1000.0, 3)
            narr = (
                f"No hay perfiles objetivo de entrenamiento cuyo procedimiento difiera de {fam_orig}."
                + (f" {AVISO_ATWS}" if atws else "")
            )
            return {
                "encontrado": False,
                "tipo_cambio": "no_encontrado",
                "familia_original": fam_orig,
                "probabilidades_originales": prob_orig_dict,
                "procedimiento_original": proc_orig,
                "familia_contrafactual": None,
                "probabilidades_contrafactuales": None,
                "procedimiento_contrafactual": None,
                "atws_activo": bool(atws),
                "num_variables": 0,
                "variables": [],
                "alpha_necesario": None,
                "cambios": [],
                "verificado": False,
                "tiempo_ms": dt_ms,
                "narrativa": narr,
                "aviso": AVISO,
            }

        rankings = {fam_obj: self._ranking_variables(ventana_esc, fam_obj) for fam_obj, _ in objetivos}

        ganador_firme = None
        ganador_abst = None

        for k in range(1, self.max_variables + 1):
            mejor_k_firme = None
            for fam_obj, _ in objetivos:
                combos = self._combinaciones_para_k(rankings[fam_obj], k)
                cand_firme, cand_abst = self._evaluar_combinaciones_k(
                    ventana_esc, fam_orig, proc_orig, fam_obj, combos, atws
                )
                if cand_firme is not None:
                    if mejor_k_firme is None or cand_firme[0] < mejor_k_firme[0]:
                        mejor_k_firme = cand_firme
                if cand_abst is not None and ganador_abst is None:
                    ganador_abst = (k, cand_abst)
            if mejor_k_firme is not None:
                ganador_firme = (k, mejor_k_firme)
                break

        elegido = ganador_firme if ganador_firme is not None else ganador_abst
        if elegido is None:
            dt_ms = round((time.perf_counter() - t0) * 1000.0, 3)
            narr = (
                f"No se encontró contrafactual cambiando hasta {self.max_variables} variables "
                f"para alterar la recomendación {fam_orig} [{_formato_proc(proc_orig, fam_orig)}]."
                + (f" {AVISO_ATWS}" if atws else "")
            )
            return {
                "encontrado": False,
                "tipo_cambio": "no_encontrado",
                "familia_original": fam_orig,
                "probabilidades_originales": prob_orig_dict,
                "procedimiento_original": proc_orig,
                "familia_contrafactual": None,
                "probabilidades_contrafactuales": None,
                "procedimiento_contrafactual": None,
                "atws_activo": bool(atws),
                "num_variables": 0,
                "variables": [],
                "alpha_necesario": None,
                "cambios": [],
                "verificado": False,
                "tiempo_ms": dt_ms,
                "narrativa": narr,
                "aviso": AVISO,
            }

        k_res, (_, combo, alpha, rec_cf, probs_cf_raw, fam_obj) = elegido
        tipo_cambio = "cambio_procedimiento" if ganador_firme is not None else "abstencion"

        # Verificación explícita re-evaluando la ventana perturbada
        ventana_verif = ventana_esc.copy()
        idx_arr = np.array(combo, dtype=np.int64)
        perfil_esc = self.perfiles.por_familia_escalado[fam_obj]
        ventana_verif[:, idx_arr] = (1.0 - alpha) * ventana_esc[:, idx_arr] + alpha * perfil_esc[:, idx_arr]
        probs_verif = self._predecir_batch(ventana_verif[None, :, :])[0]
        rec_verif = self._recomendar_de_probs(probs_verif)
        proc_cf = mapeo_procedimiento(rec_verif, atws=atws)["procedimientos"]

        verificado = bool(
            rec_verif == rec_cf
            and (
                (tipo_cambio == "cambio_procedimiento" and _es_procedimiento_distinto(fam_orig, proc_orig, rec_verif, proc_cf))
                or (tipo_cambio == "abstencion" and rec_verif == "INCIERTO")
            )
        )

        cambios = self._construir_cambios(ventana_fis, fam_obj, combo, alpha)
        narrativa = self._narrar_encontrado(
            tipo_cambio, fam_orig, proc_orig, rec_verif, proc_cf, alpha, cambios, atws
        )
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 3)

        return {
            "encontrado": True,
            "tipo_cambio": tipo_cambio,
            "familia_original": fam_orig,
            "probabilidades_originales": prob_orig_dict,
            "procedimiento_original": proc_orig,
            "familia_contrafactual": rec_verif,
            "probabilidades_contrafactuales": {
                f: round(float(p), 6) for f, p in zip(self.clasificador.familias, probs_verif)
            },
            "procedimiento_contrafactual": proc_cf,
            "atws_activo": bool(atws),
            "num_variables": int(k_res),
            "variables": [self.variables[i] for i in combo],
            "alpha_necesario": round(float(alpha), 4),
            "cambios": cambios,
            "verificado": verificado,
            "tiempo_ms": dt_ms,
            "narrativa": narrativa,
            "aviso": AVISO,
        }
