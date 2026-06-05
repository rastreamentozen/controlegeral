import sys
import os
import tempfile
import traceback
import re
from io import BytesIO
import datetime
import winreg 
import base64
import webbrowser
import urllib.parse

from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QTabWidget, QLabel, QLineEdit, 
                             QPushButton, QMessageBox, QTableWidget, QTableWidgetItem,
                             QComboBox, QTextEdit, QHeaderView, QFormLayout, QDialog, QInputDialog, QFileDialog,
                             QListWidget, QCheckBox, QGroupBox, QGridLayout, QTreeWidget, QTreeWidgetItem, QAbstractItemView, QScrollArea)
from PyQt6.QtGui import QPixmap, QFont, QTextDocument, QPdfWriter, QPageSize, QPageLayout
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer

from database import (inicializar_banco_dados, autenticar_usuario, get_connection, listar_mapeamentos_salvos, 
                      listar_usuarios, adicionar_usuario, remover_usuario, atualizar_senha)
from whatsapp_core import WhatsAppClient
from servicos import (listar_tecnicos, obter_cliente_gspread, SHEET_ID_HOT, 
                      emitir_link_termo_sga, sincronizar_dados_sheets, atualizar_linha_planilha_por_id,
                      listar_fontes_disponiveis, mover_os_para_hot, executar_virada_de_mes, buscar_dados_veiculo_sga,
                      remover_tecnico_sheet, listar_tecnicos_completo, adicionar_tecnico_completo, editar_tecnico_completo)


# ==============================================================================
# COLE AQUI A URL DO SEU GOOGLE APPS SCRIPT (IMPLANTAÇÃO DE WEB APP)
# ==============================================================================
URL_WEBAPP_RADAR = "https://script.google.com/a/macros/zenseguro.com/s/AKfycbxdH9TpTx_MgvNCFlwjm4gUJkXiVq8Si3uYbP0kMQQw/dev"


LIGHT_STYLE = "QWidget { background-color: #F8F9FA; color: #2D3748; font-family: 'Segoe UI', sans-serif; } QTabWidget::pane { border: 1px solid #E2E8F0; background: #FFFFFF; border-radius: 6px; } QTabBar::tab { background: #EDF2F7; color: #4A5568; padding: 8px 16px; margin-right: 2px; border-top-left-radius: 4px; border-top-right-radius: 4px; border: 1px solid #E2E8F0; border-bottom: none; } QTabBar::tab:selected { background: #FFFFFF; color: #1A202C; border-bottom: 3px solid #4A5568; font-weight: bold; } QTabBar::tab:hover:!selected { background: #E2E8F0; } QPushButton { background-color: #4A5568; color: white; border: none; border-radius: 4px; padding: 6px 12px; font-weight: 500; } QPushButton:hover { background-color: #2D3748; } QPushButton:pressed { background-color: #1A202C; } QPushButton:disabled { background-color: #CBD5E0; color: #F7FAFC; } QPushButton#btnSucesso { background-color: #2F855A; } QPushButton#btnSucesso:hover { background-color: #276749; } QPushButton#btnPerigo { background-color: #C53030; } QPushButton#btnPerigo:hover { background-color: #9B2C2C; } QPushButton#btnAcaoGrid { padding: 4px 8px; border-radius: 4px; margin: 2px; font-size: 11px;} QLineEdit, QComboBox, QTextEdit { background-color: #FFFFFF; border: 1px solid #CBD5E0; border-radius: 4px; padding: 6px; color: #2D3748; } QLineEdit:focus, QComboBox:focus, QTextEdit:focus { border: 1px solid #A0AEC0; } QTableWidget, QListWidget, QTreeWidget { background-color: #FFFFFF; alternate-background-color: #F7FAFC; border: 1px solid #E2E8F0; border-radius: 6px; selection-background-color: #E2E8F0; selection-color: #1A202C; } QHeaderView::section { background-color: #EDF2F7; color: #4A5568; padding: 6px; border: 1px solid #E2E8F0; font-weight: bold; } QGroupBox { font-weight: bold; border: 1px solid #E2E8F0; border-radius: 6px; margin-top: 12px; padding-top: 10px; color: #4A5568; } QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; padding: 0 4px; color: #2D3748; }"
DARK_STYLE = "QWidget { background-color: #1A202C; color: #E2E8F0; font-family: 'Segoe UI', sans-serif; } QTabWidget::pane { border: 1px solid #2D3748; background: #2D3748; border-radius: 6px; } QTabBar::tab { background: #1A202C; color: #A0AEC0; padding: 8px 16px; margin-right: 2px; border-top-left-radius: 4px; border-top-right-radius: 4px; border: 1px solid #2D3748; border-bottom: none; } QTabBar::tab:selected { background: #2D3748; color: #F7FAFC; border-bottom: 3px solid #A0AEC0; font-weight: bold; } QTabBar::tab:hover:!selected { background: #4A5568; } QPushButton { background-color: #4A5568; color: white; border: none; border-radius: 4px; padding: 6px 12px; font-weight: 500; } QPushButton:hover { background-color: #718096; } QPushButton:pressed { background-color: #A0AEC0; } QPushButton:disabled { background-color: #2D3748; color: #718096; } QPushButton#btnSucesso { background-color: #2F855A; } QPushButton#btnSucesso:hover { background-color: #38A169; } QPushButton#btnPerigo { background-color: #9B2C2C; } QPushButton#btnPerigo:hover { background-color: #C53030; } QPushButton#btnAcaoGrid { padding: 4px 8px; border-radius: 4px; margin: 2px; font-size: 11px;} QLineEdit, QComboBox, QTextEdit { background-color: #2D3748; border: 1px solid #4A5568; border-radius: 4px; padding: 6px; color: #F7FAFC; } QLineEdit:focus, QComboBox:focus, QTextEdit:focus { border: 1px solid #A0AEC0; } QTableWidget, QListWidget, QTreeWidget { background-color: #1A202C; alternate-background-color: #2D3748; border: 1px solid #4A5568; border-radius: 6px; selection-background-color: #4A5568; selection-color: #F7FAFC; gridline-color: #2D3748; } QHeaderView::section { background-color: #2D3748; color: #E2E8F0; padding: 6px; border: 1px solid #4A5568; font-weight: bold; } QGroupBox { font-weight: bold; border: 1px solid #4A5568; border-radius: 6px; margin-top: 12px; padding-top: 10px; color: #A0AEC0; } QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; padding: 0 4px; color: #E2E8F0; }"

def checar_tema_windows():
    try:
        registry = winreg.ConnectRegistry(None, winreg.HKEY_CURRENT_USER)
        key = winreg.OpenKey(registry, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
        value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
        return DARK_STYLE if value == 0 else LIGHT_STYLE
    except Exception:
        return LIGHT_STYLE

class WorkerBuscaSGA(QThread):
    resultado = pyqtSignal(object)
    def __init__(self, termo):
        super().__init__()
        self.termo = termo
    def run(self):
        try:
            dados = buscar_dados_veiculo_sga(self.termo)
            self.resultado.emit(dados)
        except: self.resultado.emit(None)

class LoginWindow(QWidget):
    def __init__(self, on_login_success):
        super().__init__()
        self.on_login_success = on_login_success
        self.setWindowTitle("Zen Seguros")
        self.resize(350, 250)
        layout = QVBoxLayout()
        self.lbl_titulo = QLabel("Controle Geral - Zen Seguros")
        self.lbl_titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_titulo.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 20px;")
        
        self.input_login = QLineEdit()
        self.input_login.setPlaceholderText("Usuário (Login)")
        
        self.input_senha = QLineEdit()
        self.input_senha.setPlaceholderText("Senha")
        self.input_senha.setEchoMode(QLineEdit.EchoMode.Password)
        self.btn_entrar = QPushButton("Autenticar no Sistema")
        self.btn_entrar.clicked.connect(self.processar_login)
        
        layout.addWidget(self.lbl_titulo)
        layout.addWidget(self.input_login)
        layout.addWidget(self.input_senha)
        layout.addWidget(self.btn_entrar)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setLayout(layout)

    def processar_login(self):
        self.btn_entrar.setEnabled(False)
        self.btn_entrar.setText("⏳ Verificando...")
        QApplication.processEvents()
        
        senha_digitada = self.input_senha.text()
        usuario = autenticar_usuario(self.input_login.text(), senha_digitada)
        
        self.btn_entrar.setEnabled(True)
        self.btn_entrar.setText("Autenticar no Sistema")
        
        if usuario:
            if senha_digitada == "ZEN0102":
                nova_senha, ok = QInputDialog.getText(self, "Primeiro Acesso", "Por questões de segurança, cadastre uma NOVA SENHA:", QLineEdit.EchoMode.Password)
                if ok and nova_senha.strip() and nova_senha.strip() != "ZEN0102":
                    atualizar_senha(usuario[0], nova_senha.strip())
                    QMessageBox.information(self, "Sucesso", "Senha atualizada com sucesso! Bem-vindo(a) ao sistema.")
                    self.on_login_success(usuario)
                else: QMessageBox.warning(self, "Acesso Negado", "A troca da senha padrão é obrigatória para prosseguir.")
            else: self.on_login_success(usuario)
        else: QMessageBox.warning(self, "Erro", "Login ou senha inválidos.")

class TecnicoDialog(QDialog):
    def __init__(self, parent, cabecalho, dados_atuais=None):
        super().__init__(parent)
        self.setWindowTitle("Cadastrar Técnico" if not dados_atuais else "Editar Técnico")
        self.resize(500, 600) 
        self.inputs = []
        layout = QVBoxLayout()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_content = QWidget()
        form = QFormLayout(scroll_content)
        
        for i, col in enumerate(cabecalho):
            inp = QLineEdit()
            if dados_atuais and i < len(dados_atuais): inp.setText(str(dados_atuais[i]))
            if i == 0 and not dados_atuais: inp.setPlaceholderText("Nome Completo (Obrigatório)")
            elif i == 9 and not dados_atuais: inp.setPlaceholderText("Nome Amigável (Ex: João Silva)")
            form.addRow(f"{col}:", inp)
            self.inputs.append(inp)
            
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll)
        self.btn_salvar = QPushButton("Salvar Dados na Planilha")
        self.btn_salvar.setObjectName("btnSucesso")
        self.btn_salvar.clicked.connect(self.accept)
        layout.addWidget(self.btn_salvar)
        self.setLayout(layout)

    def get_dados(self):
        return [inp.text().strip().upper() if i==0 else inp.text().strip() for i, inp in enumerate(self.inputs)]

