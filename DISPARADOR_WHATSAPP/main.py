"""
Motor Único de Prospecção via WhatsApp Web — BRdata.

O envio é SEMPRE manual: o script prepara a mensagem (e o anexo, se houver)
e você confere e clica em ENVIAR.

Uso:
  py main.py --campanha ponto_eletronico
  py main.py --campanha segmentos_diversos
  py main.py --campanha segmentos_diversos --etapa respostas
  py main.py --campanha segmentos_diversos --etapa link
  py main.py --campanha segmentos_diversos --etapa followup
"""
import argparse
import hashlib
import importlib
import os
import random
import re
import struct
import time
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
from selenium import webdriver
from selenium.common.exceptions import TimeoutException, UnexpectedAlertPresentException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

try:
    import win32clipboard
    import win32con
    HAS_WIN32 = True
except ImportError:
    HAS_WIN32 = False

BASE_DIR = Path(__file__).parent
COLUNAS_RELATORIO = [
    "chave", "cnpj", "empresa", "telefone", "segmento",
    "variante", "ref", "status", "data_status", "observacao"
]
FMT_DATA = "%Y-%m-%d %H:%M"
STATUS_POR_ETAPA = {
    "abertura": "abertura_enviada",
    "link": "link_enviado",
    "followup": "followup_enviado",
}

# ==========================================================
# CARREGAMENTO DE CAMPANHA E DEFAULTS
# ==========================================================
def carregar_campanha(nome_campanha: str):
    modulo = importlib.import_module(f"campanhas.{nome_campanha}")

    defaults = {
        "NOME_CAMPANHA": nome_campanha.upper(),
        "PLANILHA": BASE_DIR / "dados" / "lista_exportada.csv",
        "RELATORIO": BASE_DIR / "relatorios" / f"envios_{nome_campanha}.csv",
        "RELATORIO_LIGACAO": BASE_DIR / "relatorios" / f"para_ligar_{nome_campanha}.csv",
        "PLANILHA_EXCLUSAO": BASE_DIR / "dados" / "clientes_ativos.csv",
        "COL_CNPJ_EXCLUSAO": "cnpj",
        "COL_CNPJ": "cnpj",
        "COL_RAZAO": "razão social",
        "COL_FANTASIA": "nome fantasia",
        "COL_CNAE": "cnae",
        "COL_SOCIO": "sócio",
        "TELEFONES": [(None, "telefone")],
        "DDI_PADRAO": "55",
        "USAR_NOME_FANTASIA": True,
        "SEGMENTAR_POR_CNAE": False,
        "CNAE_SEGMENTOS": {},
        "SEGMENTO_PADRAO": "geral",
        "MENSAGENS_ABERTURA": {},
        "MENSAGEM_LINK": "",
        "MENSAGEM_FOLLOWUP": "",
        "DIAGNOSTICO_URL": "",
        "ENVIAR_LINK_NA_ABERTURA": False,
        "ANEXO_MIDIA": None,
        "ASSINATURA": "Gabriel",
        "LIMITE_DIARIO": 25,
        "PAUSA_MIN_S": 1,
        "PAUSA_MAX_S": 3,
        "DIAS_PARA_FOLLOWUP": 3,
        "HORARIO_INICIO": 8,
        "HORARIO_FIM": 18,
        "PERFIL_CHROME": "C:/whatsapp_python",
    }

    for chave, valor_padrao in defaults.items():
        if not hasattr(modulo, chave):
            setattr(modulo, chave, valor_padrao)

    for attr in ("PLANILHA", "RELATORIO", "RELATORIO_LIGACAO", "PLANILHA_EXCLUSAO", "ANEXO_MIDIA"):
        val = getattr(modulo, attr, None)
        setattr(modulo, attr, Path(val) if val else None)

    return modulo

# ==========================================================
# UTILITÁRIOS DE TEXTO, TELEFONE E CLIPBOARD
# ==========================================================
def digitos(valor) -> str:
    return re.sub(r"\D", "", str(valor or ""))

