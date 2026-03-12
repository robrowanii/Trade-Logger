# callbacks/routing_cb.py
from dash import Input, Output, State, dcc, html
import dash_mantine_components as dmc
from dash_iconify import DashIconify
import dash
from pages.command_center import layout_command_center
from pages.playbook import layout_playbook

def register_routing_callbacks(app):
    
    @app.callback(
        Output("nav-container", "children"),
        Output("view-cmd", "children"),
        Output("view-cmd", "style"),
        Output("view-log", "style"),
        Output("view-lab", "style"),
        Output("view-playbook", "children"),
        Output("view-playbook", "style"),
        Input("url", "pathname"),
        State("theme-store", "data") 
    )
    def update_page(pathname, saved_theme):
        if not pathname: pathname = "/"
        if not saved_theme: saved_theme = "LCARS Tactical"

        theme_map = {
            "LCARS Tactical": "blue",
            "Klingon Empire": "red",
            "Romulan Republic": "teal",
            "Bloomberg Classic": "orange"
        }
        active_color = theme_map.get(saved_theme, "blue")

        nav_buttons = dmc.Group([
            dmc.Group([
                DashIconify(icon="tabler:chart-bar", height=24, color="white"),
                dmc.Text("TRADING JOURNAL", size="lg", fw=700, c="white", style={"letterSpacing": "2px"})
            ]),
            
            dmc.Group([
                dcc.Link(dmc.Button("Command Center", variant="filled" if pathname == "/" else "subtle", color=active_color if pathname == "/" else "gray", leftSection=DashIconify(icon="tabler:dashboard")), href="/", style={"textDecoration": "none"}),
                dcc.Link(dmc.Button("The Log", variant="filled" if pathname == "/log" else "subtle", color=active_color if pathname == "/log" else "gray", leftSection=DashIconify(icon="tabler:file-spreadsheet")), href="/log", style={"textDecoration": "none"}),
                dcc.Link(dmc.Button("Trade Lab", variant="filled" if pathname == "/lab" else "subtle", color=active_color if pathname == "/lab" else "gray", leftSection=DashIconify(icon="tabler:flask")), href="/lab", style={"textDecoration": "none"}),
                dcc.Link(dmc.Button("Playbook", variant="filled" if pathname == "/playbook" else "subtle", color=active_color if pathname == "/playbook" else "gray", leftSection=DashIconify(icon="tabler:book")), href="/playbook", style={"textDecoration": "none"}),
            ], gap="sm"), 
            
            dmc.Select(id="theme-selector", data=["LCARS Tactical", "Klingon Empire", "Romulan Republic", "Bloomberg Classic"], value=saved_theme, size="sm", radius="xl", placeholder="Themes", leftSection=DashIconify(icon="tabler:palette"), style={"width": 180})
        ], justify="space-between", align="center", px="xl", py="md", style={"borderBottom": "1px solid #373A40", "backgroundColor": "#1A1B1E"})
        
        # --- OFF-SCREEN RENDERING STYLES ---
        HIDDEN = {
            "position": "absolute", 
            "top": "-9999px", 
            "left": "-9999px", 
            "opacity": 0, 
            "pointerEvents": "none", 
            "width": "100%"
        }
        VISIBLE = {
            "position": "relative", 
            "top": "0", 
            "left": "0", 
            "opacity": 1, 
            "pointerEvents": "auto", 
            "width": "100%"
        }
        
        cmd_style = HIDDEN
        log_style = HIDDEN
        lab_style = HIDDEN
        play_style = HIDDEN
        cmd_children = dash.no_update
        play_children = dash.no_update
        
        if pathname == "/log":
            log_style = VISIBLE
        elif pathname == "/lab":
            lab_style = VISIBLE
        elif pathname == "/playbook":
            play_style = VISIBLE
            play_children = layout_playbook()
        else:
            cmd_style = VISIBLE
            cmd_children = layout_command_center()

        return nav_buttons, cmd_children, cmd_style, log_style, lab_style, play_children, play_style

    @app.callback(
        Output("mantine-provider", "theme"),
        Output("theme-store", "data"), 
        Output("master-wrapper", "className"), 
        Input("theme-selector", "value") 
    )
    def change_theme(selected_theme):
        if not selected_theme:
            return dash.no_update, dash.no_update, dash.no_update
            
        class_map = {
            "LCARS Tactical": "theme-lcars",
            "Klingon Empire": "theme-klingon",
            "Romulan Republic": "theme-romulan",
            "Bloomberg Classic": "theme-bloomberg"
        }
        css_class = class_map.get(selected_theme, "theme-lcars")
            
        if selected_theme == "Klingon Empire":
            return {"primaryColor": "red"}, selected_theme, css_class
        elif selected_theme == "Romulan Republic":
            return {"primaryColor": "teal"}, selected_theme, css_class
        elif selected_theme == "Bloomberg Classic":
            return {"primaryColor": "orange"}, selected_theme, css_class
        else:
            return {"primaryColor": "blue"}, selected_theme, css_class