class EditOSDialog(QDialog):
    def __init__(self, parent, os_data, wp_client, fonte_atual):
        super().__init__(parent)
        self.setWindowTitle(f"Informações Completas - {os_data[2]}")
        self.resize(450, 680) 
        self.os_data = os_data 
        self.wp_client = wp_client
        self.parent_window = parent
        self.fonte_atual = fonte_atual
        
        self.os_extra_data = None
        for linha in self.parent_window.dados_em_memoria:
            if linha[0] == self.os_data[0] + "_EXTRA":
                self.os_extra_data = linha
                break
        
        layout = QVBoxLayout()
        form = QFormLayout()
        self.lbl_id = QLabel(os_data[0])
        self.lbl_id.setStyleSheet("font-weight: bold;")
        self.input_servico = QLineEdit(os_data[1])
        self.input_associado = QLineEdit(os_data[2])
        self.input_placa = QLineEdit(os_data[3])
        self.input_imei = QLineEdit(os_data[4] if len(os_data) > 4 else "")
        
        if self.os_extra_data:
            val_imei2 = self.os_extra_data[4] if len(self.os_extra_data) > 4 else ""
            self.input_imei_2 = QLineEdit(val_imei2)
            self.input_imei_2.setPlaceholderText("IMEI do Adicional")
        
        self.input_tecnico = QComboBox()
        self.input_tecnico.addItems(listar_tecnicos())
        self.input_tecnico.setCurrentText(os_data[7])
        self.input_voluntario = QLineEdit(os_data[9] if len(os_data) > 9 else "")
        self.input_valor_fipe = QLineEdit(os_data[10] if len(os_data) > 10 else "")
        self.combo_fipe = QComboBox()
        self.combo_fipe.addItems(["Muito Alta", "Alta", "Baixa"])
        self.combo_fipe.setCurrentText(os_data[11] if len(os_data) > 11 and os_data[11] else "Baixa")
        self.combo_turno = QComboBox() 
        self.combo_turno.addItems(["Manhã", "Tarde"])
        self.combo_turno.setCurrentText(os_data[16] if len(os_data) > 16 and os_data[16] else "Manhã")
        self.input_situacao = QComboBox()
        self.input_situacao.addItems(["PENDENTE", "AGENDADO", "CONCLUÍDO", "CANCELADO"])
        self.input_situacao.setCurrentText(os_data[14] if len(os_data) > 14 and os_data[14] else "PENDENTE")
        self.input_obs = QLineEdit(os_data[15] if len(os_data) > 15 else "")

        dt_envio = os_data[5] if len(os_data) > 5 and os_data[5] else "Ainda não enviada"
        usr_emitiu = os_data[12] if len(os_data) > 12 and os_data[12] else "N/A"
        self.lbl_emitiu = QLabel(f"{dt_envio} (por {usr_emitiu})" if "Ainda" not in dt_envio else dt_envio)
        dt_conc = os_data[6] if len(os_data) > 6 and os_data[6] else "Ainda não concluída"
        usr_conc = os_data[13] if len(os_data) > 13 and os_data[13] else "N/A"
        self.lbl_concluiu = QLabel(f"{dt_conc} (por {usr_conc})" if "Ainda" not in dt_conc else dt_conc)
        self.lbl_emitiu.setStyleSheet("color: #718096; font-style: italic;")
        self.lbl_concluiu.setStyleSheet("color: #718096; font-style: italic;")

        form.addRow("Base de Dados:", QLabel(self.fonte_atual))
        form.addRow("ID:", self.lbl_id)
        form.addRow("Serviço:", self.input_servico)
        form.addRow("Associado:", self.input_associado)
        form.addRow("Placa/Chassi:", self.input_placa)
        form.addRow("IMEI Principal:", self.input_imei)
        
        if self.os_extra_data:
            lbl_imei_2 = QLabel("IMEI 2 (Adicional):")
            lbl_imei_2.setStyleSheet("color: #C53030; font-weight: bold;")
            form.addRow(lbl_imei_2, self.input_imei_2)
            
        form.addRow("Técnico:", self.input_tecnico)
        form.addRow("Voluntário:", self.input_voluntario)
        form.addRow("Valor Fipe:", self.input_valor_fipe)
        form.addRow("Categoria Fipe:", self.combo_fipe)
        form.addRow("Turno:", self.combo_turno)
        form.addRow("Situação:", self.input_situacao)
        form.addRow("Observação:", self.input_obs)
        lbl_audit = QLabel("--- Auditoria do Sistema ---")
        lbl_audit.setStyleSheet("font-weight: bold; margin-top: 10px;")
        form.addRow("", lbl_audit)
        form.addRow("Emissão do Termo:", self.lbl_emitiu)
        form.addRow("Baixa / Conclusão:", self.lbl_concluiu)

        layout.addLayout(form)
        self.btn_salvar = QPushButton("Salvar Alterações")
        self.btn_salvar.clicked.connect(self.salvar_dados)
        layout.addWidget(self.btn_salvar)
        self.setLayout(layout)

    def compilar_dados_atualizados(self):
        nova_linha = list(self.os_data)
        while len(nova_linha) < 23: nova_linha.append("")
        nova_linha[1] = self.input_servico.text()
        nova_linha[2] = self.input_associado.text()
        nova_linha[3] = self.input_placa.text()
        nova_linha[4] = self.input_imei.text()
        nova_linha[7] = self.input_tecnico.currentText()
        nova_linha[9] = self.input_voluntario.text()
        nova_linha[10] = self.input_valor_fipe.text()
        nova_linha[11] = self.combo_fipe.currentText()
        nova_linha[14] = self.input_situacao.currentText()
        nova_linha[15] = self.input_obs.text()
        nova_linha[16] = self.combo_turno.currentText()
        return nova_linha

    def salvar_dados(self):
        self.btn_salvar.setText("⏳ Salvando...")
        self.btn_salvar.setEnabled(False)
        QApplication.processEvents() 
        try:
            linha = self.compilar_dados_atualizados()
            atualizar_linha_planilha_por_id(linha[0], linha, self.fonte_atual)
            
            for l_mem in self.parent_window.dados_em_memoria:
                if l_mem[0] == linha[0] + "_EXTRA":
                    l_mem[2] = linha[2]
                    l_mem[3] = linha[3]
                    l_mem[7] = linha[7]
                    l_mem[14] = linha[14] 
                    if hasattr(self, 'input_imei_2'):
                        while len(l_mem) < 5: l_mem.append("") 
                        l_mem[4] = self.input_imei_2.text().strip()
                    atualizar_linha_planilha_por_id(l_mem[0], l_mem, self.fonte_atual)
            QMessageBox.information(self, "OK", f"Dados salvos na planilha: {self.fonte_atual}")
            self.accept()
        except Exception as e: QMessageBox.critical(self, "Erro", f"Erro ao salvar: {e}")
        finally:
            self.btn_salvar.setText("Salvar Alterações")
            self.btn_salvar.setEnabled(True)

