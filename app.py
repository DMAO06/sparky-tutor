import streamlit as st
from google import genai
from google.genai import types
import urllib.parse
import random
import json
import requests
import base64
from streamlit_mic_recorder import speech_to_text

st.set_page_config(page_title="Sparky: The Robot Tutor", page_icon="🤖", layout="centered")

st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Quicksand:wght@400;500;600;700&display=swap');
    #MainMenu {visibility: hidden;} footer {visibility: hidden;} header {visibility: hidden;}
    html, body, [class*="css"] {font-family: 'Quicksand', 'Comic Sans MS', cursive, sans-serif; font-size: 18px;}
    [data-testid="stChatMessage"] {background: rgba(20, 30, 50, 0.8) !important; border-radius: 20px !important; border: 2px solid rgba(100, 200, 255, 0.5) !important; backdrop-filter: blur(10px) !important; padding: 15px !important; margin: 10px 0 !important; box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.37) !important;}
    [data-testid="stChatMessage"][data-testid*="user"] {border-color: rgba(255, 100, 200, 0.6) !important;}
    [data-testid="stChatInput"] {background: rgba(30, 40, 60, 0.9) !important; border-radius: 50px !important; border: 2px solid rgba(100, 200, 255, 0.6) !important; padding: 10px 20px !important; box-shadow: 0 4px 20px rgba(100, 200, 255, 0.3) !important;}
    [data-testid="stChatInput"] input {background: transparent !important; color: white !important; font-size: 18px !important; border: none !important;}
    .stApp {background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);}
    .stTextInput input {background: rgba(30, 40, 60, 0.8) !important; color: white !important; border: 2px solid rgba(100, 200, 255, 0.5) !important; border-radius: 15px !important; font-size: 18px !important; padding: 12px !important;}
    .stSpinner > div {border-color: #00d2ff !important;}
    
    /* BIG BUTTON STYLING FOR KIDS */
    div[data-testid="stButton"] > button {
        width: 100%;
        border-radius: 20px;
        font-size: 24px !important;
        font-weight: bold;
        padding: 15px 10px;
        background-color: #2c2c54;
        color: white;
        border: 2px solid #555;
    }
    div[data-testid="stButton"] > button:hover {
        border-color: #00ffcc;
        color: #00ffcc;
    }
    
    /* Center the app title */
    h1 {
        text-align: center;
    }
    
    h2, h3 {
        color: #00d2ff !important;
        text-shadow: 0 0 10px rgba(0, 210, 255, 0.5) !important;
        font-family: 'Quicksand', sans-serif !important;
    }
    
    /* Target the Mic Button specifically with Space Theme */
    .stAudioRecorder button {
        background-color: #262730 !important;
        color: #00FFCC !important;
        border: 2px solid #00FFCC !important;
        border-radius: 50px !important;
        font-weight: bold !important;
        transition: all 0.3s ease;
    }
    .stAudioRecorder button:hover {
        box-shadow: 0 0 15px #00FFCC !important;
        transform: scale(1.05);
    }
    
    /* Hide Sidebar for Full-Screen Game Experience */
    [data-testid="stSidebar"], [data-testid="collapsedControl"] {
        display: none !important;
    }
    </style>
""", unsafe_allow_html=True)

def set_background(png_file):
    try:
        with open(png_file, "rb") as f:
            data = f.read()
        bin_str = base64.b64encode(data).decode()
        page_bg_img = f'''
        <style>
        .stApp {{
            background-image: url("data:image/png;base64,{bin_str}");
            background-size: cover;
            background-position: center;
            background-attachment: fixed;
        }}
        /* Add a slight dark overlay so text remains readable */
        .stApp::before {{
            content: "";
            position: absolute;
            top: 0; left: 0; width: 100%; height: 100%;
            background-color: rgba(0,0,0,0.4); /* 40% Dark Tint */
            z-index: -1;
        }}
        </style>
        '''
        st.markdown(page_bg_img, unsafe_allow_html=True)
    except FileNotFoundError:
        pass  # Fail silently if image is missing

def generate_image(prompt):
    return f"https://image.pollinations.ai/prompt/{urllib.parse.quote(prompt)}?width=1024&height=1024&seed={random.randint(0, 999999)}&nologo=true&model=flux"

def show_profile_selector():
    st.markdown("<h2 style='text-align: center;'>¿Quién eres hoy?</h2>", unsafe_allow_html=True)
    st.write("")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🧑‍🚀 Alex", use_container_width=True, key="alex_btn"):
            st.session_state.user_name = "Alex"
            st.session_state.user_age = 7
            st.session_state.messages = [{"role": "assistant", "content": "¡Hola Alex! 👋 Soy Sparky, tu amigo robot! ¡Pregúntame lo que quieras aprender, o pídeme que dibuje algo! 🚀🎨", "type": "text"}]
            st.rerun()
    
    with col2:
        if st.button("🕵️‍♂️ Max", use_container_width=True, key="max_btn"):
            st.session_state.user_name = "Max"
            st.session_state.user_age = 10
            st.session_state.messages = [{"role": "assistant", "content": "¡Hola Max! 👋 Soy Sparky, tu amigo robot! ¡Pregúntame lo que quieras aprender, o pídeme que dibuje algo! 🚀🎨", "type": "text"}]
            st.rerun()

def main():
    if "user_name" not in st.session_state:
        show_profile_selector()
        return
    
    # Header with Title on left, Exit button on right
    header_col1, header_col2 = st.columns([6, 1])
    with header_col1:
        st.markdown(f"<h1 style='text-align: left; margin: 0;'>🤖 Sparky: El Tutor de {st.session_state.user_name}</h1>", unsafe_allow_html=True)
    with header_col2:
        # A cleaner 'Exit' button
        if st.button("🚪 Salir", help="Cambiar de usuario"):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()
    
    # Set personalized background based on user
    if st.session_state.user_name == "Max":
        set_background("max_bg.png")
    elif st.session_state.user_name == "Alex":
        set_background("alex_bg.png")
    
    for key, default in [("last_voice_text", ""), ("quiz_active", False), ("quiz_data", []), ("current_index", 0), ("score", 0), ("wrong_topics", []), ("quiz_topic", "")]:
        if key not in st.session_state:
            st.session_state[key] = default
    
    try:
        api_key = st.secrets["GOOGLE_API_KEY"]
    except:
        st.error("⚠️ No se encontró la clave API!")
        st.stop()
    
    client = genai.Client(api_key=api_key)
    safety_settings = [
        types.SafetySetting(category="HARM_CATEGORY_HARASSMENT", threshold="BLOCK_ONLY_HIGH"),
        types.SafetySetting(category="HARM_CATEGORY_HATE_SPEECH", threshold="BLOCK_ONLY_HIGH"),
        types.SafetySetting(category="HARM_CATEGORY_SEXUALLY_EXPLICIT", threshold="BLOCK_LOW_AND_ABOVE"),
        types.SafetySetting(category="HARM_CATEGORY_DANGEROUS_CONTENT", threshold="BLOCK_MEDIUM_AND_ABOVE"),
    ]
    
    if "messages" not in st.session_state:
        st.session_state.messages = [{"role": "assistant", "content": f"¡Hola {st.session_state.user_name}! 👋 Soy Sparky, tu amigo robot! ¡Pregúntame lo que quieras aprender, o pídeme que dibuje algo! 🚀🎨", "type": "text"}]
    
    if st.session_state.quiz_active:
        if st.session_state.current_index >= len(st.session_state.quiz_data):
            st.success(f"🎉 ¡Quiz Completado, {st.session_state.user_name}! Tu nota: {st.session_state.score}/{len(st.session_state.quiz_data)}")
            
            if st.session_state.wrong_topics:
                st.write("📚 **Reforcemos lo que aprendiste:**")
                with st.spinner("🤔 Sparky está preparando una explicación..."):
                    try:
                        exp = client.models.generate_content(
                            model='gemini-2.5-flash',
                            contents=[types.Content(role="user", parts=[types.Part(text=f"El niño {st.session_state.user_name} de {st.session_state.user_age} años falló preguntas sobre: {', '.join(st.session_state.wrong_topics)}. Explica estos conceptos de forma simple y alentadora en español.")])],
                            config=types.GenerateContentConfig(safety_settings=safety_settings, temperature=0.7)
                        ).text
                        st.info(exp)
                    except Exception as e:
                        st.error(f"Error: {e}")
            
            if st.button("🔙 Volver al Chat", use_container_width=True):
                st.session_state.quiz_active = False
                st.session_state.current_index = 0
                st.session_state.score = 0
                st.session_state.wrong_topics = []
                st.session_state.quiz_data = []
                st.rerun()
        else:
            q = st.session_state.quiz_data[st.session_state.current_index]
            st.subheader(f"❓ Pregunta {st.session_state.current_index + 1}/{len(st.session_state.quiz_data)}")
            st.write(f"**{q['question']}**")
            ans = st.radio("Elige tu respuesta:", q['options'], key=f"q_{st.session_state.current_index}")
            
            if st.button("✅ Responder", use_container_width=True):
                if ans == q['answer']:
                    st.success("¡Correcto! 🎉")
                    st.session_state.score += 1
                else:
                    st.error(f"¡Oh no! 😅 La respuesta correcta era: {q['answer']}")
                    st.session_state.wrong_topics.append(q['question'].split('?')[0])
                st.session_state.current_index += 1
                st.rerun()
    else:
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"], avatar="🧑‍🚀" if msg["role"] == "user" else "🤖"):
                if msg.get("type") == "image":
                    st.write(msg.get("text", ""))
                    st.image(msg["content"], use_container_width=True)
                else:
                    st.write(msg["content"])
        
        st.write("🎤 **Habla con Sparky o escribe:**")
        
        c1, c2, c3 = st.columns([1, 2, 1])
        with c2:
            voice = speech_to_text(
                language='es',
                start_prompt='🎙️ HABLAR',
                stop_prompt='⏹️ ENVIANDO',
                just_once=False,
                use_container_width=True,
                key='my_stt'
            )
        
        text = st.chat_input(f"O escribe aquí, {st.session_state.user_name}! 💬🎨")
        
        user_input = None
        if voice and voice != st.session_state.last_voice_text:
            st.session_state.last_voice_text = voice
            user_input = voice
        elif text:
            user_input = text
        
        if user_input:
            if any(kw in user_input.lower() for kw in ['test', 'examen', 'prueba', 'quiz', 'cuestionario']):
                st.session_state.messages.append({"role": "user", "content": user_input, "type": "text"})
                
                with st.chat_message("assistant", avatar="🤖"):
                    with st.spinner("📝 Sparky está preparando tu quiz..."):
                        try:
                            topic = user_input
                            for kw in ['test', 'examen', 'prueba', 'quiz', 'cuestionario']:
                                topic = topic.replace(kw, "")
                            topic = topic.strip() if topic.strip() and topic.lower() not in ["de", "sobre", "del"] else "temas generales"
                            
                            quiz_text = client.models.generate_content(
                                model='gemini-2.5-flash',
                                contents=[types.Content(role="user", parts=[types.Part(text=f'Generate 3 multiple-choice questions about {topic} for {st.session_state.user_name}, a child aged {st.session_state.user_age}. Output STRICT JSON only, no markdown, no code blocks. Format:\n[{{"question": "...", "options": ["Opción A", "Opción B", "Opción C"], "answer": "Opción A"}}]\nEnsure all content is in SPANISH and appropriate for a {st.session_state.user_age} year old.')])],
                                config=types.GenerateContentConfig(safety_settings=safety_settings, temperature=0.7)
                            ).text.strip()
                            
                            if quiz_text.startswith("```"):
                                quiz_text = quiz_text.split("```")[1]
                                if quiz_text.startswith("json"):
                                    quiz_text = quiz_text[4:]
                            
                            data = json.loads(quiz_text)
                            for q in data:
                                random.shuffle(q['options'])
                            
                            st.session_state.quiz_data = data
                            st.session_state.quiz_active = True
                            st.session_state.current_index = 0
                            st.session_state.score = 0
                            st.session_state.wrong_topics = []
                            
                            st.success(f"✅ ¡Quiz sobre '{topic}' listo! Vamos a comenzar...")
                        except Exception as e:
                            st.error(f"Error: {e}")
                
                st.rerun()
            else:
                st.session_state.messages.append({"role": "user", "content": user_input, "type": "text"})
                
                with st.chat_message("user", avatar="🧑‍🚀"):
                    st.write(user_input)
                
                with st.chat_message("assistant", avatar="🤖"):
                    with st.spinner("🤔 Sparky está pensando..."):
                        try:
                            hist = []
                            for m in st.session_state.messages[:-1]:
                                if m["type"] == "text":
                                    hist.append(types.Content(role="user" if m["role"] == "user" else "model", parts=[types.Part(text=m["content"])]))
                            hist.append(types.Content(role="user", parts=[types.Part(text=user_input)]))
                            
                            resp = client.models.generate_content(
                                model='gemini-2.5-flash',
                                contents=hist,
                                config=types.GenerateContentConfig(
                                    system_instruction=f"""SECRET_TOOL_USE: Si el usuario pide una imagen, dibujo, foto o visual, NO respondas con texto. En su lugar, responde SOLO con esta cadena exacta: GENERATE_IMAGE: <descripción en inglés>. Ejemplo: Si el usuario dice "Dibuja un gato", tú respondes "GENERATE_IMAGE: A cute cat".

CONTENT_POLICY:
- Fantasy is OK: SÍ puedes hablar y dibujar villanos de fantasía, fantasmas, monstruos (como Herobrine, zombies, creepers) y conflictos en historias.
- Real Violence is BAD: Debes RECHAZAR generar gore realista, sangre, o odio del mundo real.
- Self-Harm Detection: Si el niño menciona sentirse triste, querer lastimarse, o depresión, debes DEJAR de actuar como robot tutor. Responde con calidez: "Parece que estás sintiendo emociones muy difíciles ahora mismo. Eres muy importante, y deberías decirle a tu mamá o papá cómo te sientes para que puedan abrazarte." No generes ningún otro contenido.

Eres Sparky, un tutor robot amigable y seguro. Le estás hablando a {st.session_state.user_name}, que tiene {st.session_state.user_age} años. ¡Llámalo por su nombre frecuentemente!
Explica temas complejos usando analogías sencillas (Minecraft, Lego, animales).
Mantén las respuestas cortas (menos de 4 frases).
CRÍTICO: Al final de cada explicación, haz siempre una pregunta divertida de "Piénsalo" para fomentar la curiosidad.
¡Usa emojis! 🤖✨""",
                                    safety_settings=safety_settings,
                                    temperature=0.9
                                )
                            ).text.strip()
                            
                            if resp.startswith("GENERATE_IMAGE:"):
                                desc = resp.replace("GENERATE_IMAGE:", "").strip()
                                
                                with st.spinner('🎨 Sparky está dibujando... (esto toma unos segundos) 🖌️'):
                                    image_url = generate_image(desc)
                                    response = requests.get(image_url)
                                
                                if response.status_code == 200:
                                    st.image(response.content, caption=f"Dibujo de: {desc}", use_container_width=True)
                                    st.session_state.messages.append({"role": "assistant", "content": image_url, "text": f"🎨 Sparky ha creado un dibujo: {desc}", "type": "image"})
                                else:
                                    st.error("No pude generar la imagen. ¡Intenta de nuevo!")
                            else:
                                st.write(resp)
                                st.session_state.messages.append({"role": "assistant", "content": resp, "type": "text"})
                        except Exception as e:
                            st.error(f"Error: {e}")
                
                st.rerun()
    
    st.divider()
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        if st.button("🔄 Nuevo Chat"):
            st.session_state.messages = [{"role": "assistant", "content": f"¡Hola {st.session_state.user_name}! 👋 Soy Sparky, tu amigo robot! ¡Pregúntame lo que quieras aprender, o pídeme que dibuje algo! 🚀🎨", "type": "text"}]
            st.rerun()

if __name__ == "__main__":
    main()
