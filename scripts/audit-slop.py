#!/usr/bin/env python3
import sys

sys.dont_write_bytecode = True
from garden_audit.cli import main

if __name__ == "__main__":
    sys.exit(main())
