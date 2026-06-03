"""
Substitui/Remove Logo de PDF de Nota Fiscal
=============================================
Uso — arquivo único:
  python remove_logo.py --inspect nota.pdf
  python remove_logo.py --substituir nota.pdf --nova-imagem novo_logo.png --x 35 --y 100 --w 300 --h 115

Uso — em lote (pasta inteira):
  python remove_logo.py --lote ./notas --nova-imagem novo_logo.png --x 35 --y 100 --w 300 --h 115
  python remove_logo.py --lote ./notas --nova-imagem novo_logo.png --x 35 --y 100 --w 300 --h 115 --saida ./notas_modificadas

Instalar dependência:
  pip install pymupdf
"""

import argparse
import sys
from pathlib import Path
import fitz  # PyMuPDF


def inspecionar_pdf(caminho_pdf: str):
    doc = fitz.open(caminho_pdf)
    for num_pagina, pagina in enumerate(doc):
        imagens = pagina.get_images(full=True)
        print(f"\n=== Página {num_pagina + 1} — {len(imagens)} imagem(ns) ===")
        for i, img in enumerate(imagens):
            xref = img[0]
            rects = pagina.get_image_rects(xref)
            info = doc.extract_image(xref)
            for rect in rects:
                print(
                    f"  Imagem {i+1}: x={rect.x0:.1f}, y={rect.y0:.1f}, "
                    f"largura={rect.width:.1f}, altura={rect.height:.1f} "
                    f"| {info['width']}x{info['height']}px | {info['ext']}"
                )
    doc.close()
    print("\nUse esses valores com --x, --y, --w, --h para posicionar a substituição.")


def _pegar_rect_primeiro_logo(doc: fitz.Document) -> fitz.Rect | None:
    pagina = doc[0]
    imagens = pagina.get_images(full=True)
    if not imagens:
        return None
    xref = imagens[0][0]
    rects = pagina.get_image_rects(xref)
    return rects[0] if rects else None


def _processar_paginas(
    pagina: fitz.Page,
    area: fitz.Rect,
    caminho_nova_imagem: str | None,
):
    pagina.draw_rect(area, color=(1, 1, 1), fill=(1, 1, 1))
    if caminho_nova_imagem:
        pagina.insert_image(area, filename=caminho_nova_imagem)


def substituir_logo(
    caminho_entrada: str,
    caminho_saida: str,
    caminho_nova_imagem: str,
    x: float | None,
    y: float | None,
    largura: float | None,
    altura: float | None,
    paginas: list[int] | None = None,
):
    doc = fitz.open(caminho_entrada)
    paginas_alvo = paginas if paginas else list(range(len(doc)))

    if x is None or y is None or largura is None or altura is None:
        area = _pegar_rect_primeiro_logo(doc)
        if area is None:
            print(f"  Aviso: nenhuma imagem encontrada em {caminho_entrada}, pulando.")
            doc.close()
            return
        print(f"  Logo detectado: x={area.x0:.1f}, y={area.y0:.1f}, w={area.width:.1f}, h={area.height:.1f}")
    else:
        area = fitz.Rect(x, y, x + largura, y + altura)

    for num_pagina in paginas_alvo:
        if num_pagina >= len(doc):
            continue
        _processar_paginas(doc[num_pagina], area, caminho_nova_imagem)

    doc.save(caminho_saida)
    doc.close()


