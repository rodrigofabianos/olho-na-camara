#!/usr/bin/env bash
# Instalador do Olho na Câmara (Linux/macOS). Só biblioteca padrão do Python.
# Uso: ./install.sh [--completo] [--cidade para-de-minas]
set -euo pipefail
cd "$(dirname "$0")"

CIDADE="para-de-minas"
COMPLETO=0
while [ $# -gt 0 ]; do
  case "$1" in
    --completo) COMPLETO=1 ;;
    --cidade) CIDADE="$2"; shift ;;
    *) echo "Opção desconhecida: $1" >&2; exit 1 ;;
  esac
  shift
done

PYTHON=""
for candidato in python3 python; do
  if command -v "$candidato" >/dev/null 2>&1; then PYTHON="$candidato"; break; fi
done
if [ -z "$PYTHON" ]; then
  echo "Python não encontrado. Instale o Python 3.11 ou mais novo e rode de novo." >&2
  exit 1
fi
"$PYTHON" - <<'PY'
import sys
if sys.version_info < (3, 11):
    raise SystemExit(f"Python 3.11+ é necessário; encontrado {sys.version.split()[0]}.")
print(f"Python {sys.version.split()[0]} OK.")
PY

mkdir -p dados site cache

if [ "$COMPLETO" = "1" ]; then
  echo "Coleta completa da cidade '$CIDADE' (pode levar alguns minutos)…"
  "$PYTHON" -m olho_na_camara atualizar --cidade "$CIDADE"
elif [ -f dados/olho-na-camara.sqlite3 ] || [ -f dados/olho-na-camara.sqlite3.b64 ]; then
  echo "Banco de demonstração encontrado: gerando o site sem coletar de novo."
  "$PYTHON" -m olho_na_camara gerar --cidade "$CIDADE"
else
  echo "Coleta de teste limitada (2 páginas por endpoint)…"
  "$PYTHON" -m olho_na_camara atualizar --cidade "$CIDADE" --limite-paginas 2
fi

echo
echo "Pronto. Abra o site em: site/$CIDADE/index.html"
echo "Para pré-visualizar no navegador: $PYTHON -m olho_na_camara servir --cidade $CIDADE"
echo "Para atualizar os dados e republicar: $PYTHON -m olho_na_camara atualizar --cidade $CIDADE"
