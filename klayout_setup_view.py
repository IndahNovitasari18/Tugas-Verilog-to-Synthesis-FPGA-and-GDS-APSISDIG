import pya

app = pya.Application.instance()
mw = app.main_window()
mw.set_config("full-hierarchy-new-cell", "true")
mw.set_config("background-color", "#ffffff")
mw.set_config("cell-box-visible", "false")
mw.set_config("text-visible", "true")
mw.set_config("grid-visible", "true")
mw.resize(1460, 820)

gds = "/home/gibannn/kuliah/Projects/University/tubes_apsisdig/Indah_Assignment/librelane/gds/maf_io.gds"
lyp = "/home/gibannn/.ciel/ciel/sky130/versions/18519922fbe66f4bb44388c662ab9bb1daa19f53/sky130A/libs.tech/klayout/tech/sky130A.lyp"

mw.load_layout(gds, 1)
lv = mw.current_view()
if lv is not None:
    lv.load_layer_props(lyp)
    lv.min_hier_levels = 0
    lv.max_hier_levels = 2
    lv.zoom_fit()