def capitalizar_empresa(texto: str) -> str:
    if not texto:
        return ""
    minusculas = {"de", "da", "do", "das", "dos", "e", "em", "na", "no", "para", "com"}
    siglas = {"ltda", "me", "epp", "s/a", "sa", "eireli", "cia", "mei", "ss"}
    palavras = texto.strip().lower().split()
    resultado = []
    for i, p in enumerate(palavras):
        limpa = p.strip(".,-")
        if limpa in siglas:
            resultado.append(p.upper())
        elif i > 0 and limpa in minusculas:
            resultado.append(p)
        else:
            resultado.append(p.capitalize())
    return " ".join(resultado)

def ler_tabela(caminho: Path) -> pd.DataFrame:
    if not caminho.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho}")
    if caminho.suffix.lower() in (".xlsx", ".xls"):
        df = pd.read_excel(caminho, dtype=str)
    else:
        try:
            df = pd.read_csv(caminho, dtype=str, sep=None, engine="python", encoding="utf-8-sig")
        except UnicodeDecodeError:
            df = pd.read_csv(caminho, dtype=str, sep=None, engine="python", encoding="latin-1")
    df.columns = df.columns.str.strip().str.lower()
    return df.fillna("")

def normalizar_celular(texto, ddd="", ddi="55"):
    """Retorna 55 + DDD + 9XXXXXXXX, ou None se for fixo/inválido."""
    s = str(texto or "").strip()
    if s.endswith(".0"):
        s = s[:-2]

    n = digitos(ddd) + digitos(s)
    if len(n) in (12, 13) and n.startswith(ddi):
        n = n[len(ddi):]
    if len(n) in (11, 12) and n.startswith("0"):
        n = n[1:]
    if len(n) == 10 and n[2] in "6789":
        n = n[:2] + "9" + n[2:]
    if len(n) == 11 and n[2] == "9":
        return ddi + n
    return None

def copiar_arquivo_para_clipboard(caminho_arquivo: Path):
    if not HAS_WIN32:
        raise RuntimeError("Biblioteca pywin32 não instalada. Instale com: pip install pywin32")
    arquivo = os.path.abspath(str(caminho_arquivo))
    if not os.path.isfile(arquivo):
        raise FileNotFoundError(f"Arquivo de mídia não encontrado: {arquivo}")

    dados = (
        struct.pack("IiiII", 20, 0, 0, 0, 1)
        + arquivo.encode("utf-16le")
        + b"\x00\x00\x00\x00"
    )
    for _ in range(5):
        try:
            win32clipboard.OpenClipboard()
            break
        except Exception:
            time.sleep(0.05)
    else:
        win32clipboard.OpenClipboard()

    try:
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32con.CF_HDROP, dados)
    finally:
        win32clipboard.CloseClipboard()

# ==========================================================
# REGRAS DE NEGÓCIO (SEGMENTO, SAUDAÇÃO, MENSAGEM)
# ==========================================================
def segmento_por_cnae(cnae, cfg) -> str:
    if not cfg.SEGMENTAR_POR_CNAE:
        return cfg.SEGMENTO_PADRAO
    c = digitos(cnae)
    for segmento, prefixos in cfg.CNAE_SEGMENTOS.items():
        if any(c.startswith(p) for p in prefixos):
            return segmento
    return cfg.SEGMENTO_PADRAO

def atribuir(chave: str):
    h = hashlib.sha1(chave.encode()).hexdigest()
    return h[:6].upper(), "AB"[int(h, 16) % 2]

def periodo_do_dia() -> str:
    h = datetime.now().hour
    return "Bom dia" if h < 12 else "Boa tarde" if h < 18 else "Boa noite"

def saudacao(lead) -> str:
    primeiro = lead["socio"].split()[0].title() if lead["socio"].strip() else ""
    return f"{periodo_do_dia()}, {primeiro}!" if primeiro else f"{periodo_do_dia()}!"

def montar_mensagem(etapa, lead, ref, variante, cfg) -> str:
    link = f"{cfg.DIAGNOSTICO_URL}?ref={ref}" if cfg.DIAGNOSTICO_URL else ""
    dados = {
        "saudacao": saudacao(lead),
        "assinatura": cfg.ASSINATURA,
        "empresa": lead["empresa"],
        "Razão_Social": lead["empresa"],  # compatibilidade com templates antigos
        "link": link,
    }

    if etapa == "abertura":
        modelos = cfg.MENSAGENS_ABERTURA[lead["segmento"]]
        if isinstance(modelos, str):
            texto = modelos.format(**dados)
        else:
            idx = 0 if (variante == "A" or len(modelos) == 1) else 1
            texto = modelos[idx].format(**dados)

        if cfg.ENVIAR_LINK_NA_ABERTURA and link:
            texto += f"\n\nLink do diagnóstico: {link}"
        return texto

    if etapa == "link":
        return cfg.MENSAGEM_LINK.format(**dados)

    return cfg.MENSAGEM_FOLLOWUP.format(**dados)

