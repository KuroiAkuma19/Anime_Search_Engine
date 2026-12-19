import os, subprocess, re

# Let's crop screenshot_ui.png into multiple distinct high-quality UI screenshots!
# Original size: 1024 x 655

# 1. Full interface (Fig 4: Main Search Interface Overview)
# We can resize / optimize screenshot_ui.png as fig4_ui_overview.png
subprocess.run(["cp", "screenshot_ui.png", "fig4_ui_overview.png"], check=True)

# 2. Query Bar, Model Selector & Interpretation HUD (Fig 5)
# Crop Y: 100 to 280, X: 40 to 984 (Height: 180, Width: 944)
subprocess.run([
    "sips", "-c", "220", "960",
    "--cropOffset", "-120", "0",
    "screenshot_ui.png", "--out", "fig5_ui_query_hud.png"
], check=True)

# 3. Top Ranked Results Grid with Scores (Fig 6)
# Cards 01 to 05 (Height: 330, Width: 960)
subprocess.run([
    "sips", "-c", "330", "960",
    "--cropOffset", "40", "0",
    "screenshot_ui.png", "--out", "fig6_ui_top_cards.png"
], check=True)

# 4. Close-up on Mecha / Sci-Fi Matches & Relevance Scores (Fig 7)
# Cards 03, 04, 05 (Height: 300, Width: 560, Offset X: +180)
subprocess.run([
    "sips", "-c", "300", "560",
    "--cropOffset", "40", "180",
    "screenshot_ui.png", "--out", "fig7_ui_mecha_scores.png"
], check=True)

# 5. Result Cards Row 2 (Cards 06 to 10) (Fig 8)
# Lower section showing rank decay
subprocess.run([
    "sips", "-c", "180", "960",
    "--cropOffset", "220", "0",
    "screenshot_ui.png", "--out", "fig8_ui_lower_cards.png"
], check=True)

print("UI crops generated successfully!")
for f in ["fig4_ui_overview.png", "fig5_ui_query_hud.png", "fig6_ui_top_cards.png", "fig7_ui_mecha_scores.png", "fig8_ui_lower_cards.png"]:
    print(f, os.path.getsize(f), "bytes")
