import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from ui.app import VRPApp
from utils.logger import setup_logger

if __name__ == "__main__":
    logger = setup_logger()
    logger.info("Starting VRP Application...")
    app = VRPApp()
    app.mainloop()
