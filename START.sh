#!/usr/bin/env bash
cd "$(dirname "$0")"
echo "============================================"
echo " Attendance Management System"
echo "============================================"
echo " [1] Desktop application"
echo " [2] Open Web version"
echo " [3] Install / Update dependencies"
echo " [0] Exit"
read -r -p "Select option: " choice
case "$choice" in
  1) cd desktop && python3 main.py ;;
  2) xdg-open web/index.html 2>/dev/null || open web/index.html 2>/dev/null ;;
  3) python3 -m pip install -r requirements.txt ;;
  0) exit 0 ;;
  *) echo "Invalid"; exit 1 ;;
esac
