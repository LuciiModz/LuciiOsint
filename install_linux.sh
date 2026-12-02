#!/usr/bin/env bash
# LuciiOSINT — Linux Installer
# chmod +x install_linux.sh && ./install_linux.sh

set -e

RED='\033[0;31m'
CYAN='\033[0;36m'
GREEN='\033[0;32m'
DIM='\033[2m'
NC='\033[0m'

echo -e "${RED}"
echo "  ██╗     ██╗   ██╗ ██████╗██╗██╗ ██████╗ ███████╗██╗███╗   ██╗████████╗"
echo "  ██║     ██║   ██║██╔════╝██║██║██╔═══██╗██╔════╝██║████╗  ██║╚══██╔══╝"
echo "  ██║     ██║   ██║██║     ██║██║██║   ██║███████╗██║██╔██╗ ██║   ██║   "
echo "  ██║     ██║   ██║██║     ██║██║██║   ██║╚════██║██║██║╚██╗██║   ██║   "
echo "  ███████╗╚██████╔╝╚██████╗██║██║╚██████╔╝███████║██║██║ ╚████║   ██║   "
echo "  ╚══════╝ ╚═════╝  ╚═════╝╚═╝╚═╝ ╚═════╝ ╚══════╝╚═╝╚═╝  ╚═══╝   ╚═╝ "
echo -e "${NC}"
echo -e "${DIM}  local osint framework — no servers, no logs${NC}"
echo ""

INSTALL_DIR="$HOME/.luciiosint"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_LINK="/usr/local/bin/luciiosint"

echo -e "${CYAN}[*] checking Python...${NC}"

if ! command -v python3 &>/dev/null; then
    echo -e "${RED}[!] python3 not found. installing...${NC}"
    if command -v apt &>/dev/null; then
        sudo apt update -qq && sudo apt install -y python3 python3-pip python3-venv
    elif command -v pacman &>/dev/null; then
        sudo pacman -Sy --noconfirm python python-pip
    elif command -v dnf &>/dev/null; then
        sudo dnf install -y python3 python3-pip
    else
        echo -e "${RED}[!] unsupported distro. install python3 manually.${NC}"
        exit 1
    fi
fi

PYTHON=$(command -v python3)
echo -e "${GREEN}[+] $($PYTHON --version)${NC}"

echo -e "${CYAN}[*] setting up install directory: $INSTALL_DIR${NC}"
mkdir -p "$INSTALL_DIR"/{modules,data}

echo -e "${CYAN}[*] copying files...${NC}"
cp "$SCRIPT_DIR/LuciiOSINT/main.py"            "$INSTALL_DIR/main.py"
cp "$SCRIPT_DIR/LuciiOSINT/config.json"         "$INSTALL_DIR/config.json"
cp "$SCRIPT_DIR/LuciiOSINT/requirements.txt"    "$INSTALL_DIR/requirements.txt"
cp "$SCRIPT_DIR/LuciiOSINT/modules/"*.py        "$INSTALL_DIR/modules/"

echo -e "${CYAN}[*] installing dependencies...${NC}"
if ! command -v pip3 &>/dev/null; then
    if command -v apt &>/dev/null; then
        sudo apt install -y python3-pip
    elif command -v pacman &>/dev/null; then
        sudo pacman -Sy --noconfirm python-pip
    elif command -v dnf &>/dev/null; then
        sudo dnf install -y python3-pip
    fi
fi
pip3 install --quiet --break-system-packages ddgs -r "$INSTALL_DIR/requirements.txt" 2>/dev/null \
    || pip3 install --quiet ddgs -r "$INSTALL_DIR/requirements.txt"

cat > "$INSTALL_DIR/run.sh" << RUNEOF
#!/usr/bin/env bash
python3 "$INSTALL_DIR/main.py" "\$@"
RUNEOF
chmod +x "$INSTALL_DIR/run.sh"

if [ -w /usr/local/bin ]; then
    ln -sf "$INSTALL_DIR/run.sh" "$BIN_LINK"
else
    sudo ln -sf "$INSTALL_DIR/run.sh" "$BIN_LINK"
fi

echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}  LuciiOSINT installed.${NC}"
echo -e "${GREEN}  run:  luciiosint${NC}"
echo -e "${GREEN}  or:   $INSTALL_DIR/run.sh${NC}"
echo -e "${GREEN}  data: $INSTALL_DIR/data/profiles.db${NC}"
echo -e "${GREEN}  keys: $INSTALL_DIR/config.json${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