def processar_lote(
    pasta_entrada: str,
    pasta_saida: str,
    caminho_nova_imagem: str,
    x: float | None,
    y: float | None,
    largura: float | None,
    altura: float | None,
    paginas: list[int] | None = None,
):
    pasta = Path(pasta_entrada)
    pdfs = sorted(pasta.glob("*.pdf"))

    if not pdfs:
        print(f"Nenhum PDF encontrado em: {pasta_entrada}")
        sys.exit(1)

    saida = Path(pasta_saida)
    saida.mkdir(parents=True, exist_ok=True)

    total = len(pdfs)
    erros = []

    print(f"\n{total} PDF(s) encontrado(s) em '{pasta_entrada}'")
    print(f"Salvando em '{pasta_saida}'\n")

    for i, pdf in enumerate(pdfs, 1):
        destino = saida / pdf.name
        print(f"[{i}/{total}] {pdf.name}", end=" ... ")
        try:
            substituir_logo(str(pdf), str(destino), caminho_nova_imagem, x, y, largura, altura, paginas)
            print("OK")
        except Exception as e:
            print(f"ERRO: {e}")
            erros.append(pdf.name)

    print(f"\nConcluído: {total - len(erros)}/{total} processados com sucesso.")
    if erros:
        print(f"Erros em: {', '.join(erros)}")


def _parse_paginas(valor: str) -> list[int]:
    paginas = []
    for parte in valor.split(","):
        if "-" in parte:
            inicio, fim = parte.split("-")
            paginas.extend(range(int(inicio) - 1, int(fim)))
        else:
            paginas.append(int(parte) - 1)
    return paginas


def main():
    parser = argparse.ArgumentParser(
        description="Substitui ou remove logo de PDF de nota fiscal — único ou em lote."
    )

    alvo = parser.add_mutually_exclusive_group(required=True)
    alvo.add_argument("--pdf", type=str, help="Caminho de um PDF único")
    alvo.add_argument("--lote", type=str, metavar="PASTA", help="Pasta com vários PDFs para processar em lote")

    modos = parser.add_mutually_exclusive_group()
    modos.add_argument("--inspect", action="store_true", help="Lista imagens e posições (só para --pdf)")
    modos.add_argument("--substituir", action="store_true", help="Substitui o logo por outra imagem")
    modos.add_argument("--remover", action="store_true", help="Remove o logo (cobre com branco)")

    parser.add_argument("--nova-imagem", type=str, help="Caminho da imagem de substituição (PNG, JPG)")
    parser.add_argument("--x", type=float, help="Posição X do logo")
    parser.add_argument("--y", type=float, help="Posição Y do logo")
    parser.add_argument("--w", type=float, help="Largura da área do logo")
    parser.add_argument("--h", type=float, help="Altura da área do logo")
    parser.add_argument("--output", "-o", type=str, help="Arquivo de saída (modo --pdf)")
    parser.add_argument("--saida", type=str, default="./saida", help="Pasta de saída (modo --lote, padrão: ./saida)")
    parser.add_argument("--paginas", type=str, help="Ex: '1,2' ou '1-3' (padrão: todas)")

    args = parser.parse_args()
    paginas = _parse_paginas(args.paginas) if args.paginas else None

    # Modo lote
    if args.lote:
        if not args.nova_imagem and not args.remover:
            print("Erro: use --nova-imagem com --lote para substituir, ou --remover para apagar.")
            sys.exit(1)
        if args.remover and (args.w is None or args.h is None):
            print("Erro: --w e --h são obrigatórios no modo --remover.")
            sys.exit(1)
        processar_lote(args.lote, args.saida, args.nova_imagem or "", args.x, args.y, args.w, args.h, paginas)
        return

    # Modo arquivo único
    if args.inspect:
        inspecionar_pdf(args.pdf)
        return

    if not args.substituir and not args.remover:
        print("Erro: informe --substituir ou --remover.")
        sys.exit(1)

    saida = args.output or args.pdf.replace(".pdf", "_modificado.pdf")

    if args.substituir:
        if not args.nova_imagem:
            print("Erro: --nova-imagem é obrigatório no modo --substituir.")
            sys.exit(1)
        substituir_logo(args.pdf, saida, args.nova_imagem, args.x, args.y, args.w, args.h, paginas)
        print(f"Salvo em: {saida}")

    elif args.remover:
        if args.w is None or args.h is None:
            print("Erro: --w e --h são obrigatórios no modo --remover.")
            sys.exit(1)
        substituir_logo(args.pdf, saida, "", args.x, args.y, args.w, args.h, paginas)
        print(f"Salvo em: {saida}")


if __name__ == "__main__":
    main()
