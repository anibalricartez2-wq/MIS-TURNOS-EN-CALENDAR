import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import calendar
import requests

# --- CONFIGURACIÓN ---
st.set_page_config(page_title="Rotaciones Aníbal", layout="wide")

if 'access_token' not in st.session_state:
    st.session_state.access_token = None
if 'agenda_generada' not in st.session_state:
    st.session_state.agenda_generada = None
if 'total_h' not in st.session_state:
    st.session_state.total_h = 0.0

CLIENT_ID = st.secrets["google_auth"]["client_id"]
CLIENT_SECRET = st.secrets["google_auth"]["client_secret"]
REDIRECT_URI = st.secrets["google_auth"]["redirect_uri"]

# --- FUNCIONES DE CONEXIÓN ---
def get_auth_url():
    base_url = "https://accounts.google.com/o/oauth2/v2/auth"
    params = {
        "client_id": CLIENT_ID, "redirect_uri": REDIRECT_URI,
        "response_type": "code", "scope": "https://www.googleapis.com/auth/calendar.events",
        "access_type": "offline", "prompt": "consent"
    }
    return requests.Request('GET', base_url, params=params).prepare().url

def exchange_code_for_token(code):
    token_url = "https://oauth2.googleapis.com/token"
    data = {
        "code": code, "client_id": CLIENT_ID, "client_secret": CLIENT_SECRET,
        "redirect_uri": REDIRECT_URI, "grant_type": "authorization_code"
    }
    return requests.post(token_url, data=data).json()

def calcular_horas(horario_str):
    """Calcula la duración exacta en horas desde 'HH:MM-HH:MM'."""
    try:
        ini_str, fin_str = horario_str.strip().split("-")
        fmt = "%H:%M"
        t_ini = datetime.strptime(ini_str.strip(), fmt)
        t_fin = datetime.strptime(fin_str.strip(), fmt)
        if t_fin <= t_ini:
            t_fin += timedelta(days=1)
        return (t_fin - t_ini).total_seconds() / 3600.0
    except Exception:
        return 0.0

# --- LOGUEO ---
if st.session_state.access_token is None:
    if "code" in st.query_params:
        res = exchange_code_for_token(st.query_params["code"])
        if "access_token" in res:
            st.session_state.access_token = res["access_token"]
            st.query_params.clear()
            st.rerun()
    st.title("📅 Sistema de Turnos")
    st.link_button("🔑 Conectar con Google Calendar", get_auth_url())
    st.stop()

# --- INTERFAZ ---
st.title("🔄 Generador de Rotaciones y Pronósticos")
st.success("✅ Conectado")

col1, col2 = st.columns([1, 1.2])

with col1:
    modo = st.radio(
        "Seleccioná el tipo de carga:",
        ["Rotación por Ciclo", "Turnos de Pronósticos"],
        horizontal=True
    )

    if modo == "Rotación por Ciclo":
        st.subheader("1. Configurar Ciclo")
        fecha_inicio = st.date_input("¿Qué día inicia la rotación?", value=datetime.now(), key="fecha_fija")
        dias_a_proyectar = st.number_input("¿Cuántos días generar?", value=30, min_value=1)
        
        patron_input = st.text_input("Patrón (ej: MMTTFF)", "MMTTFF")
        patron = patron_input.upper().replace(" ", "").replace(",", "")

        st.subheader("2. Horarios")
        h_m = st.text_input("Mañana (M)", "06:30-13:30")
        h_t = st.text_input("Tarde (T)", "13:30-21:00")
        h_n = st.text_input("Noche (N)", "23:00-07:00")

        if st.button("⚡ Generar Vista Previa", type="secondary", use_container_width=True):
            lista_final = []
            total_horas = 0.0
            
            for i in range(dias_a_proyectar):
                fecha_actual = fecha_inicio + timedelta(days=i)
                letra = patron[i % len(patron)]
                
                info_dia = {
                    "Fecha": fecha_actual.strftime("%Y-%m-%d"),
                    "Día": fecha_actual.strftime("%d/%m"),
                    "Turno": "Franco" if letra == 'F' else "Vacaciones" if letra == 'V' else f"Turno {letra}",
                    "Horario": "---",
                    "Subir": False
                }

                if letra in ['M', 'T', 'N']:
                    horario = h_m if letra == 'M' else h_t if letra == 'T' else h_n
                    info_dia["Horario"] = horario
                    info_dia["Subir"] = True
                    total_horas += calcular_horas(horario)
                elif letra == 'V':
                    info_dia["Horario"] = "Todo el día"
                    info_dia["Subir"] = True

                lista_final.append(info_dia)
            
            st.session_state.agenda_generada = lista_final
            st.session_state.total_h = total_horas

    else:
        st.subheader("1. Carga Masiva de Pronósticos")
        c_p1, c_p2 = st.columns(2)
        with c_p1:
            h_prono_m = st.text_input("Horario Mañana (M)", "06:00-15:00")
        with c_p2:
            h_prono_t = st.text_input("Horario Tarde (T)", "19:30-23:30")

        st.divider()
        hoy = datetime.now()
        c_mes, c_anio = st.columns(2)
        with c_mes:
            meses = {
                1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril",
                5: "Mayo", 6: "Junio", 7: "Julio", 8: "Agosto",
                9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre"
            }
            mes_sel = st.selectbox("Mes", list(meses.keys()), index=hoy.month - 1, format_func=lambda x: meses[x])
        with c_anio:
            anio_sel = st.number_input("Año", min_value=2024, max_value=2035, value=hoy.year, step=1)

        cant_dias = calendar.monthrange(int(anio_sel), int(mes_sel))[1]
        opciones_dias = list(range(1, cant_dias + 1))

        dias_m = st.multiselect(
            f"🌅 Días de MAÑANA (M - {h_prono_m})",
            options=opciones_dias,
            placeholder="Seleccioná todos los días de mañana..."
        )
        dias_t = st.multiselect(
            f"🌆 Días de TARDE (T - {h_prono_t})",
            options=opciones_dias,
            placeholder="Seleccioná todos los días de tarde..."
        )

        repetidos = set(dias_m).intersection(set(dias_t))
        if repetidos:
            st.warning(f"⚠️ Atencion: marcaste en ambos turnos los días: {sorted(list(repetidos))}")

        if st.button("⚡ Generar Vista Previa de Pronósticos", type="secondary", use_container_width=True):
            lista_prono = []
            total_horas = 0.0

            for d in sorted(dias_m):
                f = datetime(int(anio_sel), int(mes_sel), d)
                lista_prono.append({
                    "Fecha": f.strftime("%Y-%m-%d"),
                    "Día": f.strftime("%d/%m"),
                    "Turno": "Pronóstico Mañana",
                    "Horario": h_prono_m,
                    "Subir": True
                })
                total_horas += calcular_horas(h_prono_m)

            for d in sorted(dias_t):
                f = datetime(int(anio_sel), int(mes_sel), d)
                lista_prono.append({
                    "Fecha": f.strftime("%Y-%m-%d"),
                    "Día": f.strftime("%d/%m"),
                    "Turno": "Pronóstico Tarde",
                    "Horario": h_prono_t,
                    "Subir": True
                })
                total_horas += calcular_horas(h_prono_t)

            # Ordenamos cronológicamente
            lista_prono.sort(key=lambda x: (x["Fecha"], x["Horario"]))
            st.session_state.agenda_generada = lista_prono
            st.session_state.total_h = total_horas

