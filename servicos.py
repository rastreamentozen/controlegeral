import requests
import gspread
import urllib.parse
from datetime import datetime

HINOVA_URL_AUTH = "https://api.hinova.com.br/api/sga/v2/usuario/autenticar"
HINOVA_URL_BUSCA_VEICULO = "https://api.hinova.com.br/api/sga/v2/veiculo/buscar"
HINOVA_URL_EMITIR_TERMO = "https://api.hinova.com.br/api/sga/v2/termo/emitir"
HINOVA_USER = "victor rodrigues"
HINOVA_PASS = "ZEN0102"
HINOVA_ASSOC_TOKEN = "0b5909cc3d1c59e72ba18bee1c076cbe5282715d8385c5052af72f9700015081d89f6eddbe8aba64ec672b02b2c67fc8aad2949da115ba318622c034cbc5920fe98aed11f1c65b0ff1dc418f5726c6f24890c28f5c667118dce35c7c364fa54b"
TOKEN_SESSAO_HINOVA = ""

SHEET_ID_HOT = "16FNh-nScw5z-RwuGK1dFWqwIciMfJ2ZSpDBSIVzTv80"
SHEET_ID_WARM = "1a88TtkkQrN8uwQ3fqkqtO1L2xGn9zTfogJg_cnggk-o"
SHEET_ID_COLD = "1Eo1dk1HZxVu5ED_LmuaXexwGcGaRCd6n2b18Zf_nmco"
SHEET_ID_TECNICOS = "1yrYwyE0iy4aYKHEthMxPF3rOUiygfQkSLqXBzIGtK4I"

_CACHE_VOLUNTARIOS = {}

def get_col_letter(col_idx):
    letra = ""
    while col_idx > 0:
        col_idx, remainder = divmod(col_idx - 1, 26)
        letra = chr(65 + remainder) + letra
    return letra

def autenticar_hinova():
    global TOKEN_SESSAO_HINOVA
    payload = {"usuario": HINOVA_USER, "senha": HINOVA_PASS}
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {HINOVA_ASSOC_TOKEN}"}
    try:
        res = requests.post(HINOVA_URL_AUTH, json=payload, headers=headers, timeout=60)
        dados = res.json()
        if "token_usuario" in dados: 
            TOKEN_SESSAO_HINOVA = dados["token_usuario"]
            return True
        elif "token" in dados:
            TOKEN_SESSAO_HINOVA = dados["token"]
            return True
    except: pass
    return False

def carregar_dicionario_voluntarios():
    global _CACHE_VOLUNTARIOS
    if _CACHE_VOLUNTARIOS: return _CACHE_VOLUNTARIOS
    try:
        gc = obter_cliente_gspread()
        dados = gc.open_by_key(SHEET_ID_HOT).worksheet("Voluntarios").get_all_values()[1:] 
        _CACHE_VOLUNTARIOS = {str(linha[0]): str(linha[1]) for linha in dados if len(linha) > 1}
    except: _CACHE_VOLUNTARIOS = {}
    return _CACHE_VOLUNTARIOS

def traduzir_codigo_voluntario(codigo_alvo):
    codigo_str = str(codigo_alvo).strip()
    mapa = carregar_dicionario_voluntarios()
    return mapa.get(codigo_str, f"CÓDIGO {codigo_alvo}")

