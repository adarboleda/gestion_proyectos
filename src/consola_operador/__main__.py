"""Permite ejecutar la generación de la consola con `python -m consola_operador`."""
import sys

from consola_operador.cli import main

if __name__ == "__main__":
    sys.exit(main())
