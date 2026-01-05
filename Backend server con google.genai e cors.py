import os
import uuid
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware # <--- IMPORTANTE
from pydantic import BaseModel
from google import genai
from google.genai import types

# --- CONFIGURAZIONE ---
# NOTA: Sostituisci con la tua API KEY reale. Quella nell'esempio non funzionerà.
os.environ["GEMINI_API_KEY"] = "" 

# Verifica chiave
if os.environ["GEMINI_API_KEY"] == "":
    print("ERRORE: Devi inserire una API Key valida nel codice!")

try:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
except Exception as e:
    print(f"Errore inizializzazione client: {e}")

app = FastAPI()

# --- CONFIGURAZIONE CORS (Fondamentale per il frontend) ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In produzione metti il dominio specifico, qui * va bene per test
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- MEMORIA ---
active_sessions = {} 

# --- TOOL ---
def prenota(nome: str, numero_cel: str, riassunto_richiesta: str) -> str:
    """Funzione per prenotare un appuntamento."""
    print(f"--- TOOL CHIAMATO: {nome}, {numero_cel}, {riassunto_richiesta} ---")
    return "Prenotazione confermata e inserita nel sistema."

# --- MODELLI DATI ---
class ChatRequest(BaseModel):
    session_id: str
    message: str

# --- ENDPOINTS ---
@app.get('/start')
async def start_conversation():
    session_id = str(uuid.uuid4())
    
    config = types.GenerateContentConfig(
        system_instruction="Sei una segretaria gentile. Usa il tool 'prenota' se l'utente vuole un appuntamento. Chiedi i dati uno alla volta se mancano.",
        tools=[prenota],
        temperature=0.7
    )
    
    # CORREZIONE: Uso un modello esistente e gratuito
    try:
        chat_session = client.chats.create(
            model='gemini-2.5-flash', 
            config=config
        )
        active_sessions[session_id] = chat_session
        print(f"Nuova sessione creata: {session_id}")
        return {"session_id": session_id}
    except Exception as e:
        print(f"Errore creazione chat: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post('/chat')
async def chat(request: ChatRequest):
    session_id = request.session_id
    user_message = request.message

    if session_id not in active_sessions:
        raise HTTPException(status_code=404, detail="Sessione non trovata o scaduta")
    
    chat_session = active_sessions[session_id]

    try:
        response = chat_session.send_message(user_message)
        return {"response": response.text}
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8001)