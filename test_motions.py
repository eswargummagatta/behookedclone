import os
import sys
# Add current directory to path
sys.path.append(os.getcwd())

from modules.motions import render_motion_graphic

os.makedirs("test_outputs", exist_ok=True)

print("Rendering Metric Pop...")
render_motion_graphic("metric_pop", {"VALUE": "$100M", "LABEL": "Revenue"}, "test_outputs/metric.mp4", duration=2.0)

print("Rendering Tech Reveal...")
render_motion_graphic("tech_reveal", {"TEXT": "Next-Gen AI Platform Ready."}, "test_outputs/reveal.mp4", duration=2.0)

print("Done! Check test_outputs/")