def buscar_dados_veiculo_sga(termo_busca):
    global TOKEN_SESSAO_HINOVA
    if not TOKEN_SESSAO_HINOVA: autenticar_hinova()
    headers = {"Authorization": f"Bearer {TOKEN_SESSAO_HINOVA}", "Content-Type": "application/json"}
    termo = termo_busca.replace(" ", "").upper()
    placa_consultar = termo.split("/")[0] if "/" in termo else termo
    resultado = {"nome": "", "chassi": "", "placa": placa_consultar, "valor_fipe": 0.0, "nome_voluntario": "", "endereco": "", "cep": ""}

    try:
        res_veic = requests.get(f"{HINOVA_URL_BUSCA_VEICULO}/{placa_consultar}/placa", headers=headers, timeout=60)
        if res_veic.status_code == 200:
            dt_veic = res_veic.json()
            if isinstance(dt_veic, list) and len(dt_veic) > 0: dt_veic = dt_veic[0]
            if isinstance(dt_veic, dict):
                vf = dt_veic.get("valor_fipe", "0")
                if isinstance(vf, str): vf = vf.replace(",", ".")
                try: resultado["valor_fipe"] = float(vf)
                except: pass
                resultado["chassi"] = dt_veic.get("chassi", "")
                cod_voluntario = str(dt_veic.get("codigo_voluntario", ""))
                if cod_voluntario and cod_voluntario != "None":
                    resultado["nome_voluntario"] = traduzir_codigo_voluntario(cod_voluntario)
                logradouro = dt_veic.get("endereco", dt_veic.get("logradouro", ""))
                numero = dt_veic.get("numero", "")
                bairro = dt_veic.get("bairro", "")
                cidade = dt_veic.get("cidade", "")
                uf = dt_veic.get("estado", dt_veic.get("uf", ""))
                resultado["cep"] = dt_veic.get("cep", "")
                end_partes = [str(p) for p in [logradouro, numero, bairro, cidade, uf] if p and str(p).strip() != "None"]
                resultado["endereco"] = ", ".join(end_partes)
    except: pass
    try:
        url_fin = f"https://api.hinova.com.br/api/sga/v2/buscar/situacao-financeira-veiculo/{placa_consultar}"
        res_fin = requests.get(url_fin, headers=headers, timeout=60)
        if res_fin.status_code == 200:
            data_fin = res_fin.json()
            if isinstance(data_fin, list) and len(data_fin) > 0: data_fin = data_fin[0]
            if isinstance(data_fin, dict):
                resultado["nome"] = data_fin.get("nome", "")
                if not resultado["chassi"]: resultado["chassi"] = data_fin.get("chassi", "")
                if not resultado["cep"]: resultado["cep"] = data_fin.get("cep", "")
    except: pass
    return resultado if resultado["nome"] else None

def emitir_link_termo_sga(placa_chassi_bruto, servico):
    global TOKEN_SESSAO_HINOVA
    s = servico.upper()
    if "10" in s or "INSTALA" in s: cod_termo = 10
    elif "14" in s or "RETIRA" in s: cod_termo = 14
    elif "15" in s or "MANUTEN" in s: cod_termo = 15
    else: cod_termo = 0
    if cod_termo == 0: return None, "Serviço não gera termo no SGA."
    if not TOKEN_SESSAO_HINOVA: autenticar_hinova()
    headers = {"Authorization": f"Bearer {TOKEN_SESSAO_HINOVA}", "Content-Type": "application/json"}
    texto_limpo = str(placa_chassi_bruto).replace(" ", "").upper()
    placa_alvo = texto_limpo.split("/")[0] if "/" in texto_limpo else texto_limpo
    chassi_alvo = texto_limpo.split("/")[1] if "/" in texto_limpo else texto_limpo
    veiculo_data = None
    if len(chassi_alvo) > 5:
        try:
            res = requests.get(f"{HINOVA_URL_BUSCA_VEICULO}/{chassi_alvo}/chassi", headers=headers, timeout=60).json()
            if isinstance(res, list) and len(res) > 0: veiculo_data = res[0]
            elif isinstance(res, dict) and "codigo_veiculo" in res: veiculo_data = res
        except: pass
    if not veiculo_data:
        try:
            res = requests.get(f"{HINOVA_URL_BUSCA_VEICULO}/{placa_alvo}/placa", headers=headers, timeout=60).json()
            if isinstance(res, list) and len(res) > 0: veiculo_data = res[0]
            elif isinstance(res, dict) and "codigo_veiculo" in res: veiculo_data = res
        except: pass
    if not veiculo_data: return None, "Veículo não localizado na Hinova."
    cod_associado = veiculo_data.get("codigo_associado")
    cod_veiculo = veiculo_data.get("codigo_veiculo")
    if not cod_associado or not cod_veiculo: return None, "Códigos internos da Hinova estão vazios."
    payload = {"codigo_termo": str(cod_termo), "codigo_associado": str(cod_associado), "codigo_veiculo": str(cod_veiculo)}
    try:
        res_termo = requests.post(HINOVA_URL_EMITIR_TERMO, json=payload, headers=headers, timeout=60)
        if res_termo.status_code not in [200, 201]: return None, f"Recusado (HTTP: {res_termo.status_code})."
        termo_data = res_termo.json()
        if "link_pdf" in termo_data: return termo_data["link_pdf"], "OK"
        return None, str(termo_data.get("mensagem", "Sem link PDF."))
    except Exception as e: return None, f"Erro interno: {str(e)}"

