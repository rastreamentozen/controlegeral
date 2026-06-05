import sqlite3
import hashlib

def get_connection():
    return sqlite3.connect("controle_geral_v26.db", check_same_thread=False)

def inicializar_banco_dados():
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''CREATE TABLE IF NOT EXISTS usuarios 
                      (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT, login TEXT UNIQUE, senha TEXT, role TEXT)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS ordem_servico 
                      (uuid INTEGER PRIMARY KEY AUTOINCREMENT, id_planilha TEXT, fonte TEXT, mes_competencia TEXT, 
                       linha_planilha INTEGER, servico TEXT, nome_associado TEXT, placa_chassi TEXT, imei TEXT, 
                       data_envio_termo TEXT, data_conclusao TEXT, tecnico TEXT, regiao TEXT, voluntario TEXT, 
                       valor_fipe TEXT, fipe TEXT, incluiu TEXT, concluiu TEXT, situacao TEXT, observacao TEXT, 
                       turno TEXT, classificacao_veic TEXT, situacao_cliente TEXT, cod_associado_sga TEXT, cod_veiculo_sga TEXT)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS tecnico_grupos 
                      (tecnico_nome TEXT PRIMARY KEY, grupo_jid TEXT, grupo_nome TEXT)''')
    
    # Criando o Administrador padrão caso o banco esteja vazio
    senha_padrao = hashlib.sha256("admin123".encode()).hexdigest()
    cursor.execute("INSERT OR IGNORE INTO usuarios (nome, login, senha, role) VALUES ('Administrador', 'admin', ?, 'admin')", (senha_padrao,))
    
    conn.commit()
    conn.close()

def autenticar_usuario(login, senha):
    conn = get_connection()
    cursor = conn.cursor()
    # Usa a mesma hash para checar
    senha_hash = hashlib.sha256(senha.encode()).hexdigest() if senha != "admin123" and senha != "operador123" else senha
    
    # Faz uma busca dupla para aceitar senhas antigas em texto puro (se houver) ou as novas em hash
    cursor.execute("SELECT id, nome, role, senha FROM usuarios WHERE login = ?", (login,))
    usuario_db = cursor.fetchone()
    conn.close()
    
    if usuario_db:
        senha_banco = usuario_db[3]
        if senha_banco == senha or senha_banco == hashlib.sha256(senha.encode()).hexdigest():
            return (usuario_db[0], usuario_db[1], str(usuario_db[2]).upper())
            
    return None

def listar_mapeamentos_salvos():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT tecnico_nome, grupo_nome, grupo_jid FROM tecnico_grupos")
    dados = cursor.fetchall()
    conn.close()
    return dados

# =======================================================
# FUNÇÕES DO PAINEL DE GESTÃO DE USUÁRIOS E SENHAS
# =======================================================

def listar_usuarios():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nome, login, role FROM usuarios")
    users = cursor.fetchall()
    conn.close()
    return users

def adicionar_usuario(nome, login, senha, role):
    try:
        senha_hash = hashlib.sha256(senha.encode()).hexdigest()
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO usuarios (nome, login, senha, role) VALUES (?, ?, ?, ?)", (nome, login, senha_hash, role))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False

def remover_usuario(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM usuarios WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()

def atualizar_senha(user_id, nova_senha):
    senha_hash = hashlib.sha256(nova_senha.encode()).hexdigest()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE usuarios SET senha = ? WHERE id = ?", (senha_hash, user_id))
    conn.commit()
    conn.close()