# --- VISTA PREVIA Y SUBIDA ---
if st.session_state.agenda_generada:
    with col2:
        st.subheader("3. Vista Previa")
        df = pd.DataFrame(st.session_state.agenda_generada)
        
        def color_turnos(val):
            val_str = str(val)
            if 'Turno M' in val_str: return 'background-color: #e3f2fd'
            if 'Turno T' in val_str: return 'background-color: #fffde7'
            if 'Turno N' in val_str: return 'background-color: #fff3e0'
            if 'Pronóstico Mañana' in val_str: return 'background-color: #e0f7fa'
            if 'Pronóstico Tarde' in val_str: return 'background-color: #f3e5f5'
            if 'Franco' in val_str: return 'background-color: #fafafa; color: #9e9e9e'
            if 'Vacaciones' in val_str: return 'background-color: #e8f5e9'
            return ''

        st.dataframe(
            df.drop(columns=['Subir']).style.map(color_turnos, subset=['Turno']),
            use_container_width=True,
            height=450
        )
        st.metric("Total Horas", f"{st.session_state.total_h:.1f} hs")

        if st.button("🚀 SUBIR A GOOGLE CALENDAR", type="primary", use_container_width=True):
            headers = {"Authorization": f"Bearer {st.session_state.access_token}"}
            exitos = 0
            with st.spinner("Subiendo..."):
                for dia in st.session_state.agenda_generada:
                    if dia["Subir"]:
                        if "Vacaciones" in dia["Turno"]:
                            body = {
                                "summary": "🌴 VACACIONES",
                                "start": {"date": dia["Fecha"]},
                                "end": {"date": (datetime.strptime(dia["Fecha"], "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")}
                            }
                        else:
                            ini, fin = [x.strip() for x in dia["Horario"].split("-")]
                            f_ini = datetime.strptime(f"{dia['Fecha']} {ini}", "%Y-%m-%d %H:%M")
                            f_fin = datetime.strptime(f"{dia['Fecha']} {fin}", "%Y-%m-%d %H:%M")
                            if f_fin <= f_ini:
                                f_fin += timedelta(days=1)

                            body = {
                                "summary": dia["Turno"],
                                "start": {"dateTime": f_ini.strftime("%Y-%m-%dT%H:%M:00"), "timeZone": "America/Argentina/Catamarca"},
                                "end": {"dateTime": f_fin.strftime("%Y-%m-%dT%H:%M:00"), "timeZone": "America/Argentina/Catamarca"}
                            }
                        
                        r = requests.post("https://www.googleapis.com/calendar/v3/calendars/primary/events", 
                                          json=body, headers=headers)
                        if r.status_code == 200:
                            exitos += 1
                
                st.balloons()
                st.success(f"¡Listo! Se cargaron {exitos} eventos en tu calendario.")
