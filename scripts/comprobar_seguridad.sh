#!/bin/sh
# =============================================================================
#  Comprobación de seguridad antes de publicar
#
#  Uso:
#    sh scripts/comprobar_seguridad.sh --staged   # ficheros preparados para el commit
#    sh scripts/comprobar_seguridad.sh --todo     # todos los ficheros versionados
#
#  El hook .githooks/pre-commit la ejecuta antes de cada commit, y GitHub
#  Actions la repite en cada push y antes de guardar los resultados mensuales.
#
#  Bloquea:
#    - tipos de fichero que no deben publicarse (Excel, Word, PDF, .env, claves...)
#    - ficheros de más de 5 MB
#    - rutas personales del ordenador (C:\Users\..., /Users/..., /home/..., Google Drive)
#    - cadenas con forma de token o clave privada
#    - cualquier texto listado en .patrones_privados (fichero local, nunca se sube;
#      por ejemplo tu nombre de usuario de Windows o tu correo personal)
# =============================================================================
set -u
modo="${1:---staged}"
LIMITE_BYTES=5000000
informe=$(mktemp)
privados=$(mktemp)
trap 'rm -f "$informe" "$privados"' EXIT

if [ "$modo" = "--todo" ]; then
    lista() { git ls-files; }
    contenido() { cat -- "$1"; }
    tamano() { wc -c < "$1" | tr -d ' '; }
else
    lista() { git diff --cached --name-only --diff-filter=ACMR; }
    contenido() { git show ":$1"; }
    tamano() { git cat-file -s ":$1"; }
fi

PATRON_CLAVES='ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{22,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35}|xox[baprs]-[0-9A-Za-z-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----'
PATRON_RUTAS='[A-Za-z]:\\+(Users|Usuarios)\\+|/Users/[^/" ]+/|/home/[a-z0-9_.-]+/|/content/drive/'

if [ -f .patrones_privados ]; then
    # tr -d '\r' por si el fichero se creó en Windows (saltos de línea CRLF)
    tr -d '\r' < .patrones_privados | grep -v '^[[:space:]]*#' | grep -v '^[[:space:]]*$' > "$privados" || true
fi

# Solo se analizan líneas de menos de 4.000 caracteres: así se ignoran las
# imágenes en base64 de los cuadernos, que darían falsos positivos.
texto() { contenido "$1" 2>/dev/null | awk 'length($0) < 4000'; }

lista | while IFS= read -r f; do
    [ -n "$f" ] || continue
    nombre=$(printf '%s' "$f" | tr 'A-Z' 'a-z')
    case "$nombre" in
        *.xlsx|*.xls|*.xlsm|*.xlsb|*.ods|*.doc|*.docx|*.pdf|*.ppt|*.pptx|*.zip|*.7z|*.rar|*.sqlite|*.db)
            echo "  ✗ $f: tipo de fichero que no debe publicarse (puede llevar metadatos personales)" >> "$informe"; continue ;;
        .env|.env.*|*/.env|*/.env.*|*.pem|*.key|*.p12|*.pfx|*id_rsa*|*credentials*|*secret*|.patrones_privados)
            echo "  ✗ $f: fichero de credenciales o datos privados" >> "$informe"; continue ;;
    esac

    bytes=$(tamano "$f" 2>/dev/null || echo 0)
    if [ "$bytes" -gt "$LIMITE_BYTES" ]; then
        echo "  ✗ $f: pesa $((bytes / 1000000)) MB (límite: 5 MB)" >> "$informe"
    fi

    case "$f" in scripts/comprobar_seguridad.sh|.githooks/*) continue ;; esac

    if texto "$f" | grep -IqE "$PATRON_CLAVES"; then
        echo "  ✗ $f: contiene algo con forma de token o clave privada" >> "$informe"
    fi
    # Las rutas /home/runner/ son de los servidores de GitHub Actions, no personales
    if texto "$f" | grep -IoE "$PATRON_RUTAS" | grep -qv '^/home/runner/'; then
        echo "  ✗ $f: contiene una ruta de tu ordenador (p. ej. C:\\Users\\...)" >> "$informe"
    fi
    if [ -s "$privados" ] && texto "$f" | grep -IqiF -f "$privados"; then
        echo "  ✗ $f: contiene un texto de .patrones_privados" >> "$informe"
    fi
done

if [ -s "$informe" ]; then
    echo "Comprobación de seguridad: BLOQUEADO"
    cat "$informe"
    echo
    echo "Quita esos ficheros del commit (git restore --staged <fichero>) o corrige su contenido."
    exit 1
fi
echo "Comprobación de seguridad: OK"
