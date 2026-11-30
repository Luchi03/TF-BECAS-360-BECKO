# BECAS 360 · Evaluador de compatibilidad con becas de maestría
# Usa el árbol de decisión entrenado en Colab (Becas360_ML.ipynb, sección 10: modelo.joblib)
import joblib
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Becas 360 · ¿A qué becas calificas?", page_icon="🦉", layout="centered")

@st.cache_resource
def cargar():
    return joblib.load("modelo.joblib")

paquete = cargar()
modelo, PISTAS, CATALOGO = paquete["modelo"], paquete["pistas"], paquete["catalogo"]

# Requisitos que el modelo no revisa: se muestran como aviso
AVISOS = {
    "B01": "Revisa también el límite de ingresos de PRONABEC (S/ 7 910 según el catálogo).",
    "B03": "No piden examen de inglés al postular; el IELTS se pide si te seleccionan.",
    "B04": "Pide inglés avanzado (TOEFL iBT 90).",
    "B05": "Pide inglés avanzado y que tu bachiller tenga 6 años de antigüedad como máximo.",
}
MERITO = {"Décimo superior": 3, "Quinto superior": 2, "Tercio superior": 1, "Ninguno / no lo sé": 0}

def motivo(fila, compatible):
    """Explica la respuesta con las mismas preguntas que hace el árbol."""
    if compatible:
        return "Cumples la experiencia, el grado y el rendimiento que pide esta beca."
    if fila["experiencia_anios"] <= 1.95:
        return "Te falta experiencia: esta beca pide al menos 2 años de trabajo."
    if fila["tiene_bachiller"] == 0:
        return "Necesitas el grado de bachiller para postular."
    if fila["rend_num"] == 0 and fila["req_tercio"] == 1:
        return "Esta beca pide estar en el tercio superior de tu promoción."
    return "No cumples los requisitos que evalúa el modelo."

def evaluar(perfil):
    """Arma una fila por beca (perfil + requisitos) y le pregunta al modelo."""
    filas = pd.DataFrame([{**perfil, **{k: v for k, v in req.items() if k != "beca"}} for req in CATALOGO.values()])[PISTAS]
    pred = modelo.predict(filas)
    return [(bid, req["beca"], int(p), motivo(f, p == 1)) for (bid, req), p, (_, f) in zip(CATALOGO.items(), pred, filas.iterrows())]

# ---------- Pantalla ----------
st.title("🦉 ¿A qué becas de maestría calificas?")
st.write("Responde cinco preguntas y el modelo de Becas 360 te dice con cuáles de 4 becas en el extranjero eres compatible.")

with st.form("perfil"):
    situacion = st.selectbox("Situación académica", ["Bachiller", "Titulado/Licenciado", "Últimos ciclos (aún sin bachiller)"])
    anios_bach = st.number_input("¿Hace cuántos años obtuviste el bachiller?", min_value=0, max_value=40, value=2,
                                 help="Si aún no lo tienes, deja cualquier valor: no se usa.")
    merito = st.selectbox("Orden de mérito al egresar", list(MERITO))
    experiencia = st.number_input("Años de experiencia laboral desde que egresaste", min_value=0.0, max_value=40.0, value=2.0, step=0.5)
    ingreso = st.number_input("Ingreso mensual (S/)", min_value=0, max_value=50000, value=1700, step=100)
    enviado = st.form_submit_button("Ver mis becas")

if enviado:
    tiene_bach = 0 if situacion.startswith("Últimos") else 1
    perfil = {
        "rend_num": MERITO[merito],
        "tiene_bachiller": tiene_bach,
        "anios_desde_bachiller": anios_bach if tiene_bach else -1,      # -1 = sin bachiller, igual que en Colab
        "tiene_titulo": 1 if situacion.startswith("Titulado") else 0,
        "trabaja": 1 if experiencia > 0 else 0,
        "experiencia_anios": experiencia,
        "ingreso_mensual": ingreso,
    }
    resultados = sorted(evaluar(perfil), key=lambda r: -r[2])
    n = sum(r[2] for r in resultados)
    if n:
        st.success(f"Eres compatible con {n} de las 4 becas.")
    else:
        st.warning("Por ahora no eres compatible con ninguna de las 4 becas. Abajo ves qué te falta.")
    for bid, nombre, comp, texto in resultados:
        with st.container(border=True):
            st.markdown(f"**{nombre}**  \n{'✅ Compatible' if comp else '❌ Aún no compatible'}")
            st.write(texto)
            st.caption("ℹ️ " + AVISOS[bid])
    st.caption("El resultado orienta, no decide: confirma siempre los requisitos en las bases oficiales de cada beca.")