class MainWindow(QMainWindow):
    def __init__(self, usuario_logado):
        super().__init__()
        self.usuario_logado = usuario_logado 
        self.setWindowTitle(f"SGA | {self.usuario_logado[1]} ({self.usuario_logado[2]}) - Zen Seguros")
        self.resize(1300, 720)
        
        self.wp_client = WhatsAppClient()
        self.wp_client.signals.status_changed.connect(self.atualizar_status_whatsapp)
        self.wp_client.signals.qr_code_ready.connect(self.mostrar_qr_code)
        self.wp_client.start_background()

        self.mapa_grupos_wpp = {}
        self.dados_em_memoria = [] 
        self.os_selecionada_para_gasto = None
        self.dados_auditoria_tecnico = []
        self.linhas_exibidas_auditoria = []
        self.dados_auditoria_cache = []

        self.tabs = QTabWidget()
        self.tab_cadastro = self.criar_aba_cadastro()
        self.tab_consulta = self.criar_aba_consulta()
        self.tab_auditoria = self.criar_aba_auditoria()
        
        self.tabs.addTab(self.tab_cadastro, "Cadastrar OS")
        self.tabs.addTab(self.tab_consulta, "Painel de OS (Grid)")
        self.tabs.addTab(self.tab_auditoria, "Auditoria e Pagamentos")
        
        if str(self.usuario_logado[2]).strip().upper() == "ADMIN":
            self.tab_usuarios = self.criar_aba_usuarios()
            self.tabs.addTab(self.tab_usuarios, "👥 Gestão de Usuários")
            self.tab_gestao_tec = self.criar_aba_gestao_tecnicos()
            self.tabs.addTab(self.tab_gestao_tec, "🔧 Gestão de Técnicos")

        self.tab_config_tecnicos = self.criar_aba_config_tecnicos()
        self.tabs.addTab(self.tab_config_tecnicos, "Configurações Globais")
        self.tab_automacao = self.criar_aba_automacao()
        self.tabs.addTab(self.tab_automacao, "Disparador Automático")
        
        self.setCentralWidget(self.tabs)
        self.tabs.currentChanged.connect(self.on_tab_changed)
        if datetime.datetime.now().day == 1: QTimer.singleShot(1500, self.alerta_virada_mes)

    def alerta_virada_mes(self):
        QMessageBox.information(self, "Lembrete: Fechamento de Mês", "Hoje é dia 01. Lembre-se de ir no 'Painel de OS' e clicar em 'Fechar Mês'.")

    def on_tab_changed(self, index):
        nome_aba = self.tabs.tabText(index)
        if nome_aba == "Painel de OS (Grid)": self.atualizar_combobox_fontes()
        elif nome_aba == "Auditoria e Pagamentos":
            self.dados_auditoria_cache = [] 
            self.atualizar_lista_tecnicos_auditoria()

    def criar_aba_usuarios(self):
        widget = QWidget()
        layout = QVBoxLayout()
        grupo_usuarios = QGroupBox("Gestão de Acessos ao Sistema")
        layout_user = QVBoxLayout()
        self.tabela_usuarios = QTableWidget(0, 4)
        self.tabela_usuarios.setHorizontalHeaderLabels(["ID", "Nome (Exibição)", "Login", "Perfil"])
        self.tabela_usuarios.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabela_usuarios.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tabela_usuarios.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela_usuarios.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout_user.addWidget(self.tabela_usuarios)
        form_user = QGridLayout()
        self.input_novo_nome = QLineEdit()
        self.input_novo_nome.setPlaceholderText("Nome de Exibição (Ex: Victor)")
        self.input_novo_user = QLineEdit()
        self.input_novo_user.setPlaceholderText("Login (Ex: victor.r)")
        self.combo_novo_perfil = QComboBox()
        self.combo_novo_perfil.addItems(["OPERADOR", "ADMIN"])
        self.btn_add_user = QPushButton("➕ Adicionar Usuário")
        self.btn_add_user.setObjectName("btnSucesso")
        self.btn_add_user.clicked.connect(self.acao_add_usuario)
        self.btn_del_user = QPushButton("🗑️ Excluir Selecionado")
        self.btn_del_user.setObjectName("btnPerigo")
        self.btn_del_user.clicked.connect(self.acao_del_usuario)
        form_user.addWidget(self.input_novo_nome, 0, 0)
        form_user.addWidget(self.input_novo_user, 0, 1)
        form_user.addWidget(self.combo_novo_perfil, 0, 2)
        botoes_user = QHBoxLayout()
        botoes_user.addWidget(self.btn_add_user)
        botoes_user.addWidget(self.btn_del_user)
        layout_user.addLayout(form_user)
        layout_user.addLayout(botoes_user)
        grupo_usuarios.setLayout(layout_user)
        layout.addWidget(grupo_usuarios)
        widget.setLayout(layout)
        self.carregar_tabela_usuarios()
        return widget

    def criar_aba_gestao_tecnicos(self):
        widget = QWidget()
        layout = QVBoxLayout()
        grupo_tecnicos = QGroupBox("Gestão de Técnicos Oficiais")
        layout_tec = QVBoxLayout()
        self.tabela_tecnicos_admin = QTableWidget(0, 2)
        self.tabela_tecnicos_admin.setHorizontalHeaderLabels(["Nome Completo (Referência)", "Nome Amigável (Coluna J)"])
        self.tabela_tecnicos_admin.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabela_tecnicos_admin.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tabela_tecnicos_admin.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela_tecnicos_admin.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout_tec.addWidget(self.tabela_tecnicos_admin)
        form_tec = QHBoxLayout()
        self.btn_add_tecnico = QPushButton("➕ Adicionar Novo Técnico")
        self.btn_add_tecnico.setObjectName("btnSucesso")
        self.btn_add_tecnico.clicked.connect(self.acao_add_tecnico)
        self.btn_edit_tecnico = QPushButton("✏️ Editar Técnico Selecionado")
        self.btn_edit_tecnico.clicked.connect(self.acao_edit_tecnico)
        self.btn_del_tecnico = QPushButton("🗑️ Remover Técnico Selecionado")
        self.btn_del_tecnico.setObjectName("btnPerigo")
        self.btn_del_tecnico.clicked.connect(self.acao_del_tecnico)
        form_tec.addWidget(self.btn_add_tecnico)
        form_tec.addWidget(self.btn_edit_tecnico)
        form_tec.addWidget(self.btn_del_tecnico)
        layout_tec.addLayout(form_tec)
        grupo_tecnicos.setLayout(layout_tec)
        layout.addWidget(grupo_tecnicos)
        widget.setLayout(layout)
        self.carregar_lista_tecnicos_admin()
        return widget

    def carregar_tabela_usuarios(self):
        self.tabela_usuarios.setRowCount(0)
        usuarios = listar_usuarios()
        for idx, usr in enumerate(usuarios):
            self.tabela_usuarios.insertRow(idx)
            self.tabela_usuarios.setItem(idx, 0, QTableWidgetItem(str(usr[0]))) 
            self.tabela_usuarios.setItem(idx, 1, QTableWidgetItem(usr[1]))      
            self.tabela_usuarios.setItem(idx, 2, QTableWidgetItem(usr[2]))      
            self.tabela_usuarios.setItem(idx, 3, QTableWidgetItem(str(usr[3]).upper()))

    def carregar_lista_tecnicos_admin(self):
        self.tabela_tecnicos_admin.setRowCount(0)
        dados = listar_tecnicos_completo()
        if len(dados) > 1:
            for idx, row in enumerate(dados[1:]):
                self.tabela_tecnicos_admin.insertRow(idx)
                self.tabela_tecnicos_admin.setItem(idx, 0, QTableWidgetItem(row[0] if len(row) > 0 else ""))
                nome_amigavel = row[9] if len(row) > 9 else ""
                self.tabela_tecnicos_admin.setItem(idx, 1, QTableWidgetItem(nome_amigavel))
        tecnicos_limpos = listar_tecnicos()
        try:
            self.combo_tecnico.clear()
            self.combo_tecnico.addItems(tecnicos_limpos)
            self.combo_config_tecnico.clear()
            self.combo_config_tecnico.addItems(tecnicos_limpos)
        except: pass

    def acao_add_usuario(self):
        nome = self.input_novo_nome.text().strip()
        usr = self.input_novo_user.text().strip()
        pwd = "ZEN0102"
        prf = self.combo_novo_perfil.currentText()
        if not nome or not usr: return QMessageBox.warning(self, "Aviso", "Preencha o nome e usuário!")
        if adicionar_usuario(nome, usr, pwd, prf):
            QMessageBox.information(self, "Sucesso", f"Usuário {nome} adicionado!\nA senha temporária gerada é: ZEN0102")
            self.input_novo_nome.clear()
            self.input_novo_user.clear()
            self.carregar_tabela_usuarios()
        else: QMessageBox.warning(self, "Erro", "Este login já existe no sistema.")

    def acao_del_usuario(self):
        row = self.tabela_usuarios.currentRow()
        if row < 0: return QMessageBox.warning(self, "Aviso", "Selecione um usuário na tabela.")
        user_id = self.tabela_usuarios.item(row, 0).text()
        user_name = self.tabela_usuarios.item(row, 1).text()
        if user_name == self.usuario_logado[1]: return QMessageBox.critical(self, "Erro", "Você não pode excluir o usuário que está logado atualmente!")
        if QMessageBox.question(self, "Confirmar", f"Excluir definitivamente '{user_name}'?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            remover_usuario(user_id)
            self.carregar_tabela_usuarios()
            
    def acao_add_tecnico(self):
        dados_completos = listar_tecnicos_completo()
        if not dados_completos: return QMessageBox.critical(self, "Erro", "Não foi possível acessar a planilha de técnicos.")
        cabecalho = dados_completos[0]
        dialog = TecnicoDialog(self, cabecalho)
        if dialog.exec():
            novos_dados = dialog.get_dados()
            if len(novos_dados[0]) < 3: return QMessageBox.warning(self, "Aviso", "O nome principal deve ter pelo menos 3 caracteres.")
            self.btn_add_tecnico.setEnabled(False)
            self.btn_add_tecnico.setText("⏳ Salvando...")
            QApplication.processEvents()
            if adicionar_tecnico_completo(novos_dados):
                QMessageBox.information(self, "Sucesso", f"Técnico {novos_dados[0]} salvo com todos os dados!")
                self.carregar_lista_tecnicos_admin()
            else: QMessageBox.critical(self, "Erro", "Não foi possível conectar com o Google Sheets.")
            self.btn_add_tecnico.setEnabled(True)
            self.btn_add_tecnico.setText("➕ Adicionar Novo Técnico")

    def acao_edit_tecnico(self):
        row = self.tabela_tecnicos_admin.currentRow()
        if row < 0: return QMessageBox.warning(self, "Aviso", "Selecione um técnico na lista acima para editar!")
        nome_antigo = self.tabela_tecnicos_admin.item(row, 0).text()
        self.btn_edit_tecnico.setEnabled(False)
        self.btn_edit_tecnico.setText("⏳ Lendo Dados...")
        QApplication.processEvents()
        dados_completos = listar_tecnicos_completo()
        self.btn_edit_tecnico.setEnabled(True)
        self.btn_edit_tecnico.setText("✏️ Editar Técnico Selecionado")
        if not dados_completos: return QMessageBox.critical(self, "Erro", "Erro ao carregar a planilha.")
        cabecalho = dados_completos[0]
        dados_atuais = None
        for linha in dados_completos[1:]:
            if linha and str(linha[0]).strip().upper() == nome_antigo.strip().upper():
                dados_atuais = linha
                break
        if not dados_atuais: return QMessageBox.critical(self, "Erro", "Dados não encontrados na nuvem.")
        dialog = TecnicoDialog(self, cabecalho, dados_atuais)
        if dialog.exec():
            novos_dados = dialog.get_dados()
            if len(novos_dados[0]) < 3: return QMessageBox.warning(self, "Aviso", "O nome principal não pode ficar vazio.")
            self.btn_edit_tecnico.setEnabled(False)
            self.btn_edit_tecnico.setText("⏳ Atualizando...")
            QApplication.processEvents()
            if editar_tecnico_completo(nome_antigo, novos_dados):
                QMessageBox.information(self, "Sucesso", f"Os dados do técnico {novos_dados[0]} foram atualizados.")
                self.carregar_lista_tecnicos_admin()
            else: QMessageBox.critical(self, "Erro", "Falha ao salvar a edição.")
            self.btn_edit_tecnico.setEnabled(True)
            self.btn_edit_tecnico.setText("✏️ Editar Técnico Selecionado")

    def acao_del_tecnico(self):
        row = self.tabela_tecnicos_admin.currentRow()
        if row < 0: return QMessageBox.warning(self, "Aviso", "Selecione um técnico na tabela.")
        tec = self.tabela_tecnicos_admin.item(row, 0).text()
        if QMessageBox.question(self, "Confirmar", f"Apagar o técnico '{tec}' do sistema?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            self.btn_del_tecnico.setEnabled(False)
            self.btn_del_tecnico.setText("⏳ Apagando...")
            QApplication.processEvents()
            if remover_tecnico_sheet(tec):
                QMessageBox.information(self, "Sucesso", f"Técnico {tec} removido.")
                self.carregar_lista_tecnicos_admin()
            else: QMessageBox.critical(self, "Erro", "Falha ao remover o técnico.")
            self.btn_del_tecnico.setEnabled(True)
            self.btn_del_tecnico.setText("🗑️ Remover Técnico Selecionado")

    # --- ABA CADASTRO COM BOTÃO DE ABRIR RADAR WEB ---
    def criar_aba_cadastro(self):
        widget = QWidget()
        layout = QVBoxLayout()
        titulo = QLabel("Cadastro Inteligente de OS")
        titulo.setStyleSheet("font-size: 18px; font-weight: bold; margin: 10px 0;")
        layout.addWidget(titulo)
        
        form_layout = QFormLayout()
        painel_placa = QHBoxLayout()
        self.input_placa = QLineEdit()
        self.input_placa.setPlaceholderText("Digite a Placa ou o Chassi...")
        self.btn_buscar_sga = QPushButton("🔎 Autocompletar Hinova")
        self.btn_buscar_sga.setObjectName("btnSucesso")
        self.btn_buscar_sga.clicked.connect(self.iniciar_busca_sga)
        painel_placa.addWidget(self.input_placa)
        painel_placa.addWidget(self.btn_buscar_sga)
        
        self.combo_servico = QComboBox()
        self.combo_servico.addItems(["10- Instalação", "14- Retirada", "15- Manutenção", "Visita Improdutiva"])
        self.combo_adicional = QComboBox()
        self.combo_adicional.addItems(["Nenhum", "+1 Tag Adicional", "+1 Rastreador Adicional"])
        self.input_obs_cadastro = QLineEdit()
        self.input_obs_cadastro.setPlaceholderText("Opcional: Detalhes para o técnico...")
        self.input_nome = QLineEdit()
        self.input_nome.setPlaceholderText("Nome do Associado (Autocompletável)")
        
        painel_tec = QHBoxLayout()
        self.combo_tecnico = QComboBox()
        self.combo_tecnico.addItems(listar_tecnicos()) 
        self.combo_tecnico.setEditable(True) 
        
        self.btn_radar_web = QPushButton("🛰️ Abrir Radar Web")
        self.btn_radar_web.clicked.connect(self.abrir_radar_web)
        
        painel_tec.addWidget(self.combo_tecnico)
        painel_tec.addWidget(self.btn_radar_web)
        
        self.input_voluntario = QLineEdit() 
        self.input_voluntario.setPlaceholderText("Nome do Voluntário (Autocompletável)")
        
        painel_end = QHBoxLayout()
        self.input_regiao = QLineEdit()
        self.input_regiao.setPlaceholderText("Endereço / Região (Autocompletável)")
        self.input_cep = QLineEdit()
        self.input_cep.setPlaceholderText("CEP")
        self.input_cep.setFixedWidth(120)
        painel_end.addWidget(self.input_regiao)
        painel_end.addWidget(self.input_cep)
        
        self.input_valor_fipe = QLineEdit()
        self.input_valor_fipe.setPlaceholderText("R$ 0,00 (Autocompletável)")
        self.combo_fipe = QComboBox()
        self.combo_fipe.addItems(["Muito Alta", "Alta", "Baixa"])
        self.combo_situacao = QComboBox()
        self.combo_situacao.addItems(["PENDENTE", "AGENDADO", "CONCLUÍDO", "CANCELADO"])
        self.combo_turno = QComboBox()
        self.combo_turno.addItems(["Manhã", "Tarde"])

        form_layout.addRow("Placa/Chassi:", painel_placa)
        form_layout.addRow("Nome do Associado:", self.input_nome)
        form_layout.addRow("Serviço:", self.combo_servico)
        form_layout.addRow("Equipamento Extra:", self.combo_adicional)
        form_layout.addRow("Observação Geral:", self.input_obs_cadastro)
        form_layout.addRow("Técnico:", painel_tec)
        form_layout.addRow("Voluntário:", self.input_voluntario)
        form_layout.addRow("Endereço / CEP:", painel_end)
        form_layout.addRow("Valor Fipe:", self.input_valor_fipe)
        form_layout.addRow("Fipe (Categoria):", self.combo_fipe)
        form_layout.addRow("Situação:", self.combo_situacao)
        form_layout.addRow("Turno:", self.combo_turno)
        layout.addLayout(form_layout)

        self.btn_salvar_os = QPushButton("Salvar OS na Planilha")
        self.btn_salvar_os.clicked.connect(self.salvar_os)
        layout.addWidget(self.btn_salvar_os)
        layout.addStretch()
        widget.setLayout(layout)
        return widget

    def abrir_radar_web(self):
        cep = self.input_cep.text().strip()
        if not cep:
            return QMessageBox.warning(self, "Atenção", "Preencha o CEP do cliente primeiro ou puxe pela Placa!")
            
        if URL_WEBAPP_RADAR == "SUA_URL_AQUI" or not URL_WEBAPP_RADAR:
            return QMessageBox.critical(self, "Erro de Configuração", "Você precisa colar o link gerado pelo Google Apps Script na variável URL_WEBAPP_RADAR dentro do main.py.")
            
        url = f"{URL_WEBAPP_RADAR}?cep={urllib.parse.quote(cep)}"
        webbrowser.open(url)

    def iniciar_busca_sga(self):
        termo = self.input_placa.text().strip()
        if not termo: return QMessageBox.warning(self, "Atenção", "Digite uma Placa ou Chassi.")
        self.btn_buscar_sga.setEnabled(False)
        self.tempo_restante = 60
        self.btn_buscar_sga.setText(f"⏳ Buscando... ({self.tempo_restante}s)")
        self.timer_busca = QTimer(self)
        self.timer_busca.timeout.connect(self.atualizar_timer_busca)
        self.timer_busca.start(1000) 
        self.worker_busca = WorkerBuscaSGA(termo)
        self.worker_busca.resultado.connect(lambda dados: self.finalizar_busca_sga(dados, termo))
        self.worker_busca.start()

    def atualizar_timer_busca(self):
        self.tempo_restante -= 1
        if self.tempo_restante > 0: self.btn_buscar_sga.setText(f"⏳ Buscando... ({self.tempo_restante}s)")
        else:
            self.btn_buscar_sga.setText("⏳ Aguardando resposta...")
            self.timer_busca.stop()

    def finalizar_busca_sga(self, dados_sga, termo):
        if hasattr(self, 'timer_busca'): self.timer_busca.stop()
        self.btn_buscar_sga.setEnabled(True)
        self.btn_buscar_sga.setText("🔎 Autocompletar Hinova")
        
        if dados_sga and dados_sga.get("nome"):
            self.input_nome.setText(dados_sga["nome"])
            placa_limpa = dados_sga.get("placa", termo)
            chassi = dados_sga.get("chassi", "")
            self.input_placa.setText(f"{placa_limpa} / {chassi}" if chassi else placa_limpa)
            
            if dados_sga.get("endereco"): self.input_regiao.setText(dados_sga.get("endereco"))
            if dados_sga.get("cep"): self.input_cep.setText(dados_sga.get("cep"))
                
            fipe = dados_sga.get("valor_fipe", 0.0)
            if fipe > 0:
                self.input_valor_fipe.setText(f"R$ {fipe:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
                if fipe >= 80000: self.combo_fipe.setCurrentText("Muito Alta")
                elif fipe >= 40000: self.combo_fipe.setCurrentText("Alta")
                else: self.combo_fipe.setCurrentText("Baixa")
            if dados_sga.get("nome_voluntario"): self.input_voluntario.setText(dados_sga.get("nome_voluntario"))
            QMessageBox.information(self, "Sucesso", "Dados importados do Hinova com sucesso!")
        else: QMessageBox.warning(self, "Não Encontrado", "Veículo não localizado na Hinova.")

    def salvar_os(self):
        self.btn_salvar_os.setText("⏳ Salvando dados...")
        self.btn_salvar_os.setEnabled(False)
        QApplication.processEvents() 
        try:
            servico = self.combo_servico.currentText()
            nome = self.input_nome.text().strip()
            placa = self.input_placa.text().strip().upper()
            tecnico = self.combo_tecnico.currentText()
            voluntario = self.input_voluntario.text().strip()
            
            regiao_texto = self.input_regiao.text().strip()
            cep_texto = self.input_cep.text().strip()
            regiao_completa = f"{regiao_texto} - CEP: {cep_texto}" if cep_texto else regiao_texto
            
            valor_fipe = self.input_valor_fipe.text().strip()
            fipe_cat = self.combo_fipe.currentText()
            situacao = self.combo_situacao.currentText()
            turno = self.combo_turno.currentText()
            adicional = self.combo_adicional.currentText()
            obs_geral = self.input_obs_cadastro.text().strip()

            if not nome or not placa: return

            if adicional == "+1 Tag Adicional": obs_geral = f"Atenção: Instalar 1 Rastreador e 1 Tag. {obs_geral}".strip()
            elif adicional == "+1 Rastreador Adicional": obs_geral = f"Atenção: Instalar 2 Rastreadores. {obs_geral}".strip()

            os_id = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
            nova_linha = [""] * 23
            nova_linha[0] = os_id
            nova_linha[1] = servico
            nova_linha[2] = nome
            nova_linha[3] = placa
            nova_linha[7] = tecnico
            nova_linha[8] = regiao_completa
            nova_linha[9] = voluntario
            nova_linha[10] = valor_fipe
            nova_linha[11] = fipe_cat
            nova_linha[12] = self.usuario_logado[1]
            nova_linha[14] = situacao
            nova_linha[15] = obs_geral
            nova_linha[16] = turno

            gc = obter_cliente_gspread()
            sh = gc.open_by_key(SHEET_ID_HOT).sheet1
            sh.append_row(nova_linha)
            
            if adicional != "Nenhum":
                linha_extra = list(nova_linha)
                linha_extra[0] = os_id + "_EXTRA"
                linha_extra[1] = f"10- Instalação (Adicional)" if "10" in servico else f"{servico} (Adicional)"
                linha_extra[15] = f"Registro sistêmico gerado para pagamento de {adicional}"
                sh.append_row(linha_extra)

            QMessageBox.information(self, "Sucesso", "OS cadastrada na planilha!")
            self.input_nome.clear()
            self.input_placa.clear()
            self.input_voluntario.clear()
            self.input_valor_fipe.clear()
            self.input_regiao.clear()
            self.input_cep.clear()
            self.input_obs_cadastro.clear()
            self.combo_adicional.setCurrentIndex(0)
        except Exception as e: QMessageBox.critical(self, "Erro", f"Falha ao salvar:\n{str(e)}")
        finally:
            self.btn_salvar_os.setText("Salvar OS na Planilha")
            self.btn_salvar_os.setEnabled(True)

    # --- ABA CONSULTA ---
    def criar_aba_consulta(self):
        widget = QWidget()
        layout = QVBoxLayout()
        painel_topo = QHBoxLayout()
        self.combo_fontes = QComboBox()
        self.combo_fontes.addItem("Carregando bases...")
        self.btn_carregar_dados = QPushButton("⬇ Puxar Dados")
        self.btn_carregar_dados.clicked.connect(self.carregar_tabela_sheets)
        self.btn_massa_emitir = QPushButton("🚀 Emitir OS Selecionadas")
        self.btn_massa_emitir.setObjectName("btnSucesso")
        self.btn_massa_emitir.clicked.connect(self.acao_massa_emitir)
        self.btn_massa_concluir = QPushButton("✅ Concluir Selecionadas")
        self.btn_massa_concluir.setStyleSheet("background-color: #2F855A; color: white;")
        self.btn_massa_concluir.clicked.connect(self.acao_massa_concluir)
        self.btn_virar_mes = QPushButton("🔄 Fechar Mês (HOT -> WARM)")
        self.btn_virar_mes.setObjectName("btnPerigo")
        self.btn_virar_mes.clicked.connect(self.executar_virada)
        painel_topo.addWidget(QLabel("Base:"))
        painel_topo.addWidget(self.combo_fontes)
        painel_topo.addWidget(self.btn_carregar_dados)
        painel_topo.addSpacing(30)
        painel_topo.addWidget(self.btn_massa_emitir)
        painel_topo.addWidget(self.btn_massa_concluir)
        painel_topo.addStretch()
        painel_topo.addWidget(self.btn_virar_mes)
        layout.addLayout(painel_topo)

        self.cabecalhos_visiveis = ["☐", "ID", "Serviço", "Nome", "Placa/Chassi", "Fipe", "Voluntário", "Técnico", "Situação", "Ações"]
        self.tabela = QTableWidget(0, len(self.cabecalhos_visiveis)) 
        self.tabela.setHorizontalHeaderLabels(self.cabecalhos_visiveis)
        self.tabela.setAlternatingRowColors(True)
        self.tabela.setShowGrid(False)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.setSelectionMode(QTableWidget.SelectionMode.NoSelection) 
        self.tabela.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.tabela.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch) 
        self.tabela.setColumnHidden(1, True)
        layout.addWidget(self.tabela)
        widget.setLayout(layout)
        return widget

    def atualizar_combobox_fontes(self):
        fontes = listar_fontes_disponiveis()
        self.combo_fontes.clear()
        self.combo_fontes.addItems(fontes)

    def executar_virada(self):
        mes_ano, ok = QInputDialog.getText(self, "Virar o Mês", "Digite o nome da aba para ser arquivada (Ex: Maio-2026):")
        if ok and mes_ano.strip():
            sucesso, msg = executar_virada_de_mes(mes_ano.strip())
            if sucesso:
                QMessageBox.information(self, "Sucesso", msg)
                self.atualizar_combobox_fontes()
                self.tabela.setRowCount(0)
            else: QMessageBox.warning(self, "Aviso", msg)

    def carregar_tabela_sheets(self):
        self.btn_carregar_dados.setText("⏳ Baixando dados...")
        self.btn_carregar_dados.setEnabled(False)
        QApplication.processEvents() 
        try:
            fonte_selecionada = self.combo_fontes.currentText()
            if "Carregando" in fonte_selecionada: return
            dados_crus = sincronizar_dados_sheets(fonte_selecionada)
            if not dados_crus: 
                self.tabela.setRowCount(0)
                return
            self.dados_em_memoria = dados_crus 
            self.tabela.setRowCount(len(self.dados_em_memoria))
            
            for row_idx, row_data in enumerate(self.dados_em_memoria):
                while len(row_data) < 23: row_data.append("")
                self.dados_em_memoria[row_idx] = row_data
                if row_idx % 10 == 0: QApplication.processEvents()
                
                if "_EXTRA" in row_data[0]: self.tabela.setRowHidden(row_idx, True)
                
                chk_item = QTableWidgetItem("")
                chk_item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
                chk_item.setCheckState(Qt.CheckState.Unchecked)
                self.tabela.setItem(row_idx, 0, chk_item)
                
                textos_resumidos = [row_data[0], row_data[1], row_data[2], row_data[3], row_data[11], row_data[9], row_data[7], row_data[14]]
                for i, txt in enumerate(textos_resumidos):
                    item = QTableWidgetItem(str(txt))
                    if i != 2: item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.tabela.setItem(row_idx, i+1, item)
                
                painel_botoes = QWidget()
                layout_botoes = QHBoxLayout(painel_botoes)
                layout_botoes.setContentsMargins(2, 2, 2, 2)
                layout_botoes.setSpacing(2)
                
                btn_info = QPushButton("ℹ️ Info")
                btn_info.setObjectName("btnAcaoGrid")
                btn_info.clicked.connect(lambda _, r=row_idx: self.abrir_dialogo_edicao(r))
                btn_emitir = QPushButton("🚀 Enviar")
                btn_emitir.setObjectName("btnAcaoGrid")
                btn_emitir.setStyleSheet("background-color: #2D3748; color: white;")
                btn_emitir.clicked.connect(lambda _, r=row_idx: self.acao_linha_emitir(r))
                btn_concluir = QPushButton("✅ Concluir")
                btn_concluir.setObjectName("btnAcaoGrid")
                btn_concluir.setStyleSheet("background-color: #2F855A; color: white;")
                btn_concluir.clicked.connect(lambda _, r=row_idx: self.acao_linha_concluir(r))
                
                layout_botoes.addWidget(btn_info)
                layout_botoes.addWidget(btn_emitir)
                layout_botoes.addWidget(btn_concluir)
                self.tabela.setCellWidget(row_idx, 9, painel_botoes)
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro no Grid: {e}")
        finally:
            self.btn_carregar_dados.setText("⬇ Puxar Dados")
            self.btn_carregar_dados.setEnabled(True)

    def abrir_dialogo_edicao(self, row_idx):
        os_data = self.dados_em_memoria[row_idx]
        fonte_atual = self.combo_fontes.currentText()
        dialog = EditOSDialog(self, os_data, self.wp_client, fonte_atual)
        if dialog.exec(): self.carregar_tabela_sheets()

    def acao_linha_emitir(self, row_idx):
        if not self.wp_client.is_connected: return QMessageBox.critical(self, "Offline", "WhatsApp não está conectado!")
        os_data = self.dados_em_memoria[row_idx]
        self._processar_emissao(os_data)
        self.carregar_tabela_sheets()

    def acao_linha_concluir(self, row_idx):
        os_data = self.dados_em_memoria[row_idx]
        self._processar_baixa(os_data)
        self.carregar_tabela_sheets()

    def obter_linhas_selecionadas(self):
        linhas = []
        for row in range(self.tabela.rowCount()):
            if not self.tabela.isRowHidden(row):
                chk = self.tabela.item(row, 0)
                if chk and chk.checkState() == Qt.CheckState.Checked: linhas.append(row)
        return linhas

    def acao_massa_emitir(self):
        if not self.wp_client.is_connected: return QMessageBox.critical(self, "Offline", "WhatsApp não está conectado!")
        linhas = self.obter_linhas_selecionadas()
        if not linhas: return QMessageBox.warning(self, "Aviso", "Nenhuma linha selecionada.")
        self.btn_massa_emitir.setText("⏳ Processando Lote...")
        self.btn_massa_emitir.setEnabled(False)
        sucessos = 0
        try:
            for r in linhas:
                QApplication.processEvents() 
                if self._processar_emissao(self.dados_em_memoria[r], silencioso=True): sucessos += 1
            QMessageBox.information(self, "Lote Finalizado", f"{sucessos} Ordens de Serviço enviadas!")
        finally:
            self.btn_massa_emitir.setText("🚀 Emitir OS Selecionadas")
            self.btn_massa_emitir.setEnabled(True)
            self.carregar_tabela_sheets()

    def acao_massa_concluir(self):
        linhas = self.obter_linhas_selecionadas()
        if not linhas: return QMessageBox.warning(self, "Aviso", "Nenhuma linha selecionada.")
        self.btn_massa_concluir.setText("⏳ Concluindo...")
        self.btn_massa_concluir.setEnabled(False)
        try:
            for r in linhas:
                QApplication.processEvents() 
                self._processar_baixa(self.dados_em_memoria[r], silencioso=True)
            QMessageBox.information(self, "Lote Finalizado", f"{len(linhas)} baixas concluídas!")
        finally:
            self.btn_massa_concluir.setText("✅ Concluir Selecionadas")
            self.btn_massa_concluir.setEnabled(True)
            self.carregar_tabela_sheets()

    def _processar_emissao(self, os_data, silencioso=False):
        placa = os_data[3]
        servico_bruto = str(os_data[1])
        tecnico = os_data[7]
        if "10" in servico_bruto: servico_msg = "10- Instalação"
        elif "14" in servico_bruto: servico_msg = "14- Retirada"
        elif "15" in servico_bruto: servico_msg = "15- Manutenção"
        else: servico_msg = servico_bruto
        observacao = os_data[15] if len(os_data) > 15 and os_data[15] else "Sem observações extras"
        
        conn = get_connection()
        c = conn.cursor()
        c.execute("SELECT grupo_jid FROM tecnico_grupos WHERE tecnico_nome = ?", (tecnico,))
        res = c.fetchone()
        conn.close()
        
        if not res or not res[0]:
            if not silencioso: QMessageBox.warning(self, "Aviso", f"O técnico '{tecnico}' não possui grupo de WhatsApp vinculado.")
            return False
            
        grupo_jid = res[0]
        link_pdf, status = emitir_link_termo_sga(placa, servico_bruto)
        if not link_pdf:
            if not silencioso:
                msg_erro = f"Não foi possível gerar o link para {placa}.\nO que a Hinova disse:\n{status}"
                QMessageBox.warning(self, "Emissão Cancelada", msg_erro)
            return False
        
        msg = f"⚠️ *NOVA ORDEM DE SERVIÇO*\n\n• *Cliente:* {os_data[2]}\n• *Placa:* {placa}\n• *Serviço:* {servico_msg}\n• *Observações:* {observacao}\n\n🔗 *Link SGA (Assinatura Oficial):*\n{link_pdf}"
        if self.wp_client.enviar_mensagem(grupo_jid, msg):
            os_data[5] = datetime.datetime.now().strftime("%d/%m/%Y")   
            os_data[12] = self.usuario_logado[1]                        
            atualizar_linha_planilha_por_id(os_data[0], os_data, self.combo_fontes.currentText())
            for linha in self.dados_em_memoria:
                if linha[0] == os_data[0] + "_EXTRA":
                    linha[5] = os_data[5]
                    linha[12] = os_data[12]
                    atualizar_linha_planilha_por_id(linha[0], linha, self.combo_fontes.currentText())
            if not silencioso: QMessageBox.information(self, "Sucesso", "OS Emitida e enviada!")
            return True
        else:
            if not silencioso: QMessageBox.warning(self, "Erro", "Falha ao enviar WPP.")
            return False

    def _processar_baixa(self, os_data, silencioso=False):
        fonte_atual = self.combo_fontes.currentText()
        os_data[6] = datetime.datetime.now().strftime("%d/%m/%Y")  
        os_data[13] = self.usuario_logado[1]                        
        os_data[14] = "CONCLUÍDO"
        if "HOT" not in fonte_atual: mover_os_para_hot(os_data[0], os_data, fonte_atual)
        else: atualizar_linha_planilha_por_id(os_data[0], os_data, fonte_atual)
        for linha in self.dados_em_memoria:
            if linha[0] == os_data[0] + "_EXTRA":
                linha[6] = os_data[6]
                linha[13] = os_data[13]
                linha[14] = "CONCLUÍDO"
                if "HOT" not in fonte_atual: mover_os_para_hot(linha[0], linha, fonte_atual)
                else: atualizar_linha_planilha_por_id(linha[0], linha, fonte_atual)
        return True

    # --- ABA AUDITORIA E PDF ---
    def criar_aba_auditoria(self):
        widget = QWidget()
        layout_principal = QHBoxLayout()
        painel_esquerdo = QVBoxLayout()
        lbl_periodo = QLabel("Período do Relatório:")
        self.combo_periodo_auditoria = QComboBox()
        self.combo_periodo_auditoria.addItems(["Últimos 7 dias", "Últimos 14 dias", "Neste Mês", "Todo o Histórico"])
        self.combo_periodo_auditoria.currentTextChanged.connect(self.recalcular_auditoria_atual)
        lbl_lista = QLabel("Selecione o Técnico:")
        self.lista_tecnicos_auditoria = QListWidget()
        self.lista_tecnicos_auditoria.itemClicked.connect(self.carregar_relatorio_tecnico)
        self.lista_tecnicos_auditoria.setFixedWidth(230)
        painel_esquerdo.addWidget(lbl_periodo)
        painel_esquerdo.addWidget(self.combo_periodo_auditoria)
        painel_esquerdo.addWidget(lbl_lista)
        painel_esquerdo.addWidget(self.lista_tecnicos_auditoria)
        layout_principal.addLayout(painel_esquerdo)
        
        painel_direito = QVBoxLayout()
        painel_topo_dir = QHBoxLayout()
        self.btn_enviar_wpp = QPushButton("📤 ENVIAR PARA TÉCNICO")
        self.btn_enviar_wpp.clicked.connect(self.enviar_relatorio_whatsapp)
        self.btn_gerar_pdf = QPushButton("📥 SALVAR PDF NO PC")
        self.btn_gerar_pdf.clicked.connect(self.gerar_pdf_report)
        painel_topo_dir.addStretch()
        painel_topo_dir.addWidget(self.btn_enviar_wpp)
        painel_topo_dir.addWidget(self.btn_gerar_pdf)
        painel_direito.addLayout(painel_topo_dir)
        
        grupo_resumo = QGroupBox("Serviços Concluídos no Período")
        layout_resumo = QHBoxLayout()
        self.lbl_7_dias = QLabel("Total de Serviços:\n0")
        self.lbl_14_dias = QLabel("Total KM Rodados:\n0 km")
        self.lbl_mes = QLabel("Total a Reembolsar:\nR$ 0,00")
        estilo_card = "background-color: #4A5568; color: white; border-radius: 6px; padding: 12px; font-size: 14px; font-weight: bold; text-align: center;"
        self.lbl_7_dias.setStyleSheet(estilo_card)
        self.lbl_14_dias.setStyleSheet(estilo_card)
        self.lbl_mes.setStyleSheet(estilo_card)
        self.lbl_7_dias.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_14_dias.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_mes.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout_resumo.addWidget(self.lbl_7_dias)
        layout_resumo.addWidget(self.lbl_14_dias)
        layout_resumo.addWidget(self.lbl_mes)
        grupo_resumo.setLayout(layout_resumo)
        painel_direito.addWidget(grupo_resumo)
        
        grupo_filtros = QGroupBox("Filtrar por Tipo de Serviço")
        layout_filtros = QHBoxLayout()
        self.chk_instalacao = QCheckBox("Instalações (10)")
        self.chk_retirada = QCheckBox("Retiradas (14)")
        self.chk_manutencao = QCheckBox("Manutenções (15)")
        self.chk_improdutiva = QCheckBox("Visitas Improdutivas")
        for chk in [self.chk_instalacao, self.chk_retirada, self.chk_manutencao, self.chk_improdutiva]:
            chk.setChecked(True)
            chk.stateChanged.connect(self.filtrar_tabela_auditoria)
            layout_filtros.addWidget(chk)
        grupo_filtros.setLayout(layout_filtros)
        painel_direito.addWidget(grupo_filtros)
        
        self.lbl_os_selecionada = QLabel("OS Selecionada para Vínculo: NENHUMA")
        painel_direito.addWidget(self.lbl_os_selecionada)
        self.tree_auditoria = QTreeWidget()
        self.tree_auditoria.setHeaderLabels(["Data Baixa", "Serviço", "Placa / Detalhes", "Associado / KM", "Situação / Valor R$"])
        self.tree_auditoria.header().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tree_auditoria.itemSelectionChanged.connect(self.atualizar_os_selecionada_auditoria)
        painel_direito.addWidget(self.tree_auditoria)
        
        grupo_deslocamento = QGroupBox("Lançar Deslocamento (Automático)")
        layout_desl = QGridLayout()
        self.input_partida = QLineEdit()
        self.input_destino = QLineEdit()
        self.input_km = QLineEdit()
        self.input_valor_km = QLineEdit("1.00")
        self.btn_salvar_deslocamento = QPushButton("Vincular Rota à OS")
        self.btn_salvar_deslocamento.clicked.connect(self.salvar_deslocamento_click)
        layout_desl.addWidget(self.input_partida, 0, 0)
        layout_desl.addWidget(self.input_destino, 0, 1)
        layout_desl.addWidget(self.input_km, 1, 0)
        layout_desl.addWidget(self.input_valor_km, 1, 1)
        layout_desl.addWidget(self.btn_salvar_deslocamento, 1, 2)
        grupo_deslocamento.setLayout(layout_desl)
        painel_direito.addWidget(grupo_deslocamento)
        
        grupo_gastos = QGroupBox("Lançar Gastos Extras Gerais")
        layout_gastos = QGridLayout()
        self.input_gasto_desc = QLineEdit()
        self.input_gasto_valor = QLineEdit()
        self.btn_salvar_gasto = QPushButton("Vincular Gasto à OS")
        self.btn_salvar_gasto.clicked.connect(self.salvar_gasto_extra_click)
        layout_gastos.addWidget(self.input_gasto_desc, 0, 0)
        layout_gastos.addWidget(self.input_gasto_valor, 0, 1)
        layout_gastos.addWidget(self.btn_salvar_gasto, 0, 2)
        grupo_gastos.setLayout(layout_gastos)
        painel_direito.addWidget(grupo_gastos)
        
        layout_principal.addLayout(painel_direito)
        widget.setLayout(layout_principal)
        return widget

    def atualizar_lista_tecnicos_auditoria(self):
        self.lista_tecnicos_auditoria.clear()
        self.lista_tecnicos_auditoria.addItem("🌟 VISÃO GERAL (TODOS)")
        tecnicos = listar_tecnicos()
        self.lista_tecnicos_auditoria.addItems(tecnicos)
        
    def recalcular_auditoria_atual(self):
        if self.lista_tecnicos_auditoria.currentItem():
            self.carregar_relatorio_tecnico(self.lista_tecnicos_auditoria.currentItem())

    def carregar_relatorio_tecnico(self, item):
        tecnico_selecionado = item.text()
        visao_geral = (tecnico_selecionado == "🌟 VISÃO GERAL (TODOS)")
        self.os_selecionada_para_gasto = None
        if not self.dados_auditoria_cache:
            dados_totais = []
            fontes = listar_fontes_disponiveis()
            for f in fontes:
                if "COLD" not in f:
                    dados = sincronizar_dados_sheets(f)
                    for d in dados:
                        while len(d) < 23: d.append("")
                        d.append(f)
                    dados_totais.extend(dados)
            self.dados_auditoria_cache = dados_totais
        hoje = datetime.datetime.now()
        periodo_selecionado = self.combo_periodo_auditoria.currentText()
        if "7 dias" in periodo_selecionado: data_inicio = hoje - datetime.timedelta(days=7)
        elif "14 dias" in periodo_selecionado: data_inicio = hoje - datetime.timedelta(days=14)
        elif "Mês" in periodo_selecionado: data_inicio = hoje.replace(day=1)
        else: data_inicio = datetime.datetime(2000, 1, 1)
        self.data_inicio_pdf = data_inicio
        self.data_fim_pdf = hoje
        
        linhas_para_tabela = []
        for linha in self.dados_auditoria_cache:
            if (visao_geral or linha[7].strip().upper() == tecnico_selecionado.strip().upper()) and linha[14].strip().upper() == "CONCLUÍDO" and linha[6].strip():
                try:
                    data_conclusao = datetime.datetime.strptime(linha[6], "%d/%m/%Y")
                    if data_conclusao >= data_inicio.replace(hour=0, minute=0, second=0): linhas_para_tabela.append(linha)
                except ValueError: pass
        self.dados_auditoria_tecnico = linhas_para_tabela
        self.filtrar_tabela_auditoria(visao_geral)

    def filtrar_tabela_auditoria(self, visao_geral=False):
        if not hasattr(self, 'dados_auditoria_tecnico'): return
        self.tree_auditoria.clear()
        self.linhas_exibidas_auditoria = []
        tot_servicos, tot_km, tot_reembolso = 0, 0.0, 0.0
        
        for os_data in self.dados_auditoria_tecnico:
            servico = str(os_data[1]).upper()
            exibir = False
            if self.chk_instalacao.isChecked() and "10" in servico: exibir = True
            elif self.chk_retirada.isChecked() and "14" in servico: exibir = True
            elif self.chk_manutencao.isChecked() and "15" in servico: exibir = True
            elif self.chk_improdutiva.isChecked() and "IMPRODUTIVA" in servico: exibir = True
            
            if exibir:
                coluna_nome = os_data[2] if not visao_geral else f"{os_data[2]} ({os_data[7]})"
                parent_item = QTreeWidgetItem([os_data[6], os_data[1], os_data[3], coluna_nome, os_data[14]])
                parent_item.setData(0, Qt.ItemDataRole.UserRole, os_data)
                
                if "_EXTRA" in os_data[0]:
                    for col in range(5): parent_item.setForeground(col, Qt.GlobalColor.darkGray)
                    parent_item.setText(2, os_data[3] + " [ADICIONAL]")
                
                tot_servicos += 1
                if len(os_data) > 20 and os_data[20].strip():
                    child = QTreeWidgetItem(["", "↳ Deslocamento", os_data[17], f"{os_data[18]} ({os_data[19]})", os_data[20]])
                    parent_item.addChild(child)
                    try: tot_km += float(os_data[18].replace(" km", "").strip())
                    except: pass
                    try: tot_reembolso += float(os_data[20].replace("R$", "").strip())
                    except: pass
                if len(os_data) > 22 and os_data[22].strip():
                    child = QTreeWidgetItem(["", "↳ Gasto Extra", os_data[21], "", os_data[22]])
                    parent_item.addChild(child)
                    try: tot_reembolso += float(os_data[22].replace("R$", "").strip())
                    except: pass
                self.tree_auditoria.addTopLevelItem(parent_item)
                self.linhas_exibidas_auditoria.append(os_data)
                
        self.lbl_7_dias.setText(f"Total: {tot_servicos}")
        self.lbl_14_dias.setText(f"KM: {tot_km:.1f} km")
        self.lbl_mes.setText(f"Reembolso: R$ {tot_reembolso:.2f}")

    def atualizar_os_selecionada_auditoria(self):
        item = self.tree_auditoria.currentItem()
        if not item: return
        if item.parent(): item = item.parent()
        os_data = item.data(0, Qt.ItemDataRole.UserRole)
        if os_data: self.os_selecionada_para_gasto = os_data

    def salvar_gasto_extra_click(self):
        if not self.os_selecionada_para_gasto: return
        desc, valor_str = self.input_gasto_desc.text().strip(), self.input_gasto_valor.text().strip().replace("R$", "").replace(",", ".")
        try:
            valor = float(valor_str)
            os_data = self.os_selecionada_para_gasto
            while len(os_data) < 23: os_data.append("")
            os_data[21], os_data[22] = desc, f"R$ {valor:.2f}"
            atualizar_linha_planilha_por_id(os_data[0], os_data[:23], os_data[23] if len(os_data) > 23 else "HOT (Vigente)")
            self.recalcular_auditoria_atual()
            self.input_gasto_desc.clear()
            self.input_gasto_valor.clear()
        except: pass

    def salvar_deslocamento_click(self):
        if not self.os_selecionada_para_gasto: return
        partida, destino, km_str = self.input_partida.text().strip(), self.input_destino.text().strip(), self.input_km.text().strip()
        try:
            km = float(km_str)
            os_data = self.os_selecionada_para_gasto
            while len(os_data) < 23: os_data.append("")
            os_data[17], os_data[18], os_data[19], os_data[20] = f"{partida} ➜ {destino}", f"{km} km", "R$ 1.00/km", f"R$ {km:.2f}"
            atualizar_linha_planilha_por_id(os_data[0], os_data[:23], os_data[23] if len(os_data) > 23 else "HOT (Vigente)")
            self.recalcular_auditoria_atual()
            self.input_partida.clear()
            self.input_destino.clear()
            self.input_km.clear()
            self.input_valor_km.setText("1.00")
        except: pass

    def _gerar_html_relatorio(self):
        item_tec = self.lista_tecnicos_auditoria.currentItem()
        nome_tec_puro = item_tec.text() if item_tec else "Não Selecionado"
        nome_tec_exibicao = nome_tec_puro if nome_tec_puro != "🌟 VISÃO GERAL (TODOS)" else "TODOS OS TÉCNICOS (VISÃO GERAL)"
        periodo = self.combo_periodo_auditoria.currentText()
        str_inicio = self.data_inicio_pdf.strftime("%d/%m/%Y") if self.data_inicio_pdf.year > 2000 else "Início das Operações"
        str_fim = self.data_fim_pdf.strftime("%d/%m/%Y")
        dt_emissao = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
        
        html = f"""<html><head><style>
        body{{font-family:'Segoe UI',Arial,sans-serif;color:#2D3748;font-size:11pt;}}
        h1{{color:#4A5568;font-size:18pt;border-bottom:2px solid #CBD5E0;padding-bottom:5px;margin-bottom:5px;}}
        h2{{color:#718096;font-size:13pt;margin-top:0px;}}
        .meta{{background-color:#F7FAFC;padding:10px;border-left:4px solid #4A5568;margin-bottom:20px;}}
        table{{width:100%;border-collapse:collapse;margin-top:10px;}}
        th{{background-color:#EDF2F7;color:#2D3748;text-align:left;padding:8px;font-size:10pt;border:1px solid #E2E8F0;}}
        td{{padding:8px;border-bottom:1px solid #E2E8F0;font-size:10pt;}}
        .sub-row td{{background-color:#F8F9FA;font-size:9pt;color:#2C5282;padding-left:20px;border-bottom:none;}}
        .sub-row-red td{{background-color:#FFF5F5;font-size:9pt;color:#C53030;padding-left:20px;border-bottom:none;}}
        .resumo{{margin-top:20px;text-align:right;font-size:12pt;}}
        .resumo-total{{font-size:15pt;font-weight:bold;color:#2F855A;margin-top:10px;}}
        </style></head><body><h1>ZEN SEGUROS - RELATÓRIO DE AUDITORIA</h1><h2>Relatório de Serviços Realizados</h2>
        <div class="meta"><b>Nome do Técnico:</b> {nome_tec_exibicao}<br><b>Período:</b> De: {str_inicio} Até: {str_fim} ({periodo})<br><b>Data de Emissão:</b> {dt_emissao}</div>
        <table><tr><th>Data Baixa</th><th>Serviço</th><th>Placa</th><th>Associado</th><th>Situação</th></tr>"""
        
        tot_servicos = 0
        tot_km = 0.0
        tot_gastos_extras = 0.0
        tot_deslocamento = 0.0

        for os_data in self.linhas_exibidas_auditoria:
            tot_servicos += 1
            marcacao_extra = " [ADICIONAL]" if "_EXTRA" in os_data[0] else ""
            coluna_nome = os_data[2] if nome_tec_puro != "🌟 VISÃO GERAL (TODOS)" else f"{os_data[2]} ({os_data[7]})"
            html += f"<tr><td>{os_data[6]}</td><td>{os_data[1]}</td><td>{os_data[3]}{marcacao_extra}</td><td>{coluna_nome}</td><td><b>{os_data[14]}</b></td></tr>"
            
            if len(os_data) > 20 and os_data[20].strip():
                html += f'<tr class="sub-row"><td colspan="5">↳ <b>Deslocamento:</b> Rota: {os_data[17]} | KM: {os_data[18]} ({os_data[19]}) | <b>Valor: {os_data[20]}</b></td></tr>'
                try: tot_km += float(os_data[18].replace(" km", "").strip())
                except: pass
                try: tot_deslocamento += float(os_data[20].replace("R$", "").strip())
                except: pass

            if len(os_data) > 22 and os_data[22].strip():
                html += f'<tr class="sub-row-red"><td colspan="5">↳ <b>Gasto Extra:</b> Motivo: {os_data[21]} | <b>Valor: {os_data[22]}</b></td></tr>'
                try: tot_gastos_extras += float(os_data[22].replace("R$", "").strip())
                except: pass

        html += f"""</table><div class="resumo">Total de OS: <b>{tot_servicos} concluídas</b><br>Quilometragem Total: <b>{tot_km:.1f} km</b><br>Total Reembolso Deslocamento: <b>R$ {tot_deslocamento:.2f}</b><br>Total Gastos Extras: <b>R$ {tot_gastos_extras:.2f}</b><br><div class="resumo-total">Valor Total a Pagar: R$ {(tot_deslocamento + tot_gastos_extras):.2f}</div></div></body></html>"""
        return html, nome_tec_puro

    def gerar_pdf_report(self):
        if not hasattr(self, 'linhas_exibidas_auditoria') or not self.linhas_exibidas_auditoria: return QMessageBox.warning(self, "Atenção", "Não há dados na tabela.")
        html, nome_tec = self._gerar_html_relatorio()
        nome_arquivo_sugerido = f"Relatorio_{nome_tec.replace(' ', '_')}.pdf" if "VISÃO" not in nome_tec else "Relatorio_Mestre_Todos_Tecnicos.pdf"
        caminho_arquivo, _ = QFileDialog.getSaveFileName(self, "Salvar Relatório PDF", nome_arquivo_sugerido, "PDF Files (*.pdf)")
        if not caminho_arquivo: return
        try:
            documento = QTextDocument()
            documento.setHtml(html)
            impressora_pdf = QPdfWriter(caminho_arquivo)
            layout = QPageLayout()
            layout.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
            impressora_pdf.setPageLayout(layout)
            documento.print(impressora_pdf)
            QMessageBox.information(self, "Sucesso", "Relatório PDF gerado com sucesso!")
        except Exception as e: QMessageBox.critical(self, "Erro", f"Erro ao gerar PDF: {e}")

    def enviar_relatorio_whatsapp(self):
        item = self.lista_tecnicos_auditoria.currentItem()
        if item and "VISÃO GERAL" in item.text(): return QMessageBox.warning(self, "Aviso", "O relatório mestre não pode ser enviado pelo WhatsApp.")
        if not self.wp_client.is_connected: return QMessageBox.warning(self, "Aviso", "O WhatsApp não está conectado! Por favor, escaneie o QR Code na aba de Automação.")
        if not hasattr(self, 'linhas_exibidas_auditoria') or not self.linhas_exibidas_auditoria: return QMessageBox.warning(self, "Atenção", "Não há dados na tabela para enviar. Selecione um técnico e um período.")

        html, nome_tec = self._gerar_html_relatorio()
        conn = get_connection()
        c = conn.cursor()
        c.execute("SELECT grupo_jid FROM tecnico_grupos WHERE tecnico_nome = ?", (nome_tec,))
        res = c.fetchone()
        conn.close()

        if not res or not res[0]: return QMessageBox.warning(self, "Aviso", f"Técnico '{nome_tec}' sem grupo WPP vinculado.")
        grupo_jid = res[0]

        self.btn_enviar_wpp.setText("⏳ Processando Arquivo e Enviando...")
        self.btn_enviar_wpp.setEnabled(False)
        QApplication.processEvents()

        try:
            temp_path = os.path.join(tempfile.gettempdir(), f"Fechamento_{nome_tec.replace(' ', '_')}.pdf")
            doc = QTextDocument()
            doc.setHtml(html)
            printer = QPdfWriter(temp_path)
            layout = QPageLayout()
            layout.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
            printer.setPageLayout(layout)
            doc.print(printer)
            with open(temp_path, "rb") as f: pdf_b64 = base64.b64encode(f.read()).decode('utf-8')
            hoje = datetime.datetime.now()
            dias_para_sexta = 4 - hoje.weekday() 
            if dias_para_sexta <= 0: dias_para_sexta += 7
            proxima_sexta = hoje + datetime.timedelta(days=dias_para_sexta)
            str_p = proxima_sexta.strftime("%d/%m/%Y às 14:30")
            str_inicio = self.data_inicio_pdf.strftime("%d/%m/%Y") if self.data_inicio_pdf.year > 2000 else "Início das Operações"
            str_fim = self.data_fim_pdf.strftime("%d/%m/%Y")
            horario_agora = hoje.strftime("%H:%M:%S")

            filename = f"Fechamento_Auditoria_{nome_tec.replace(' ', '_')}.pdf"
            caption = f"Olá! Tudo bem?\n\n📝 *Relatório para verificação e emissão de nota fiscal*\n👤 Técnico: {nome_tec}\n📅 Período: De {str_inicio} a {str_fim}: {horario_agora}\n📅 Prazo para envio: {str_p}\n\n⚠️ Atenção:\nOs serviços realizados a partir desse momento serão considerados no próximo fechamento."
            
            if self.wp_client.enviar_arquivo_pdf(grupo_jid, pdf_b64, filename, caption): QMessageBox.information(self, "Sucesso", "O PDF foi disparado para o WhatsApp do técnico!")
            else: QMessageBox.warning(self, "Erro", "A integração falhou ao tentar enviar o arquivo para o WhatsApp.")
            try: os.remove(temp_path)
            except: pass
        except Exception as e: QMessageBox.critical(self, "Erro", f"Erro crítico durante envio: {e}")
        finally:
            self.btn_enviar_wpp.setText("📤 ENVIAR PARA TÉCNICO")
            self.btn_enviar_wpp.setEnabled(True)

    # --- ABA CONFIGURACOES E AUTOMACAO (WHATSAPP) ---
    def criar_aba_config_tecnicos(self):
        widget = QWidget()
        layout = QVBoxLayout()
        form_layout = QFormLayout()
        self.combo_config_tecnico = QComboBox()
        self.combo_config_tecnico.addItems(listar_tecnicos())
        self.combo_config_grupo = QComboBox()
        self.combo_config_grupo.addItem("Clique em Buscar...")
        btn_b = QPushButton("🔄 Buscar Grupos")
        btn_b.clicked.connect(self.carregar_grupos_whatsapp)
        form_layout.addRow("Técnico:", self.combo_config_tecnico)
        form_layout.addRow("Grupos:", btn_b)
        form_layout.addRow("Destino:", self.combo_config_grupo)
        layout.addLayout(form_layout)
        
        btn_v = QPushButton("💾 Salvar Rota")
        btn_v.clicked.connect(self.salvar_vinculo_tecnico_grupo)
        layout.addWidget(btn_v)
        
        self.tabela_mapeamentos = QTableWidget(0, 3)
        self.tabela_mapeamentos.setHorizontalHeaderLabels(["Nome do Técnico", "Nome do Grupo", "ID Oculto (JID)"])
        self.tabela_mapeamentos.setAlternatingRowColors(True)
        self.tabela_mapeamentos.setShowGrid(False)
        self.tabela_mapeamentos.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.tabela_mapeamentos)
        
        self.atualizar_tabela_mapeamentos_local()
        widget.setLayout(layout)
        return widget

    def salvar_vinculo_tecnico_grupo(self):
        t, g = self.combo_config_tecnico.currentText(), self.combo_config_grupo.currentText()
        jid = self.mapa_grupos_wpp.get(g)
        if jid:
            conn = get_connection()
            conn.cursor().execute("INSERT OR REPLACE INTO tecnico_grupos VALUES (?,?,?)", (t, jid, g))
            conn.commit()
            conn.close()
            self.atualizar_tabela_mapeamentos_local()
            QMessageBox.information(self, "OK", "Vinculo Salvo!")

    def atualizar_tabela_mapeamentos_local(self):
        dados = listar_mapeamentos_salvos()
        self.tabela_mapeamentos.setRowCount(len(dados))
        for row_idx, row_data in enumerate(dados):
            for col_idx, col_value in enumerate(row_data):
                self.tabela_mapeamentos.setItem(row_idx, col_idx, QTableWidgetItem(str(col_value)))

    def carregar_grupos_whatsapp(self):
        if not self.wp_client.is_connected: return QMessageBox.warning(self, "Aviso", "O sistema ainda não se conectou ao WhatsApp. Aguarde a mensagem verde na aba do QR Code.")
        self.combo_config_grupo.clear()
        self.combo_config_grupo.addItem("⏳ Buscando grupos...")
        QApplication.processEvents()
        
        grupos = self.wp_client.obter_grupos_conectados()
        self.combo_config_grupo.clear()
        if not grupos: return QMessageBox.warning(self, "Aviso", "Nenhum grupo encontrado.")
            
        self.mapa_grupos_wpp = {}
        for g in grupos:
            self.combo_config_grupo.addItem(g["nome"])
            self.mapa_grupos_wpp[g["nome"]] = g["jid"] 
        QMessageBox.information(self, "Sucesso", f"{len(grupos)} grupos carregados.")

    def criar_aba_automacao(self):
        widget = QWidget()
        layout = QVBoxLayout()
        layout.addStretch()
        painel_centro = QVBoxLayout()
        painel_centro.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_wp_status = QLabel("Aguardando motor WPPConnect...")
        self.lbl_wp_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_wp_status.setStyleSheet("font-size: 18px; font-weight: bold; color: #4A5568;")
        self.lbl_codigo_qr = QLabel()
        self.lbl_codigo_qr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_codigo_qr.setMinimumHeight(300)
        self.btn_disparar = QPushButton("▶ DISPARAR GERAL - TODAS AS PENDENTES DO MÊS")
        self.btn_disparar.setObjectName("btnPerigo") 
        self.btn_disparar.clicked.connect(self.disparar_lote_pendentes)
        self.btn_disparar.setFixedWidth(400)
        lbl_info = QLabel("Busca todas as OS sem data de envio na aba HOT, emite os termos do Hinova e envia para todos os grupos mapeados.")
        lbl_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_info.setStyleSheet("color: #718096; margin-top: 10px;")
        painel_centro.addWidget(self.lbl_wp_status)
        painel_centro.addWidget(self.lbl_codigo_qr)
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_disparar)
        btn_layout.addStretch()
        painel_centro.addLayout(btn_layout)
        painel_centro.addWidget(lbl_info)
        layout.addLayout(painel_centro)
        layout.addStretch()
        widget.setLayout(layout)
        return widget

    def disparar_lote_pendentes(self):
        dados = sincronizar_dados_sheets("HOT (Vigente)")
        for l in dados:
            if not l[5].strip() and "_EXTRA" not in str(l[0]): self._processar_emissao(l)

    def mostrar_qr_code(self, base64_string):
        try:
            qr_bytes = base64.b64decode(base64_string)
            pixmap = QPixmap()
            pixmap.loadFromData(qr_bytes)
            self.lbl_codigo_qr.setStyleSheet("background-color: #FFFFFF; padding: 10px; border-radius: 8px;")
            self.lbl_codigo_qr.setPixmap(pixmap.scaled(280, 280, Qt.AspectRatioMode.KeepAspectRatio))
            self.lbl_wp_status.setText("📱 Leia o QR Code com o seu WhatsApp")
        except Exception as e: print(f"Erro QR: {e}")

    def atualizar_status_whatsapp(self, status):
        self.lbl_wp_status.setText(status)
        if "Conectado" in status: 
            self.lbl_codigo_qr.clear()
            self.lbl_codigo_qr.setStyleSheet("")
            self.lbl_wp_status.setText("✅ WhatsApp Conectado e Operando!")
            self.lbl_wp_status.setStyleSheet("font-size: 22px; font-weight: bold; color: #2F855A;")

class AppController:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.app.setStyleSheet(checar_tema_windows())
        inicializar_banco_dados()
        self.login_window = LoginWindow(self.iniciar_main_window)
    def run(self):
        self.login_window.show()
        sys.exit(self.app.exec())
    def iniciar_main_window(self, usuario):
        self.main_window = MainWindow(usuario)
        self.main_window.show()
        self.login_window.close()

if __name__ == "__main__":
    controller = AppController()
    controller.run()