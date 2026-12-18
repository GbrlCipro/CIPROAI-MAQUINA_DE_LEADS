from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

NOME_CAMPANHA = "Ponto Eletrônico BRdata"
PLANILHA = BASE_DIR / "dados" / "lista_pontoEletronico.csv"
RELATORIO = BASE_DIR / "relatorios" / "envios_ponto_eletronico.csv"
RELATORIO_LIGACAO = BASE_DIR / "relatorios" / "para_ligar_ponto_eletronico.csv"

# Mídia anexada automaticamente via Ctrl+V na etapa de abertura
ANEXO_MIDIA = BASE_DIR / "arquivos" / "midia_mensagem.png"

# Usa Razão Social formatada (ex: "Comercio de Graos Ltda")
USAR_NOME_FANTASIA = False
SEGMENTAR_POR_CNAE = False
SEGMENTO_PADRAO = "ponto_eletronico"

MENSAGENS_ABERTURA = {
    "ponto_eletronico": (
        "Olá, {empresa}! Tudo bem? Aqui é {assinatura}, da BRdata.\n\n"
        "Você sabia que o BRdata ERP tem um módulo de Ponto Eletrônico? Os funcionários podem bater o ponto "
        "pelo celular, pelo computador ou por relógio de ponto, e o controle da jornada fica no mesmo sistema "
        "que vocês já utilizam no dia a dia, sem papel nem planilha.\n\n"
        "Se você quiser entender como funciona e qual formato faria mais sentido para a sua operação, "
        "é só me responder aqui que eu te explico, sem compromisso.\n\n"
        "Hoje, como vocês controlam o ponto dos funcionários?"
    )
}

MENSAGEM_FOLLOWUP = (
    "{saudacao} Só retomando minha mensagem anterior sobre o módulo de Ponto Eletrônico do BRdata ERP, sem pressa. "
    "Se fizer sentido conversar sobre como vocês controlam a jornada hoje, fico à disposição.\n\n"
    "Se preferir não receber mais contato, é só me avisar."
)