from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Registra fonte com acento - FUNCIONA PARA TODAS AS MATÉRIAS
try:
    pdfmetrics.registerFont(TTFont('DejaVu', 'DejaVuSans.ttf'))
    pdfmetrics.registerFont(TTFont('DejaVu-Bold', 'DejaVuSans-Bold.ttf'))
    FONTE_NORMAL = 'DejaVu'
    FONTE_NEGRITO = 'DejaVu-Bold'
except:
    FONTE_NORMAL = 'Helvetica'
    FONTE_NEGRITO = 'Helvetica-Bold'

def gerar_pdf(texto, gabarito, nome_arquivo):
    pdf = canvas.Canvas(nome_arquivo, pagesize=letter)
    largura, altura = letter

    pdf.setFont(FONTE_NEGRITO, 16)
    pdf.drawString(220, altura - 50, "PROVA")

    pdf.setFont(FONTE_NORMAL, 12)
    pdf.drawString(50, altura - 80, "Nome: ____________________________")
    pdf.drawString(350, altura - 80, "Data: ____/____/______")

    y = altura - 120
    pdf.setFont(FONTE_NORMAL, 11)

    for linha_original in texto.split("\n"):
        linhas_quebradas = simpleSplit(linha_original, FONTE_NORMAL, 11, largura - 100)
        for linha in linhas_quebradas:
            pdf.drawString(50, y, linha)
            y -= 15
            if y < 50:
                pdf.showPage()
                pdf.setFont(FONTE_NORMAL, 11)
                y = altura - 50

    pdf.showPage()
    pdf.setFont(FONTE_NEGRITO, 14)
    pdf.drawString(200, altura - 50, "GABARITO")
    pdf.setFont(FONTE_NORMAL, 12)
    y = altura - 100

    if isinstance(gabarito, str):
        for linha in gabarito.split("\n"):
            linhas_gab = simpleSplit(linha, FONTE_NORMAL, 12, largura - 100)
            for linha_gab in linhas_gab:
                pdf.drawString(50, y, linha_gab)
                y -= 20
                if y < 50:
                    pdf.showPage()
                    y = altura - 50
    else:
        for i, resposta in enumerate(gabarito, start=1):
            pdf.drawString(50, y, f"{i} - {resposta}")
            y -= 20

    pdf.save()
    print(f"PDF gerado com acentuação: {nome_arquivo}")