# pages/command_center.py
import sqlite3
import pandas as pd
import json
import os
from datetime import datetime
import plotly.graph_objects as go
from dash import dcc, html
import dash_mantine_components as dmc
from dash_iconify import DashIconify

# Import your reusable UI blocks
from components.ui_builders import create_kpi_card, create_slim_trade_card

# ---> PASTE your entire layout_command_center() function here <---
# Note: You can remove the inline imports (like `import sqlite3`) inside the function 
# since we've moved them to the top of this file.