# ==========================================================
# LEADS E RELATÓRIO
# ==========================================================
def carregar_leads(cfg):
    df = ler_tabela(cfg.PLANILHA)

    pares_tel = [(d, t) for d, t in cfg.TELEFONES if t in df.columns]
    if not pares_tel:
        raise ValueError(f"Nenhuma coluna de telefone encontrada. Colunas: {df.columns.tolist()}")
    if cfg.COL_RAZAO not in df.columns and cfg.COL_FANTASIA not in df.columns:
        raise ValueError(f"Falta coluna de nome. Colunas: {df.columns.tolist()}")

    def col(linha, nome):
        return str(linha.get(nome, "")).strip() if nome in df.columns else ""

    leads, sem_celular = [], []
    vistos_chave, vistos_tel = set(), set()

    for _, l in df.iterrows():
        cnpj = digitos(col(l, cfg.COL_CNPJ))
        base = cnpj[:8] if len(cnpj) >= 8 else ""
        razao = col(l, cfg.COL_RAZAO)
        fantasia = col(l, cfg.COL_FANTASIA)
        bruto_nome = (fantasia or razao) if cfg.USAR_NOME_FANTASIA else (razao or fantasia)
        empresa = capitalizar_empresa(bruto_nome)

        celular = None
        for c_ddd, c_tel in pares_tel:
            celular = normalizar_celular(
                col(l, c_tel),
                col(l, c_ddd) if c_ddd else "",
                cfg.DDI_PADRAO,
            )
            if celular:
                break

        lead = {
            "chave": base or celular or empresa,
            "cnpj": cnpj,
            "base": base,
            "empresa": empresa,
            "socio": col(l, cfg.COL_SOCIO),
            "segmento": segmento_por_cnae(col(l, cfg.COL_CNAE), cfg),
            "celular": celular,
        }

        if not celular:
            sem_celular.append({
                "cnpj": cnpj,
                "empresa": empresa,
                "telefones": " | ".join(col(l, t) for _, t in pares_tel),
            })
            continue

        if lead["chave"] in vistos_chave or celular in vistos_tel:
            continue
        vistos_chave.add(lead["chave"])
        vistos_tel.add(celular)
        leads.append(lead)

    if sem_celular and cfg.RELATORIO_LIGACAO:
        cfg.RELATORIO_LIGACAO.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(sem_celular).to_csv(cfg.RELATORIO_LIGACAO, sep=";", index=False, encoding="utf-8-sig")

    print(f"Leads com celular: {len(leads)} | sem celular (lista de ligação): {len(sem_celular)}")
    return leads

def carregar_exclusoes(cfg) -> set:
    if not cfg.PLANILHA_EXCLUSAO:
        return set()
    try:
        df = ler_tabela(cfg.PLANILHA_EXCLUSAO)
    except FileNotFoundError:
        print(f"AVISO: {cfg.PLANILHA_EXCLUSAO.name} não encontrado, clientes ativos NÃO serão excluídos.")
        return set()
    bases = {digitos(c)[:8] for c in df.get(cfg.COL_CNPJ_EXCLUSAO, []) if len(digitos(c)) >= 8}
    print(f"Clientes ativos excluídos da prospecção: {len(bases)}")
    return bases

def carregar_relatorio(cfg) -> pd.DataFrame:
    if cfg.RELATORIO.exists():
        df = pd.read_csv(cfg.RELATORIO, dtype=str, sep=";", encoding="utf-8-sig").fillna("")
        for c in COLUNAS_RELATORIO:
            if c not in df.columns:
                df[c] = ""
        return df[COLUNAS_RELATORIO]
    return pd.DataFrame(columns=COLUNAS_RELATORIO)