def obter_cliente_gspread():
    return gspread.oauth(credentials_filename='client_secret.json', authorized_user_filename='token.json')

def listar_tecnicos():
    try:
        gc = obter_cliente_gspread()
        sh = gc.open_by_key(SHEET_ID_TECNICOS).sheet1
        dados = sh.get_all_values()
        if not dados or len(dados) <= 1: return []
        tecnicos_limpos = []
        for r in dados[1:]:
            if not r or not r[0].strip(): continue
            nome = r[9].strip() if len(r) > 9 and r[9].strip() else r[0].strip()
            tecnicos_limpos.append(nome.upper())
        return sorted(list(set(tecnicos_limpos)))
    except: return ["API Offline"]

def listar_tecnicos_completo():
    try:
        gc = obter_cliente_gspread()
        sh = gc.open_by_key(SHEET_ID_TECNICOS).sheet1
        dados = sh.get_all_values()
        if not dados:
            cab = ["NOME COMPLETO (A)", "ENDEREÇO (B)", "COMPLEMENTO (C)", "BAIRRO (D)", "CIDADE (E)", "ESTADO (F)", "CEP (G)", "COL H", "COL I", "NOME AMIGÁVEL (J)"]
            sh.append_row(cab)
            dados = [cab]
        elif len(dados[0]) < 10:
            cab = dados[0]
            while len(cab) < 9: cab.append(f"Coluna {len(cab)+1}")
            cab.append("NOME AMIGÁVEL (COLUNA J)")
            sh.update(values=[cab], range_name=f"A1:{get_col_letter(len(cab))}1")
        return dados
    except Exception as e: return []

def adicionar_tecnico_completo(dados_tecnico):
    try:
        gc = obter_cliente_gspread()
        sh = gc.open_by_key(SHEET_ID_TECNICOS).sheet1
        sh.append_row(dados_tecnico)
        return True
    except: return False

def editar_tecnico_completo(nome_antigo, dados_novos):
    try:
        gc = obter_cliente_gspread()
        sh = gc.open_by_key(SHEET_ID_TECNICOS).sheet1
        nomes = sh.col_values(1)
        if nome_antigo in nomes:
            linha = nomes.index(nome_antigo) + 1
            letra_final = get_col_letter(len(dados_novos))
            sh.update(values=[dados_novos], range_name=f"A{linha}:{letra_final}{linha}")
            return True
        return False
    except: return False

def remover_tecnico_sheet(nome_completo):
    try:
        gc = obter_cliente_gspread()
        sh = gc.open_by_key(SHEET_ID_TECNICOS).sheet1
        nomes = sh.col_values(1)
        if nome_completo in nomes:
            linha = nomes.index(nome_completo) + 1
            if linha > 1:
                sh.delete_rows(linha)
                return True
        return False
    except: return False

