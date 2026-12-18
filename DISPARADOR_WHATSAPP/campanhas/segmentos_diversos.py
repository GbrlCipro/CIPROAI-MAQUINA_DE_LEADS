from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

NOME_CAMPANHA = "Diagnóstico de Gestão BRdata"
PLANILHA = BASE_DIR / "dados" / "lista_exportada.csv"
RELATORIO = BASE_DIR / "relatorios" / "envios_diagnostico.csv"
RELATORIO_LIGACAO = BASE_DIR / "relatorios" / "para_ligar_diagnostico.csv"

ANEXO_MIDIA = None
USAR_NOME_FANTASIA = True
SEGMENTAR_POR_CNAE = True

CNAE_SEGMENTOS = {
    "agro": ["5211", "011", "012", "0161", "4623", "4683"],
    "eventos": ["9001", "9002", "9003", "8230"],
    "marmoraria": ["2391"],
    "varejo": ["47", "46"],
}
SEGMENTO_PADRAO = "servicos"

DIAGNOSTICO_URL = "https://brdata.inf.br/diagnostico.html"
ENVIAR_LINK_NA_ABERTURA = False

_FECHO = " Se não fizer sentido, é só me avisar que não te chamo mais."

MENSAGENS_ABERTURA = {
    "agro": [
        "{saudacao} Aqui é {assinatura}, da BRdata, software house de Rio Verde-GO que atende armazéns de grãos e empresas do agro. "
        "Temos um diagnóstico gratuito de 2 minutos sobre como vocês controlam hoje recebimento, estoque e contratos. Posso te enviar o link?" + _FECHO,
        "{saudacao} Sou {assinatura}, da BRdata (Rio Verde-GO). Como vocês controlam hoje o estoque e os contratos de compra e venda de grãos: "
        "sistema, planilhas ou um misto? Temos um diagnóstico rápido e gratuito que aponta prioridades, se quiser conhecer." + _FECHO,
    ],
    "eventos": [
        "{saudacao} Aqui é {assinatura}, da BRdata, software house de Rio Verde-GO que atende produtoras de eventos e artistas. "
        "Temos um diagnóstico gratuito de 2 minutos sobre como vocês acompanham contratos, cachês e despesas por evento. Posso te enviar o link?" + _FECHO,
        "{saudacao} Sou {assinatura}, da BRdata (Rio Verde-GO). Ao final de um evento, vocês conseguem saber com clareza quanto sobrou? "
        "Como acompanham hoje cachês e despesas? Temos um diagnóstico rápido e gratuito sobre isso, se quiser conhecer." + _FECHO,
    ],
    "marmoraria": [
        "{saudacao} Aqui é {assinatura}, da BRdata, software house de Rio Verde-GO que atende marmorarias. "
        "Temos um diagnóstico gratuito de 2 minutos sobre orçamentos, controle de chapas e margem por projeto. Posso te enviar o link?" + _FECHO,
        "{saudacao} Sou {assinatura}, da BRdata (Rio Verde-GO). Como vocês calculam hoje o orçamento e acompanham as sobras de chapa de cada projeto? "
        "Temos um diagnóstico rápido e gratuito sobre isso, se quiser conhecer." + _FECHO,
    ],
    "varejo": [
        "{saudacao} Aqui é {assinatura}, da BRdata, software house de Rio Verde-GO. "
        "Temos um diagnóstico gratuito de 2 minutos sobre como vocês controlam estoque, compras, vendas e margens. Posso te enviar o link?" + _FECHO,
        "{saudacao} Sou {assinatura}, da BRdata (Rio Verde-GO). Como vocês controlam hoje estoque e compras: sistema, planilhas ou um misto? "
        "Temos um diagnóstico rápido e gratuito que aponta prioridades, se quiser conhecer." + _FECHO,
    ],
    "servicos": [
        "{saudacao} Aqui é {assinatura}, da BRdata, software house de Rio Verde-GO. "
        "Temos um diagnóstico gratuito de 2 minutos sobre como vocês acompanham contratos, ordens de serviço e equipe. Posso te enviar o link?" + _FECHO,
        "{saudacao} Sou {assinatura}, da BRdata (Rio Verde-GO). Como vocês acompanham hoje as ordens de serviço e a rentabilidade de cada contrato? "
        "Temos um diagnóstico rápido e gratuito sobre isso, se quiser conhecer." + _FECHO,
    ],
}

MENSAGEM_LINK = (
    "Perfeito! Segue o diagnóstico: {link}\n\n"
    "São 6 perguntas, cerca de 2 minutos, e no final você vê as prioridades que apareceram. "
    "As respostas só chegam até nós se você escolher enviar pelo WhatsApp. Qualquer dúvida, me chama por aqui."
)

MENSAGEM_FOLLOWUP = (
    "{saudacao} Só retomando minha mensagem anterior, sem pressa. Se fizer sentido, o diagnóstico leva 2 minutos: {link}\n\n"
    "Se preferir não receber mais contato, é só me avisar."
)