import requests
import threading
import time
from PyQt6.QtCore import QObject, pyqtSignal

BASE_URL = "http://localhost:21465/api"
SESSION_NAME = "zenseguros"

class WhatsAppSignals(QObject):
    status_changed = pyqtSignal(str)
    qr_code_ready = pyqtSignal(str)

class WhatsAppClient:
    def __init__(self):
        self.signals = WhatsAppSignals()
        self.is_connected = False
        self.token_oficial = None
        self.senhas_para_testar = ["THISISMYSECURETOKEN", "ZenSeguros2026"]

    def start_background(self):
        thread = threading.Thread(target=self._conectar_servidor, daemon=True)
        thread.start()

    def _conectar_servidor(self):
        self.signals.status_changed.emit("Conectando ao motor local...")
        conectou = False
        
        for senha in self.senhas_para_testar:
            try:
                token_url = f"{BASE_URL}/{SESSION_NAME}/{senha}/generate-token"
                resp_token = requests.post(token_url)
                
                if resp_token.status_code not in [200, 201]:
                    continue 
                    
                dados_token = resp_token.json()
                token_gerado = dados_token.get("token")
                
                if not token_gerado:
                    continue

                self.token_oficial = token_gerado
                headers = {"Authorization": f"Bearer {self.token_oficial}"}

                start_url = f"{BASE_URL}/{SESSION_NAME}/start-session"
                payload = {"waitQrCode": True} 
                
                resp_sessao = requests.post(start_url, headers=headers, json=payload).json()
                
                status_str = str(resp_sessao.get("status", "")).upper()
                qr_base64 = resp_sessao.get("qrcode")
                
                if qr_base64 or status_str == "QRCODE":
                    if qr_base64 and "," in qr_base64:
                        qr_base64 = qr_base64.split(",")[1]
                        
                    self.is_connected = False
                    self.signals.qr_code_ready.emit(qr_base64)
                    self.signals.status_changed.emit("📱 Aguardando leitura do QR Code...")
                    conectou = True
                    
                    while not self.is_connected:
                        time.sleep(3)
                        try:
                            check_url = f"{BASE_URL}/{SESSION_NAME}/status-session"
                            check_resp = requests.get(check_url, headers=headers).json()
                            status_now = str(check_resp.get("status", "")).upper()
                            
                            if status_now in ["CONNECTED", "ISLOGGED", "SUCCESS", "INCHAT"]:
                                self.is_connected = True
                                self.signals.status_changed.emit("✅ WhatsApp Conectado e Pronto!")
                                break
                        except Exception:
                            pass
                    break
                    
                elif status_str in ["CONNECTED", "SUCCESS", "ISLOGGED"]:
                    self.is_connected = True
                    self.signals.status_changed.emit("✅ WhatsApp Conectado e Pronto!")
                    conectou = True
                    break
                    
                else:
                    self.signals.status_changed.emit(f"⚠️ Status inesperado: {status_str}")
                    conectou = True
                    break

            except requests.exceptions.ConnectionError:
                self.signals.status_changed.emit("❌ O servidor do WPPConnect não está rodando!")
                return
            except Exception as e:
                self.signals.status_changed.emit(f"❌ Erro interno: {e}")
                return
                
        if not conectou:
            self.signals.status_changed.emit("❌ Erro: Nenhuma senha gerou um token válido.")

    def obter_grupos_conectados(self):
        if not self.is_connected or not self.token_oficial:
            return []
            
        try:
            url = f"{BASE_URL}/{SESSION_NAME}/all-groups"
            headers = {"Authorization": f"Bearer {self.token_oficial}"}
            resposta = requests.get(url, headers=headers).json()
            
            if isinstance(resposta, list):
                grupos_brutos = resposta
            else:
                grupos_brutos = resposta.get("response", [])
                
            lista_formatada = []
            
            for g in grupos_brutos:
                nome = g.get("name", "Grupo sem nome")
                jid_obj = g.get("id", "")
                
                if isinstance(jid_obj, dict):
                    jid = jid_obj.get("_serialized", "")
                else:
                    jid = str(jid_obj)
                
                if jid and "g.us" in jid:
                    lista_formatada.append({"nome": nome, "jid": jid})
                    
            lista_formatada.sort(key=lambda x: x["nome"])
            return lista_formatada
            
        except Exception as e:
            print(f"Erro ao buscar grupos: {e}")
            return []

    def enviar_mensagem(self, jid_destino, texto):
        if not self.is_connected or not self.token_oficial:
            return False
            
        try:
            url = f"{BASE_URL}/{SESSION_NAME}/send-message"
            headers = {"Authorization": f"Bearer {self.token_oficial}"}
            
            is_group = "g.us" in jid_destino
            numero_limpo = jid_destino.replace("@g.us", "").replace("@s.whatsapp.net", "").replace("@c.us", "")
            
            payload = {
                "phone": numero_limpo,
                "message": texto,
                "isGroup": is_group
            }
            
            resposta = requests.post(url, headers=headers, json=payload).json()
            return str(resposta.get("status", "")).upper() == "SUCCESS"
            
        except Exception as e:
            print(f"Erro ao enviar WPP: {e}")
            return False

    def enviar_arquivo_pdf(self, jid_destino, base64_data, filename, mensagem=""):
        """Envia um arquivo PDF codificado em Base64 para o WhatsApp"""
        if not self.is_connected or not self.token_oficial:
            return False
            
        try:
            url = f"{BASE_URL}/{SESSION_NAME}/send-file-base64"
            headers = {"Authorization": f"Bearer {self.token_oficial}"}
            
            is_group = "g.us" in jid_destino
            numero_limpo = jid_destino.replace("@g.us", "").replace("@s.whatsapp.net", "").replace("@c.us", "")
            
            payload = {
                "phone": numero_limpo,
                "base64": f"data:application/pdf;base64,{base64_data}",
                "filename": filename,
                "caption": mensagem,
                "message": mensagem, 
                "isGroup": is_group
            }
            
            resposta = requests.post(url, headers=headers, json=payload).json()
            return str(resposta.get("status", "")).upper() == "SUCCESS"
            
        except Exception as e:
            print(f"Erro ao enviar PDF via WPP: {e}")
            return False