def get_worksheet_by_fonte(gc, fonte):
    if "WARM" in fonte: return gc.open_by_key(SHEET_ID_WARM).worksheet(fonte.split(" - ")[1])
    elif "COLD" in fonte: return gc.open_by_key(SHEET_ID_COLD).worksheet(fonte.split(" - ")[1])
    return gc.open_by_key(SHEET_ID_HOT).sheet1

def listar_fontes_disponiveis():
    fontes = ["HOT (Vigente)"]
    try:
        gc = obter_cliente_gspread()
        for ws in gc.open_by_key(SHEET_ID_WARM).worksheets():
            if "Página" not in ws.title and ws.title.strip(): fontes.append(f"WARM - {ws.title}")
        for ws in gc.open_by_key(SHEET_ID_COLD).worksheets():
            if "Página" not in ws.title and ws.title.strip(): fontes.append(f"COLD - {ws.title}")
    except: pass
    return fontes

def sincronizar_dados_sheets(fonte="HOT (Vigente)"):
    try:
        gc = obter_cliente_gspread()
        worksheet = get_worksheet_by_fonte(gc, fonte)
        return worksheet.get_all_values()[1:]
    except: return []

def atualizar_linha_planilha_por_id(os_id, valores_atualizados, fonte="HOT (Vigente)"):
    try:
        gc = obter_cliente_gspread()
        worksheet = get_worksheet_by_fonte(gc, fonte)
        ids = worksheet.col_values(1)
        if os_id in ids:
            linha_index = ids.index(os_id) + 1
            letra_final = get_col_letter(len(valores_atualizados))
            worksheet.update(values=[valores_atualizados], range_name=f"A{linha_index}:{letra_final}{linha_index}")
    except: pass

def mover_os_para_hot(os_id, valores_atualizados, fonte_origem):
    try:
        gc = obter_cliente_gspread()
        ws_origem = get_worksheet_by_fonte(gc, fonte_origem)
        ids = ws_origem.col_values(1)
        if os_id in ids:
            linha_index = ids.index(os_id) + 1
            ws_origem.delete_rows(linha_index)
        gc.open_by_key(SHEET_ID_HOT).sheet1.append_row(valores_atualizados)
        return True
    except: return False

def executar_virada_de_mes(mes_nome_ano):
    try:
        gc = obter_cliente_gspread()
        ws_hot = gc.open_by_key(SHEET_ID_HOT).sheet1
        dados_hot = ws_hot.get_all_values()
        if len(dados_hot) <= 1: return False, "A planilha HOT já está vazia."
            
        sh_warm = gc.open_by_key(SHEET_ID_WARM)
        try: ws_warm = sh_warm.add_worksheet(title=mes_nome_ano, rows=str(len(dados_hot)+50), cols="20")
        except:
            ws_warm = sh_warm.worksheet(mes_nome_ano) 
            ws_warm.clear()
        ws_warm.update(values=dados_hot, range_name="A1")
        
        cabecalho = [dados_hot[0]]
        ws_hot.clear()
        ws_hot.update(values=cabecalho, range_name="A1")
        
        abas_warm = [ws for ws in sh_warm.worksheets() if "Página" not in ws.title]
        if len(abas_warm) > 3:
            sh_cold = gc.open_by_key(SHEET_ID_COLD)
            abas_warm.sort(key=lambda ws: ws.id)
            abas_para_mover = abas_warm[:-3] 
            for aba in abas_para_mover:
                dados_velhos = aba.get_all_values()
                try: ws_cold = sh_cold.add_worksheet(title=aba.title, rows=str(len(dados_velhos)+50), cols="20")
                except:
                    ws_cold = sh_cold.worksheet(aba.title)
                    ws_cold.clear()
                ws_cold.update(values=dados_velhos, range_name="A1")
                sh_warm.del_worksheet(aba)
        return True, "Virada de mês concluída! (HOT > WARM > COLD balanceados)"
    except Exception as e: return False, f"Erro na virada de mês: {str(e)}"