def registrar(rel, lead, status, ref, variante, cfg, obs=""):
    linha = {
        "chave": lead["chave"],
        "cnpj": lead["cnpj"],
        "empresa": lead["empresa"],
        "telefone": lead["celular"],
        "segmento": lead["segmento"],
        "variante": variante,
        "ref": ref,
        "status": status,
        "data_status": datetime.now().strftime(FMT_DATA),
        "observacao": obs,
    }
    mask = rel["chave"] == lead["chave"]
    if mask.any():
        for k, v in linha.items():
            rel.loc[mask, k] = v
    else:
        rel.loc[len(rel)] = [linha[c] for c in COLUNAS_RELATORIO]
    cfg.RELATORIO.parent.mkdir(parents=True, exist_ok=True)
    rel.to_csv(cfg.RELATORIO, sep=";", index=False, encoding="utf-8-sig")

def enviados_hoje(rel) -> int:
    hoje = datetime.now().strftime("%Y-%m-%d")
    return int(((rel["data_status"].str.startswith(hoje)) & (rel["status"] == "abertura_enviada")).sum())

def montar_fila(etapa, leads, rel, exclusoes, cfg):
    por_chave = {l["chave"]: l for l in leads}
    status = dict(zip(rel["chave"], rel["status"]))
    fila = []

    if etapa == "abertura":
        for l in leads:
            if l["chave"] in status or l["base"] in exclusoes:
                continue
            ref, var = atribuir(l["chave"])
            fila.append((l, ref, var))
    else:
        limite = datetime.now() - timedelta(days=cfg.DIAS_PARA_FOLLOWUP)
        for _, r in rel.iterrows():
            l = por_chave.get(r["chave"])
            if not l:
                continue
            if etapa == "link" and r["status"] == "respondeu":
                fila.append((l, r["ref"], r["variante"]))
            elif etapa == "followup" and r["status"] == "abertura_enviada":
                try:
                    if datetime.strptime(r["data_status"], FMT_DATA) <= limite:
                        fila.append((l, r["ref"], r["variante"]))
                except ValueError:
                    pass
    return fila

# ==========================================================
# NAVEGADOR (SELENIUM)
# ==========================================================
def iniciar_navegador(cfg):
    opcoes = Options()
    opcoes.add_argument(f"--user-data-dir={cfg.PERFIL_CHROME}")
    opcoes.set_capability("unhandledPromptBehavior", "accept")
    driver = webdriver.Chrome(options=opcoes)
    driver.get("https://web.whatsapp.com")
    input("\nFaça login no WhatsApp Web (se precisar) e pressione ENTER...")
    return driver

def _caixa(d):
    return [
        el for el in d.find_elements(By.XPATH, "//footer//div[@contenteditable='true']")
        if el.is_displayed()
    ]

def _invalido(d):
    return [
        el for el in d.find_elements(
            By.XPATH,
            "//div[@role='dialog']//*[contains(translate(text(), 'ÁÀÂÃÉÊÍÓÔÕÚÇ', 'AAAAEEIOOOUC'), 'INVALIDO') "
            "or contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'invalid') "
            "or contains(text(), 'não está no WhatsApp')]"
        )
        if el.is_displayed()
    ]

def abrir_conversa(driver, telefone, texto, anexo_midia: Path = None) -> str:
    """Retorna 'ok', 'sem_whatsapp' ou 'erro'."""
    url = f"https://web.whatsapp.com/send?phone={telefone}&text={urllib.parse.quote(texto)}"
    try:
        driver.get(url)
    except UnexpectedAlertPresentException:
        try:
            driver.switch_to.alert.accept()
        except Exception:
            pass
        driver.get(url)

    try:
        WebDriverWait(driver, 40).until(lambda d: _caixa(d) or _invalido(d))
    except TimeoutException:
        return "erro"

    if _invalido(driver) and not _caixa(driver):
        return "sem_whatsapp"

    if anexo_midia:
        copiar_arquivo_para_clipboard(anexo_midia)
        caixas = _caixa(driver)
        if caixas:
            caixas[0].click()
            time.sleep(0.4)
            caixas[0].send_keys(Keys.CONTROL, "v")
            time.sleep(1.5)  # aguarda o preview de mídia carregar no WhatsApp Web

    return "ok"

# ==========================================================
# EXECUÇÃO
# ==========================================================
def escolher_opcao(titulo: str, opcoes: list[tuple[str, str]]) -> str:
    """
    Exibe um menu em lista vertical e aguarda uma tecla válida.
    Ex: opcoes = [("", "Abrir WhatsApp"), ("p", "Pular"), ("s", "Sair")]
    """
    validas = {tecla.lower() for tecla, _ in opcoes}
    print(f"\n{titulo}")
    for tecla, descricao in opcoes:
        rotulo = "Enter" if tecla == "" else tecla
        print(f"  [{rotulo:<5}] {descricao}")

    while True:
        escolha = input("Escolha: ").strip().lower()
        if escolha in validas:
            return escolha
        print("  ⚠ Opção inválida. Digite uma das teclas listadas acima.")

def _fmt_tel(tel: str) -> str:
    """Formata 5564999998888 para +55 (64) 99999-8888 apenas para exibição."""
    if len(tel) == 13:
        return f"+{tel[:2]} ({tel[2:4]}) {tel[4:9]}-{tel[9:]}"
    return tel

def etapa_respostas(rel, leads, cfg):
    por_chave = {l["chave"]: l for l in leads}
    pendentes = rel[rel["status"].isin(["abertura_enviada", "followup_enviado"])]
    total = len(pendentes)

    print(f"\n📋 {total} conversa(s) aguardando atualização de resposta.")
    if total == 0:
        return

    for idx, (_, r) in enumerate(pendentes.iterrows(), start=1):
        l = por_chave.get(r["chave"])
        if not l:
            continue
        print("\n" + "─" * 60)
        print(f"CONTATO [ {idx} / {total} ]")
        print(f"  Empresa  : {r['empresa']}")
        print(f"  Telefone : {_fmt_tel(r['telefone'])}")
        print(f"  Status   : {r['status']} (em {r['data_status']})")

        op = escolher_opcao("O que aconteceu nesta conversa?", [
            ("r", "Respondeu"),
            ("o", "Opt-out (pediu para parar)"),
            ("", "Sem novidade (pular)"),
            ("s", "Sair"),
        ])

        if op == "s":
            break
        if op == "r":
            registrar(rel, l, "respondeu", r["ref"], r["variante"], cfg)
            print("  ✔ Marcado como RESPONDEU.")
        elif op == "o":
            registrar(rel, l, "opt_out", r["ref"], r["variante"], cfg)
            print("  ✔ Marcado como OPT-OUT (não receberá mais mensagens).")

def executar(nome_campanha: str, etapa: str):
    cfg = carregar_campanha(nome_campanha)

    print("\n" + "=" * 62)
    print(f"  CAMPANHA : {cfg.NOME_CAMPANHA}")
    print(f"  ETAPA    : {etapa.upper()}")
    if cfg.ANEXO_MIDIA and etapa == "abertura":
        if not cfg.ANEXO_MIDIA.is_file():
            raise FileNotFoundError(f"Mídia configurada não encontrada: {cfg.ANEXO_MIDIA}")
        print(f"  ANEXO    : {cfg.ANEXO_MIDIA.name}")
    print("=" * 62)

    leads = carregar_leads(cfg)
    rel = carregar_relatorio(cfg)

    if etapa == "respostas":
        etapa_respostas(rel, leads, cfg)
        return

    if not (cfg.HORARIO_INICIO <= datetime.now().hour < cfg.HORARIO_FIM):
        print(f"⚠ AVISO: Você está rodando fora do horário comercial ({cfg.HORARIO_INICIO}h às {cfg.HORARIO_FIM}h).")

    fila = montar_fila(etapa, leads, rel, carregar_exclusoes(cfg), cfg)
    total_fila = len(fila)
    enviados_dia = enviados_hoje(rel)

    print(f"\n📊 RESUMO DA FILA:")
    print(f"  • Prontos para contato agora : {total_fila} lead(s)")
    if etapa == "abertura":
        print(f"  • Meta diária (enviados hoje): {enviados_dia} / {cfg.LIMITE_DIARIO}")

    if not fila:
        print("\n✔ Nenhum lead pendente para esta etapa no momento.")
        return

    driver = iniciar_navegador(cfg)
    enviados_sessao = 0

    try:
        for idx, (lead, ref, var) in enumerate(fila, start=1):
            enviados_dia = enviados_hoje(rel)
            if etapa == "abertura" and enviados_dia >= cfg.LIMITE_DIARIO:
                print(f"\n🛑 Limite diário de {cfg.LIMITE_DIARIO} conversas novas atingido.")
                break

            print("\n" + "─" * 62)
            progresso_dia = f"  |  Hoje: {enviados_dia}/{cfg.LIMITE_DIARIO}" if etapa == "abertura" else ""
            print(f"LEAD [ {idx} / {total_fila} ]{progresso_dia}")
            print(f"  Empresa  : {lead['empresa']}")
            print(f"  Telefone : {_fmt_tel(lead['celular'])}")
            print(f"  Info     : Segmento '{lead['segmento']}' | Variante {var} | Ref: {ref}")
            print("─" * 62)

            op = escolher_opcao("Próxima ação:", [
                ("", "Abrir conversa no WhatsApp"),
                ("p", "Pular este lead"),
                ("s", "Sair do programa"),
            ])

            if op == "s":
                print("\nEncerrando sessão...")
                break
            if op == "p":
                print("  ⏭ Lead pulado.")
                continue

            print("\n  ⏳ Abrindo conversa no WhatsApp Web...")
            anexo = cfg.ANEXO_MIDIA if etapa == "abertura" else None
            msg = montar_mensagem(etapa, lead, ref, var, cfg)
            resultado = abrir_conversa(driver, lead["celular"], msg, anexo_midia=anexo)

            if resultado == "sem_whatsapp":
                print("  ✖ Número NÃO possui WhatsApp. Registrado e descartado da fila.")
                registrar(rel, lead, "sem_whatsapp", ref, var, cfg)
                continue
            if resultado == "erro":
                print("  ⚠ Tempo esgotado ao carregar a conversa. Lead mantido na fila para tentar depois.")
                continue

            print("  ✔ Mensagem pronta na tela! Confira o contato e clique em ENVIAR no WhatsApp.")
            r = escolher_opcao("Qual foi o resultado do envio?", [
                ("e", "Enviei"),
                ("n", "Não enviei"),
                ("o", "Pediu para parar (Opt-out)"),
            ])

            if r == "e":
                registrar(rel, lead, STATUS_POR_ETAPA[etapa], ref, var, cfg)
                enviados_sessao += 1
                pausa = random.uniform(cfg.PAUSA_MIN_S, cfg.PAUSA_MAX_S)
                print(f"\n  ✔ Envio registrado! Aguardando {pausa:.0f}s antes do próximo...")
                time.sleep(pausa)
            elif r == "o":
                registrar(rel, lead, "opt_out", ref, var, cfg)
                print("\n  🚫 Marcado como OPT-OUT (não será mais contatado).")
            else:
                print("\n  ⏸ Não registrado (continuará pendente na fila).")
    finally:
        driver.quit()
        rel_final = carregar_relatorio(cfg)
        print("\n" + "=" * 62)
        print(f"  SESSÃO FINALIZADA | Novos envios nesta sessão: {enviados_sessao}")
        if not rel_final.empty:
            print("  HISTÓRICO TOTAL DA CAMPANHA:")
            rotulos = {
                "abertura_enviada": "Abertura enviada",
                "respondeu": "Responderam",
                "link_enviado": "Link enviado",
                "followup_enviado": "Follow-up enviado",
                "sem_whatsapp": "Sem WhatsApp",
                "opt_out": "Opt-out (pediu p/ parar)",
            }
            contagem = rel_final["status"].value_counts()
            for status_key, qtd in contagem.items():
                nome_amigavel = rotulos.get(status_key, status_key)
                print(f"    • {nome_amigavel:<26}: {qtd}")
        print("=" * 62)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--campanha", required=True, help="Nome do arquivo em campanhas/ (ex: ponto_eletronico)")
    ap.add_argument("--etapa", choices=["abertura", "link", "followup", "respostas"], default="abertura")
    args = ap.parse_args()
    try:
        executar(args.campanha, args.etapa)
    except Exception as erro:
        print("\nERRO:", erro)
    input("\nPressione ENTER para fechar...")